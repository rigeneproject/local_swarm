"""Command line for one proposal-only swarm cell (pilot mailbox).

The cell home (key, treaty registry, quarantine) defaults to
~/.speace/<cell-id>, or $SPEACE_CELL_HOME. A cell may hold several bilateral
treaties; commands that act under one treaty take ``--treaty <treaty_id>`` and
fail closed when the choice would be ambiguous. The mailbox is a local folder,
for the pilot a clone of a private Git repository: run `git pull` before
`poll` and `git push` after `approve`; this script never touches the network.

    python scripts/swarm_cell.py init --cell-id cell-b --runtime "Claude Code (Opus 5.5)"
    python scripts/swarm_cell.py treaty-template --treaty-id ... --operator Roberto \\
        --cell cell-a=<hex>="Muse (muse.ai)" --cell cell-b=<hex>="Claude Code"
    python scripts/swarm_cell.py --cell-id cell-b --mailbox ../mailbox install-treaty treaty.json
    python scripts/swarm_cell.py --cell-id cell-a list-treaties
    python scripts/swarm_cell.py --cell-id cell-a migrate-legacy-treaty --dry-run
    python scripts/swarm_cell.py --cell-id cell-a --mailbox ../mailbox compose \\
        --treaty treaty-a-b --kind ANNOUNCE \\
        --topic sik-architecture-review --subject "..." --body-file body.md
    python scripts/swarm_cell.py --cell-id cell-a pending --treaty treaty-a-b
    python scripts/swarm_cell.py --cell-id cell-a --mailbox ../mailbox approve <id> --approver Roberto
    python scripts/swarm_cell.py --cell-id cell-a --mailbox ../mailbox poll --treaty treaty-a-b
    python scripts/swarm_cell.py --cell-id cell-a view --treaty treaty-a-b
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from spece_macro.mailbox import (  # noqa: E402
    TRANSPORT_KINDS, Cell, SwarmMessageKind, default_home, fingerprint, treaty_template,
)
from spece_macro.mailbox_view import render  # noqa: E402


def _home(args) -> Path:
    return Path(args.home) if args.home else default_home(args.cell_id)


def _cell(args, *, mailbox_required: bool = False) -> Cell:
    if mailbox_required and not args.mailbox:
        sys.exit("--mailbox is required for this command")
    mailbox = Path(args.mailbox) if args.mailbox else _home(args) / "mailbox"
    return Cell(_home(args), mailbox)


def _status(cell: Cell, treaty_id) -> dict:
    summaries = cell.treaty_summaries()
    if treaty_id is not None:
        summaries = [s for s in summaries if s["treaty_id"] == treaty_id]
        if not summaries:
            raise FileNotFoundError(f"no treaty installed with id {treaty_id}")
    base = {"cell_id": cell.cell_id, "fingerprint": fingerprint(cell.public_hex)}
    if len(summaries) == 1:
        summary = summaries[0]
        return {**base,
                "treaty": summary["treaty_id"], "peer": summary["peer_id"],
                "peer_fingerprint": summary["peer_fingerprint"],
                "state": summary["state"], "revoked": summary["revoked"],
                "expires_at": summary["expires_at"], "transport": summary["transport"],
                "source": summary["source"],
                "pending": summary["counts"]["pending"], "sent": summary["counts"]["sent"],
                "quarantined": summary["counts"]["quarantined"],
                "rejected": summary["counts"]["rejected"]}
    return {**base, "treaties": summaries,
            "pending": sum(s["counts"]["pending"] for s in summaries),
            "sent": sum(s["counts"]["sent"] for s in summaries),
            "quarantined": sum(s["counts"]["quarantined"] for s in summaries),
            "rejected": sum(s["counts"]["rejected"] for s in summaries)}


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cell-id", default="cell-b")
    p.add_argument("--home")
    p.add_argument("--mailbox")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init"); s.add_argument("--runtime", required=True)
    s = sub.add_parser("treaty-template")
    s.add_argument("--treaty-id", required=True); s.add_argument("--operator", required=True)
    s.add_argument("--days", type=int, default=14)
    s.add_argument("--cell", action="append", required=True, help="id=public_hex=runtime")
    s = sub.add_parser("install-treaty")
    s.add_argument("path")
    s.add_argument("--transport", choices=sorted(TRANSPORT_KINDS))
    s.add_argument("--connector", help="connector name for an https-peer treaty (never a token)")
    s.add_argument("--annex-sha256")
    s.add_argument("--installed-by")
    sub.add_parser("list-treaties")
    s = sub.add_parser("migrate-legacy-treaty")
    group = s.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true", help="report only (default)")
    group.add_argument("--apply", action="store_true", help="copy legacy treaty into the registry")
    s.add_argument("--backup-dir", help="copy treaty, logs and pending here before applying")
    s.add_argument("--installed-by")
    s = sub.add_parser("status"); s.add_argument("--treaty", dest="treaty_id")
    s = sub.add_parser("compose")
    s.add_argument("--treaty", dest="treaty_id")
    s.add_argument("--kind", required=True, choices=[k.value for k in SwarmMessageKind])
    s.add_argument("--topic", required=True); s.add_argument("--subject", required=True)
    s.add_argument("--body-file", required=True); s.add_argument("--lang", default="it")
    s.add_argument("--ref", action="append", default=[]); s.add_argument("--in-reply-to")
    s.add_argument("--formal-file"); s.add_argument("--notation"); s.add_argument("--summary")
    s = sub.add_parser("pending"); s.add_argument("--treaty", dest="treaty_id")
    s = sub.add_parser("approve"); s.add_argument("message_id"); s.add_argument("--approver", required=True)
    s = sub.add_parser("discard"); s.add_argument("message_id")
    s = sub.add_parser("poll"); s.add_argument("--treaty", dest="treaty_id")
    s = sub.add_parser("view"); s.add_argument("--treaty", dest="treaty_id"); s.add_argument("--out")
    args = p.parse_args(argv)

    if args.cmd == "init":
        public = Cell.init(_home(args), args.cell_id, args.runtime)
        print(json.dumps({"cell_id": args.cell_id, "public_key": public,
                          "fingerprint": fingerprint(public), "home": str(_home(args))}, indent=2))
        return 0
    if args.cmd == "treaty-template":
        cells = {}
        for spec in args.cell:
            cid, pub, runtime = spec.split("=", 2)
            cells[cid] = {"public_key": pub, "runtime": runtime}
        print(json.dumps(treaty_template(args.treaty_id, args.operator, cells,
                                         now=int(time.time()), days=args.days), indent=2, ensure_ascii=False))
        return 0

    try:
        cell = _cell(args, mailbox_required=args.cmd in {"approve", "poll"})
        if args.cmd == "install-treaty":
            original = Path(args.path).read_bytes()
            transport = None
            if args.transport or args.connector:
                transport = {"kind": args.transport or "https-peer"}
                if args.connector:
                    transport["connector"] = args.connector
            treaty = cell.install_treaty(
                json.loads(original.decode("utf-8")), original_bytes=original,
                annex_sha256=args.annex_sha256, transport=transport,
                installed_by=args.installed_by)
            print(f"treaty {treaty.treaty_id} installed; peer {treaty.peer_of(cell.cell_id)}")
        elif args.cmd == "list-treaties":
            print(json.dumps(cell.treaty_summaries(), indent=2, ensure_ascii=False))
        elif args.cmd == "migrate-legacy-treaty":
            report = cell.migrate_legacy_treaty(
                apply=args.apply,
                backup_dir=Path(args.backup_dir) if args.backup_dir else None,
                installed_by=args.installed_by)
            print(json.dumps(report, indent=2, ensure_ascii=False))
        elif args.cmd == "status":
            print(json.dumps(_status(cell, args.treaty_id), indent=2, ensure_ascii=False))
        elif args.cmd == "compose":
            payload = {"lang": args.lang, "topic": args.topic, "subject": args.subject,
                       "body": Path(args.body_file).read_text(encoding="utf-8"), "refs": args.ref}
            if args.in_reply_to:
                payload["in_reply_to"] = args.in_reply_to
            if args.formal_file:
                payload["formal"] = {"notation": args.notation,
                                     "content": Path(args.formal_file).read_text(encoding="utf-8"),
                                     "summary_nl": args.summary or ""}
            print(cell.compose(SwarmMessageKind(args.kind), payload, treaty_id=args.treaty_id))
        elif args.cmd == "pending":
            for rec in cell.pending(args.treaty_id):
                env = rec["envelope"]
                print(f'{env["message_id"]}  {env["kind"]}  [{env["treaty_id"]}]  '
                      f'→ {env["recipient_id"]}  {rec["payload"]["subject"]}')
        elif args.cmd == "approve":
            print(cell.approve(args.message_id, args.approver))
        elif args.cmd == "discard":
            cell.discard(args.message_id)
        elif args.cmd == "poll":
            for result in cell.poll(args.treaty_id):
                print(json.dumps(result.__dict__, ensure_ascii=False))
            out = cell.home / "view.html"
            out.write_text(render(cell, treaty_id=args.treaty_id), encoding="utf-8")
            print(f"view: {out}")
        elif args.cmd == "view":
            out = Path(args.out) if args.out else cell.home / "view.html"
            out.write_text(render(cell, treaty_id=args.treaty_id), encoding="utf-8")
            print(out)
    except (ValueError, PermissionError, FileNotFoundError, FileExistsError, TimeoutError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

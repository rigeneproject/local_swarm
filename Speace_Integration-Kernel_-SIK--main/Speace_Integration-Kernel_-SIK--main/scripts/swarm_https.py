"""Command line for the HTTPS peer adapter (proposal-only treaties).

The Bearer token is read from the ``SIK_PEER_TOKEN`` environment variable
by the transport provider and is never printed, logged or stored. In the
Muse environment a connector wrapper injects the registered credential;
on the founder PC the operator exports it for the session only.

    SIK_PEER_TOKEN=... python scripts/swarm_https.py --cell-id cell-a \
        --treaty sik-pilot-cell-a-local-gateway-2026-12 \
        --base-url https://<tunnel-host> poll
    ... send <message_id> --approver Roberto
    ... resend <message_id>          # crash recovery, no new approval
    ... revoke --reason "kill switch"
    ... cursor

Sending still requires the treaty installed with transport ``https-peer``
and a pending record composed under it; approval is manual per message.
Polling is manual until the founder authorizes a schedule (decision D-G8).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from spece_macro.https_adapter import AdapterError, HttpsPeerAdapter, UrllibTransport  # noqa: E402
from spece_macro.mailbox import Cell, default_home  # noqa: E402


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cell-id", default="cell-a")
    p.add_argument("--home")
    p.add_argument("--treaty", dest="treaty_id", required=True)
    p.add_argument("--base-url", required=True)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("poll")
    s = sub.add_parser("send"); s.add_argument("message_id")
    s.add_argument("--approver", required=True)
    s = sub.add_parser("resend"); s.add_argument("message_id")
    s = sub.add_parser("revoke"); s.add_argument("--reason", required=True)
    sub.add_parser("cursor")
    args = p.parse_args(argv)

    home = Path(args.home) if args.home else default_home(args.cell_id)
    try:
        cell = Cell(home, home / "mailbox")
        transport = UrllibTransport(
            args.base_url, lambda: os.environ.get("SIK_PEER_TOKEN", ""))
        adapter = HttpsPeerAdapter(cell, args.treaty_id, transport)
        if args.cmd == "poll":
            out = {"treaty_id": args.treaty_id, "results": adapter.poll_once(),
                   "cursor": adapter.cursor}
        elif args.cmd == "send":
            out = adapter.send_approved(args.message_id, args.approver)
        elif args.cmd == "resend":
            out = adapter.resend_released(args.message_id)
        elif args.cmd == "revoke":
            out = adapter.send_revocation(args.reason)
        else:
            out = {"treaty_id": args.treaty_id, "peer_id": adapter.peer_id,
                   "cursor": adapter.cursor}
    except (AdapterError, PermissionError, FileNotFoundError, ValueError,
            RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

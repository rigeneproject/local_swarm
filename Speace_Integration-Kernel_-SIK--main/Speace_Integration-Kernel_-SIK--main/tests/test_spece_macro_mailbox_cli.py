import contextlib
import hashlib
import importlib.util
import io
import json
import tempfile
import time
import unittest
from pathlib import Path

from sik.crypto import HAVE_ED25519
from spece_macro.mailbox import Cell, treaty_template
from spece_macro.mailbox_view import render

T0 = int(time.time())
ROOT = Path(__file__).resolve().parents[1]


def load_cli():
    spec = importlib.util.spec_from_file_location("swarm_cell_cli", ROOT / "scripts" / "swarm_cell.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CLI = load_cli()


@unittest.skipUnless(HAVE_ED25519, "cryptography not installed")
class MailboxCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mailbox = self.root / "mailbox"
        self.pub_a = Cell.init(self.root / "a", "cell-a", "Muse")
        self.pub_b = Cell.init(self.root / "b", "cell-b", "Claude Code")
        self.pub_c = Cell.init(self.root / "c", "cell-c", "Local gateway")
        self.treaty_ab = treaty_template(
            "treaty-a-b", "Roberto",
            {"cell-a": {"public_key": self.pub_a, "runtime": "Muse"},
             "cell-b": {"public_key": self.pub_b, "runtime": "Claude Code"}},
            now=T0 - 10)
        self.treaty_ac = treaty_template(
            "treaty-a-c", "Roberto",
            {"cell-a": {"public_key": self.pub_a, "runtime": "Muse"},
             "cell-c": {"public_key": self.pub_c, "runtime": "Local gateway"}},
            now=T0 - 10)
        self.treaty_ab_file = self.root / "treaty-ab.json"
        self.treaty_ac_file = self.root / "treaty-ac.json"
        self.treaty_ab_file.write_text(json.dumps(self.treaty_ab, indent=2), encoding="utf-8")
        self.treaty_ac_file.write_text(json.dumps(self.treaty_ac, indent=2), encoding="utf-8")
        self.body_file = self.root / "body.md"
        self.body_file.write_text("Propongo una revisione documentale.", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = CLI.main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()

    def cell_args(self, cell_id="cell-a", home="a", mailbox=True):
        args = ["--cell-id", cell_id, "--home", str(self.root / home)]
        if mailbox:
            args += ["--mailbox", str(self.mailbox)]
        return args

    def install_two(self):
        code, out, err = self.run_cli(
            *self.cell_args(), "install-treaty", str(self.treaty_ab_file),
            "--annex-sha256", "b" * 64, "--installed-by", "Roberto")
        self.assertEqual((code, err), (0, ""), out)
        code, out, err = self.run_cli(
            *self.cell_args(), "install-treaty", str(self.treaty_ac_file))
        self.assertEqual((code, err), (0, ""), out)
        for cell_id, home, treaty_file in (
                ("cell-b", "b", self.treaty_ab_file), ("cell-c", "c", self.treaty_ac_file)):
            code, out, err = self.run_cli(
                *self.cell_args(cell_id, home), "install-treaty", str(treaty_file))
            self.assertEqual((code, err), (0, ""), out)

    def compose(self, treaty_id, subject):
        code, out, err = self.run_cli(
            *self.cell_args(), "compose", "--treaty", treaty_id, "--kind", "ANNOUNCE",
            "--topic", "sik-architecture-review", "--subject", subject,
            "--body-file", str(self.body_file))
        self.assertEqual((code, err), (0, ""))
        return out.strip()

    def test_install_list_status_compose_pending_poll_and_view(self):
        self.install_two()
        cell_a = Cell(self.root / "a", self.mailbox)
        meta = cell_a.treaty_meta("treaty-a-b")
        self.assertEqual(meta["original_sha256"],
                         hashlib.sha256(self.treaty_ab_file.read_bytes()).hexdigest())
        self.assertEqual(meta["annex_sha256"], "b" * 64)
        self.assertEqual(meta["installed_by"], "Roberto")

        code, out, err = self.run_cli(*self.cell_args(mailbox=False), "list-treaties")
        self.assertEqual((code, err), (0, ""))
        summaries = json.loads(out)
        self.assertEqual([s["treaty_id"] for s in summaries], ["treaty-a-b", "treaty-a-c"])
        self.assertEqual([s["peer_id"] for s in summaries], ["cell-b", "cell-c"])

        code, out, err = self.run_cli(*self.cell_args(mailbox=False), "status")
        self.assertEqual((code, err), (0, ""))
        status = json.loads(out)
        self.assertEqual(len(status["treaties"]), 2)
        code, out, err = self.run_cli(
            *self.cell_args(mailbox=False), "status", "--treaty", "treaty-a-c")
        self.assertEqual((code, err), (0, ""))
        status = json.loads(out)
        self.assertEqual((status["treaty"], status["peer"]), ("treaty-a-c", "cell-c"))

        # Ambiguous compose fails cleanly and writes no pending record.
        code, out, err = self.run_cli(
            *self.cell_args(), "compose", "--kind", "ANNOUNCE",
            "--topic", "sik-architecture-review", "--subject", "Ambiguo",
            "--body-file", str(self.body_file))
        self.assertEqual(code, 2)
        self.assertIn("ambiguous treaty", err)
        self.assertEqual(cell_a.pending(), [])

        mid_b = self.compose("treaty-a-b", "Per B <script>alert(1)</script>")
        mid_c = self.compose("treaty-a-c", "Per C")
        code, out, err = self.run_cli(
            *self.cell_args(mailbox=False), "pending", "--treaty", "treaty-a-b")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(mid_b, out)
        self.assertNotIn(mid_c, out)

        for mid in (mid_b, mid_c):
            code, out, err = self.run_cli(
                *self.cell_args(), "approve", mid, "--approver", "Roberto")
            self.assertEqual((code, err), (0, ""), out)
        code, out, err = self.run_cli(
            *self.cell_args("cell-b", "b"), "poll", "--treaty", "treaty-a-b")
        self.assertEqual((code, err), (0, ""))
        self.assertIn('"status": "quarantined"', out)
        self.assertIn('"treaty_id": "treaty-a-b"', out)

        page = render(cell_a)
        self.assertIn("cell-a ↔ cell-b · treaty-a-b", page)
        self.assertIn("cell-a ↔ cell-c · treaty-a-c", page)
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertIn("default-src 'none'", page)
        only_c = render(cell_a, treaty_id="treaty-a-c")
        self.assertIn("treaty-a-c", only_c)
        self.assertNotIn("treaty-a-b", only_c)

        view_file = self.root / "view-c.html"
        code, out, err = self.run_cli(
            *self.cell_args(), "view", "--treaty", "treaty-a-c", "--out", str(view_file))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("treaty-a-c", view_file.read_text(encoding="utf-8"))

    def test_https_install_and_poll_refusal_via_cli(self):
        pub_g = Cell.init(self.root / "g", "cell-g", "Gateway")
        treaty_ag = treaty_template(
            "treaty-a-g", "Roberto",
            {"cell-a": {"public_key": self.pub_a, "runtime": "Muse"},
             "cell-g": {"public_key": pub_g, "runtime": "Gateway"}}, now=T0 - 10)
        treaty_file = self.root / "treaty-ag.json"
        treaty_file.write_text(json.dumps(treaty_ag), encoding="utf-8")
        code, out, err = self.run_cli(
            *self.cell_args(), "install-treaty", str(treaty_file),
            "--transport", "https-peer", "--connector", "custom.gateway")
        self.assertEqual((code, err), (0, ""), out)
        meta = Cell(self.root / "a", self.mailbox).treaty_meta("treaty-a-g")
        self.assertEqual(meta["transport"], {"kind": "https-peer", "connector": "custom.gateway"})
        code, out, err = self.run_cli(
            *self.cell_args(), "poll", "--treaty", "treaty-a-g")
        self.assertEqual(code, 2)
        self.assertIn("https-peer", err)

    def test_migrate_legacy_dry_run_apply_backup_and_idempotence(self):
        pub_x = Cell.init(self.root / "x", "cell-x", "Muse")
        pub_y = Cell.init(self.root / "y", "cell-y", "Peer Y")
        treaty_xy = treaty_template(
            "treaty-x-y", "Roberto",
            {"cell-x": {"public_key": pub_x, "runtime": "Muse"},
             "cell-y": {"public_key": pub_y, "runtime": "Peer Y"}}, now=T0 - 10)
        home = self.root / "x"
        legacy = home / "treaty.json"
        legacy.write_text(json.dumps(treaty_xy, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        (home / "pending").mkdir()
        (home / "pending" / "cell-x.1.aaaaaaaa.json").write_text("{}", encoding="utf-8")
        (home / "sent.jsonl").write_text('{"message_id": "m1", "at": 1}\n', encoding="utf-8")
        legacy_hash = hashlib.sha256(legacy.read_bytes()).hexdigest()
        args = ["--cell-id", "cell-x", "--home", str(home)]

        code, out, err = self.run_cli(*args, "migrate-legacy-treaty", "--dry-run")
        self.assertEqual((code, err), (0, ""))
        report = json.loads(out)
        self.assertEqual(report["status"], "ready")
        self.assertFalse(report["applied"])
        self.assertEqual(report["inventory"]["counts"]["pending"], 1)
        self.assertEqual(report["inventory"]["counts"]["sent"], 1)
        self.assertFalse((home / "treaties").exists())

        backup = self.root / "backup-x"
        code, out, err = self.run_cli(
            *args, "migrate-legacy-treaty", "--apply",
            "--backup-dir", str(backup), "--installed-by", "Roberto")
        self.assertEqual((code, err), (0, ""))
        report = json.loads(out)
        self.assertEqual((report["status"], report["applied"]), ("migrated", True))
        self.assertEqual(report["inventory"], report["inventory_after"])
        self.assertEqual(hashlib.sha256(legacy.read_bytes()).hexdigest(), legacy_hash)
        self.assertTrue((backup / "manifest.json").exists())
        self.assertTrue((backup / "pending" / "cell-x.1.aaaaaaaa.json").exists())
        self.assertFalse((backup / "key.ed25519").exists())

        cell_x = Cell(home, self.mailbox)
        self.assertEqual(cell_x.treaty("treaty-x-y").peer_of("cell-x"), "cell-y")
        meta = cell_x.treaty_meta("treaty-x-y")
        self.assertEqual(meta["source"], "legacy-migration")
        self.assertIsNone(meta["original_sha256"])
        self.assertEqual(meta["legacy_file_sha256"], legacy_hash)

        code, out, err = self.run_cli(*args, "migrate-legacy-treaty", "--apply")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["status"], "already-registered")

        diverged = dict(treaty_xy, limits=dict(treaty_xy["limits"], max_messages_per_day=1))
        legacy.write_text(json.dumps(diverged), encoding="utf-8")
        code, out, err = self.run_cli(*args, "list-treaties")
        self.assertEqual(code, 2)
        self.assertIn("diverge", err)


if __name__ == "__main__":
    unittest.main()

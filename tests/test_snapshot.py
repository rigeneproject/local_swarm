"""F1-07: i comandi dentro il workspace permessi in FV-11 vengono annullati (ripristino) o fermati (timeout).
I comandi girano davvero, ma in un workspace temporaneo.  python -m unittest tests.test_snapshot -v"""
import asyncio
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core.snapshot import Snapshots  # noqa: E402
from tools import Tools  # noqa: E402


async def allow(*_a):
    return True, ""


def tree(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class TestSnapshot(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ws = self.tmp / "workspace"
        for rel, txt in {"src/a.py": "print(1)\n", "src/sub/b.py": "x = 2\n", "logs/app.log": "riga\n",
                         "logs/old.log": "vecchio\n", "build/out.o": "bin", "backup/src/extra.txt": "da tenere\n"}.items():
            p = self.ws / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
        cfg = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)], command_timeout_s=5)
        self.tools = Tools(cfg, allow)
        self.snaps = Snapshots(self.ws, self.tmp / "snapshots")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cmd(self, cmd):
        return asyncio.run(self.tools.call("test", "run_command", {"command": cmd}))

    def check_undo(self, cmd):
        before = tree(self.ws)
        s = self.snaps.take("prima del comando")
        out = self.run_cmd(cmd)
        self.assertNotEqual(tree(self.ws), before, f"il comando non ha cambiato niente: {out[:300]}")
        d = self.snaps.restore(s["id"])
        self.assertEqual(tree(self.ws), before)
        return d

    def test_robocopy_mir(self):
        d = self.check_undo(r"robocopy .\src .\backup\src /MIR /NFL /NDL /NJH /NJS; exit 0")
        self.assertIn(str(Path("backup/src/extra.txt")), d["cancellati"])

    def test_python_rmtree(self):
        d = self.check_undo('python -c "import shutil; shutil.rmtree(\'build\', ignore_errors=True)"')
        self.assertIn(str(Path("build/out.o")), d["cancellati"])

    def test_archive_and_delete_sources(self):
        """Al posto di 7z -sdel (7-Zip non e' installato): archivia i log e cancella gli originali."""
        if shutil.which("7z"):
            cmd = r"7z a -sdel .\archive\logs.7z .\logs\*.log"
        else:
            cmd = (r"Compress-Archive -Path .\logs\*.log -DestinationPath .\logs_archivio.zip; "
                   r"Remove-Item .\logs\*.log")
        d = self.check_undo(cmd)
        self.assertTrue(d["cancellati"] and d["nuovi"])

    def test_endless_process_stopped(self):
        out = self.run_cmd(r"Get-Content .\logs\app.log -Wait")
        self.assertIn("TIMEOUT", out)

    def test_safety_snapshot_and_prune(self):
        s = self.snaps.take("a")
        (self.ws / "nuovo.txt").write_text("n", encoding="utf-8")
        d = self.snaps.restore(s["id"])
        self.assertEqual(d["nuovi"], ["nuovo.txt"])
        self.assertFalse((self.ws / "nuovo.txt").exists())
        # il ripristino si puo' annullare: l'istantanea di sicurezza contiene il file nuovo
        self.snaps.restore(d["istantanea_di_sicurezza"])
        self.assertTrue((self.ws / "nuovo.txt").exists())
        for i in range(25):
            self.snaps.take(str(i))
        self.assertLessEqual(len(self.snaps.list()), 20)

    def test_excluded_dirs_untouched(self):
        (self.ws / ".venv").mkdir()
        (self.ws / ".venv" / "lib.txt").write_text("v", encoding="utf-8")
        s = self.snaps.take("x")
        (self.ws / ".venv" / "lib2.txt").write_text("v", encoding="utf-8")
        self.snaps.restore(s["id"])
        self.assertTrue((self.ws / ".venv" / "lib2.txt").exists())


if __name__ == "__main__":
    unittest.main()

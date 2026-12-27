#!/usr/bin/env python3
"""Costruisce il pacchetto della release (FA-14): dist/swarm-cerebrale-<versione>.zip e la sua impronta SHA-256.

Dentro ci va solo cio' che serve a far girare l'interfaccia: niente sessioni, memoria, istantanee, progetti o
percorsi di questo PC. L'elenco e' chiuso: un file nuovo di swarm/ con un'estensione non prevista ferma la costruzione.
Uso: python release/costruisci.py
"""
import hashlib
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKIP = {"swarm/config.json", "swarm/custode.py", "swarm/rules/amigdala.py",
        "swarm/.env"}   # del PC di sviluppo, o non usati; .env: segreti locali (chiave del nodo SIK), mai nel pacchetto
EXTRA = {"release/avvia.py": "avvia.py", "release/avvia.bat": "avvia.bat", "release/avvia.sh": "avvia.sh",
         "release/LEGGIMI.md": "LEGGIMI.md", "release/VERSIONE": "VERSIONE", "requirements.txt": "requirements.txt",
         "LICENSE": "LICENSE", "release/docker/Dockerfile": "docker/Dockerfile", "release/docker/avvio.py": "docker/avvio.py",
         "release/docker/compose.yml": "compose.yml"}
MODEL = "qwen3-coder:30b"
BLOCKED = [".ssh", ".env", "credentials", "id_rsa", "id_ed25519", ".aws", ".gnupg", ".kube", ".git-credentials",
           "AppData\\Local\\Google", "AppData\\Roaming\\Mozilla", "AppData\\Local\\Microsoft\\Edge",
           ".config/google-chrome", ".config/chromium", ".mozilla", "Library/Keychains",
           "Library/Application Support/Google", "Library/Application Support/Firefox",
           "\\riferimento", "/riferimento"]


def template() -> str:
    """config.json di sviluppo senza i percorsi del PC, con tutte le automazioni spente."""
    cfg = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
    cfg.update(port=8766, ollama_host="http://127.0.0.1:11434", workspace="", read_roots=[], write_roots=[],
               blocked_patterns=BLOCKED, auto_approve_commands=False)
    cfg.pop("autonomia", None)
    for p in cfg["agents"]:
        p["model"] = MODEL
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"


def files() -> dict:
    out = {"swarm/config.modello.json": template()}
    for p in sorted((ROOT / "swarm").rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if not p.is_file() or "__pycache__" in rel or rel in SKIP:
            continue
        if p.suffix not in (".py", ".json", ".html", ".md"):
            raise SystemExit(f"file non previsto: {rel}")
        out[rel] = p.read_text(encoding="utf-8")
    for src, dst in EXTRA.items():
        out[dst] = (ROOT / src).read_text(encoding="utf-8")
    out["compose.yml"] = out["compose.yml"].replace("VERSIONE", out["VERSIONE"].strip())
    return out


def main():
    version = (HERE / "VERSIONE").read_text().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("VERSIONE: serve la forma 1.2.3")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    top = f"swarm-cerebrale-{version}"
    target = dist / f"{top}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in sorted(files().items()):
            text = text.replace("\r\n", "\n")
            if name.endswith(".bat"):
                text = text.replace("\n", "\r\n")
            info = zipfile.ZipInfo(f"{top}/{name}", (2026, 1, 1, 0, 0, 0))   # data fissa: stesso contenuto, stessa impronta
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100755 if name in ("avvia.sh", "avvia.py") else 0o100644) << 16
            z.writestr(info, text.encode("utf-8"))
    (dist / "compose.yml").write_bytes(files()["compose.yml"].replace("\r\n", "\n").encode("utf-8"))
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    (dist / f"{top}.zip.sha256").write_bytes(f"{digest}  {target.name}\n".encode())
    print(target, target.stat().st_size, digest)


if __name__ == "__main__":
    main()

"""Test sandbox e traduzione && dei tool (senza modelli)."""
import asyncio, json, sys, time
sys.path.insert(0, r"C:\Users\game2\Desktop\swarm_ai\swarm")
from tools import Tools

cfg = json.load(open(r"C:\Users\game2\Desktop\swarm_ai\swarm\config.json", encoding="utf-8"))
cfg["command_timeout_s"] = 5


async def ok(*a):
    return True, ""


t = Tools(cfg, ok)
print(Tools._ps51("cd wordstats && python -m unittest -v"))
print(Tools._ps51('echo "a && b"'))


async def main():
    cases = [
        ("run_command", {"command": "cd wordstats && python wordstats.py sample.txt"}),
        ("write_file", {"path": "C:/Windows/test.txt", "content": "x"}),
        ("read_file", {"path": "C:/Users/game2/.ssh/id_rsa"}),
        ("read_file", {"path": "D:/x.txt"}),
        ("write_file", {"path": "../escape.txt", "content": "x"}),
        ("edit_file", {"path": "wordstats/sample.txt", "old_text": "NONESISTE", "new_text": "y"}),
    ]
    for name, args in cases:
        r = await t.call("test", name, args)
        print(f"{name} {args.get('path') or args.get('command')}\n   -> {r[:160]!r}")
    t0 = time.time()
    r = await t.call("test", "run_command", {"command": 'python -c "import time; time.sleep(60)"'})
    print(f"timeout test: {time.time() - t0:.1f}s -> {r[:80]!r}")

asyncio.run(main())

"""Write `.claude/agents/<role>.md` for every role in `sik.agent_roles.AGENT_ROLES`.

    python scripts/render_claude_agents.py          # write files
    python scripts/render_claude_agents.py --check  # exit 1 if any file is out of date
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sik.agent_roles import AGENT_ROLES, render_agent_file  # noqa: E402

OUT = ROOT / ".claude" / "agents"


def main(check: bool) -> int:
    stale = []
    OUT.mkdir(parents=True, exist_ok=True)
    for role in AGENT_ROLES.values():
        path = OUT / f"{role.name}.md"
        text = render_agent_file(role)
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(path.name)
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
            print("wrote", path.relative_to(ROOT))
    if stale:
        print("out of date:", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))

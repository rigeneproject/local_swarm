"""Probes for charter §16 (persistent work agents; invariant SIK-I12)."""

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sik.agent import AGENT_RULES  # noqa: E402
from sik.agent_roles import AGENT_ROLES, OPERATING_RULES, render_agent_file  # noqa: E402

ALLOWED_TOOLS = {"Read", "Grep", "Glob", "Bash", "Write", "WebFetch", "WebSearch"}


class TestSIKI12WorkAgents(unittest.TestCase):
    def test_committed_agent_files_match_the_kernel_rules(self):
        for role in AGENT_ROLES.values():
            path = REPO_ROOT / ".claude" / "agents" / f"{role.name}.md"
            self.assertEqual(path.read_text(encoding="utf-8"), render_agent_file(role),
                             f"{path.name} is stale: run python scripts/render_claude_agents.py")

    def test_no_role_reaches_belief_writing_depth(self):
        for role in AGENT_ROLES.values():
            self.assertLessEqual(role.max_depth, 2, role.name)

    def test_tools_stay_inside_the_allow_list(self):
        for role in AGENT_ROLES.values():
            self.assertTrue(set(role.tools) <= ALLOWED_TOOLS, role.name)
        # The scout reads the web but cannot run code, so it cannot call a device or catalogue API with curl.
        self.assertNotIn("Bash", AGENT_ROLES["speace-catalogue-scout"].tools)
        # Roles that run code have no web tools.
        for role in AGENT_ROLES.values():
            if "Bash" in role.tools:
                self.assertFalse({"WebFetch", "WebSearch"} & set(role.tools), role.name)

    def test_every_rule_is_in_every_agent(self):
        for role in AGENT_ROLES.values():
            text = render_agent_file(role)
            for rule in AGENT_RULES + list(OPERATING_RULES):
                self.assertIn(rule[3:], text, f"{role.name} misses {rule[:2]}")


if __name__ == "__main__":
    unittest.main()

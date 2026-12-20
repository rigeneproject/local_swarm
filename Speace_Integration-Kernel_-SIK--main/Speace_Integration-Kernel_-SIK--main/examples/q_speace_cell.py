"""Build an adapted kernel for a sibling project from the root SPEACE profile.

    python examples/q_speace_cell.py

Shows the three steps a sibling repository takes: derive a stricter profile, build its kernel,
and read the ecosystem map an agent would see. No network access.
"""

import dataclasses
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sik import SPEACE_CELL_V0_1, AgentHandle, Function, Node, Provenance, ProfileError  # noqa: E402

# 1. Derive: q_speace reads only one catalogue and promotes afferent nodes more slowly.
policy = dataclasses.replace(SPEACE_CELL_V0_1.policy, dwell={**SPEACE_CELL_V0_1.policy.dwell, 1: 3 * 86_400})
q = SPEACE_CELL_V0_1.derive("q_speace-cell-v0.1", "q_speace", policy=policy,
                            catalogs=("cat-opensensemap",), max_proposals=5)
print("q_speace profile", q.sha256()[:16], "parent", q.parent_sha256[:16])

# A loosening is refused (SIK-I10).
try:
    SPEACE_CELL_V0_1.derive("bad", "q_speace", catalogs=("cat-anything",))
except ProfileError as e:
    print("refused:", e)

# 2. Build the kernel. The root key stays offline in real use (decision D1).
kernel = q.build_kernel(root_key=os.urandom(32))

# 3. Register an owned agent node and hand it its guide.
kernel.register(Node("agent-q1", "tls://agent-q1.local", Provenance.P4, Function.ASSOCIATIVE, attested=True), now=1)
handle = AgentHandle(kernel, "agent-q1")
print(handle.guide())
print(json.dumps(handle.view_map()["gaps"], indent=2))

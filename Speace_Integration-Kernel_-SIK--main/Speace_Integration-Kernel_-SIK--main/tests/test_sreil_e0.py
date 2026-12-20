"""Probes for the offline SREIL E0 simulator, one group per acceptance criterion (docs/sreil/README.md §10)."""

import ast
import functools
import json
import random
import sys
import types
import unittest
from pathlib import Path

import sreil
from sreil import ACTIONS, Agreement, E0Error, E0Simulator, ResourceClass, replay

ROOT = Path(__file__).resolve().parents[1]
E0_SOURCE = ROOT / "sreil" / "e0.py"
EVIDENCE = "e" * 64
CLASSES = [ResourceClass("compute", "cpu-second"), ResourceClass("storage", "byte-day")]
SCOPE = ["cell-a", "cell-b", "cell-c"]


def make(module=sreil, **kw):
    permits = kw.pop("permits", {a: ["cell-a"] for a in module.ACTIONS})
    return module.E0Simulator([module.ResourceClass(c.class_id, c.unit) for c in CLASSES], SCOPE,
                              permits=permits, **kw)


def agreement(module=sreil, aid="ag-1", consumer="cell-b", provider="cell-c", cls="compute", qty=10, expires=500):
    return module.Agreement(aid, consumer, provider, cls, qty, EVIDENCE, expires)


def state_fingerprint(sim):
    return json.dumps([sim.state, len(sim.journal)], sort_keys=True, default=list)


class AuthorityProbes(unittest.TestCase):
    """No capability or authority is created by the simulator; the default permits table is empty."""

    def test_default_permits_refuse_everything(self):
        sim = E0Simulator(CLASSES, SCOPE)
        with self.assertRaises(E0Error):
            sim.issue("cell-a", "L1", "compute", 1, "cell-b", ttl=10, idem="i", now=0)
        self.assertEqual(sim.journal, [])

    def test_actor_needs_the_specific_permit(self):
        sim = make(permits={"issue_service_credit": ["cell-a"]})
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        with self.assertRaises(E0Error):
            sim.reserve("cell-a", "L1", agreement(), idem="r", now=1)

    def test_unknown_action_in_permits_is_refused(self):
        with self.assertRaises(E0Error):
            make(permits={"transfer": ["cell-a"]})

    def test_no_transfer_export_or_conversion_operation_exists(self):
        public = {n for n in dir(E0Simulator) if not n.startswith("_")}
        for word in ("transfer", "export", "convert", "withdraw", "redeem", "price", "sell", "buy", "pay"):
            self.assertFalse([n for n in public if word in n], word)
        self.assertEqual(set(ACTIONS), {"issue_service_credit", "record_service_obligation",
                                        "settle_service_credit", "void_service_credit", "freeze_holder"})

    def test_kernel_does_not_import_sreil_and_sreil_holds_no_gate(self):
        for path in (ROOT / "sik").glob("*.py"):
            self.assertNotIn("sreil", path.read_text(encoding="utf-8"), path.name)
        tree = ast.parse(E0_SOURCE.read_text(encoding="utf-8"))
        imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
                   {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        self.assertEqual({m for m in imported if m and m.startswith("sik")}, {"sik.canonical"})
        for banned in ("socket", "urllib", "http", "requests", "subprocess"):
            self.assertFalse([m for m in imported if m and m.split(".")[0] == banned], banned)

    def test_running_the_simulator_leaves_policy_and_profiles_unchanged(self):
        from sik import policy, profile
        before = (policy.TrustPolicy().policy_hash(), profile.SPEACE_CELL_V0_4.sha256())
        run_random_scenario(random.Random(7), steps=200)
        self.assertEqual(before, (policy.TrustPolicy().policy_hash(), profile.SPEACE_CELL_V0_4.sha256()))


class ScopeProbes(unittest.TestCase):
    """Credits cannot leave the founder-controlled scope."""

    def test_actor_outside_scope_is_refused_even_with_permit(self):
        sim = make(permits={a: ["outsider"] for a in ACTIONS})
        with self.assertRaises(E0Error):
            sim.issue("outsider", "L1", "compute", 1, "cell-b", ttl=10, idem="i", now=0)

    def test_holder_and_provider_outside_scope_are_refused(self):
        sim = make()
        with self.assertRaises(E0Error):
            sim.issue("cell-a", "L1", "compute", 1, "third-party", ttl=10, idem="i", now=0)
        sim.issue("cell-a", "L2", "compute", 10, "cell-b", ttl=100, idem="i2", now=0)
        with self.assertRaises(E0Error):
            sim.reserve("cell-a", "L2", agreement(provider="third-party"), idem="r", now=1)

    def test_classes_never_convert(self):
        sim = make()
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        with self.assertRaises(E0Error):
            sim.reserve("cell-a", "L1", agreement(cls="storage"), idem="r", now=1)

    def test_consumed_credits_are_a_sink(self):
        sim = full_cycle()
        self.assertEqual(sim.balance("consumed:cell-c", "compute"), 10)
        self.assertEqual(sim.balance("available:cell-c", "compute"), 0)   # provider cannot spend them


class RefusalProbes(unittest.TestCase):
    """Double spend, replay, negative balance and expired-lot use are refused."""

    def test_double_consume_is_refused(self):
        sim = full_cycle()
        with self.assertRaises(E0Error):
            sim.consume("cell-a", "L1", EVIDENCE, idem="c-again", now=3)

    def test_idempotent_replay_returns_first_result_and_writes_nothing(self):
        sim = full_cycle()
        before = state_fingerprint(sim)
        self.assertEqual(sim.consume("cell-a", "L1", EVIDENCE, idem="c1", now=99), {"lot_id": "L1", "status": "consumed"})
        self.assertEqual(state_fingerprint(sim), before)

    def test_reused_key_for_another_request_is_refused(self):
        sim = make()
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="k", now=0)
        with self.assertRaises(E0Error):
            sim.issue("cell-a", "L2", "compute", 10, "cell-b", ttl=100, idem="k", now=0)

    def test_expired_lot_cannot_be_reserved_or_consumed(self):
        sim = make()
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        with self.assertRaises(E0Error):
            sim.reserve("cell-a", "L1", agreement(), idem="r", now=100)
        sim.reserve("cell-a", "L1", agreement(expires=50), idem="r2", now=10)
        with self.assertRaises(E0Error):
            sim.consume("cell-a", "L1", EVIDENCE, idem="c", now=50)
        sim.expire_due("cell-a", idem="x", now=100)
        self.assertEqual(sim.lot("L1").status, "expired")
        self.assertEqual(sim.balance("expired", "compute"), 10)

    def test_consumption_needs_the_agreed_evidence(self):
        sim = make()
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        sim.reserve("cell-a", "L1", agreement(), idem="r", now=1)
        with self.assertRaises(E0Error):
            sim.consume("cell-a", "L1", "f" * 64, idem="c", now=2)

    def test_cap_per_period_counts_voided_lots(self):
        sim = make(cap_per_period=20)
        sim.issue("cell-a", "L1", "compute", 20, "cell-b", ttl=100, idem="i1", now=0)
        sim.void("cell-a", "L1", "test", idem="v1", now=1)
        with self.assertRaises(E0Error):
            sim.issue("cell-a", "L2", "compute", 1, "cell-b", ttl=100, idem="i2", now=2)
        sim.issue("cell-a", "L3", "compute", 20, "cell-b", ttl=100, idem="i3", now=sim.period + 1)

    def test_ttl_and_quantity_bounds(self):
        sim = make(max_ttl=100)
        for kw in ({"ttl": 0}, {"ttl": 101}):
            with self.assertRaises(E0Error):
                sim.issue("cell-a", "L1", "compute", 1, "cell-b", idem="i", now=0, **kw)
        for q in (0, -5, 1.5, True):
            with self.assertRaises(E0Error):
                sim.issue("cell-a", "L1", "compute", q, "cell-b", ttl=10, idem=f"q{q}", now=0)

    def test_a_refused_transition_writes_nothing(self):
        sim = full_cycle()
        before = state_fingerprint(sim)
        for call in (lambda: sim.release("cell-a", "L1", idem="z1", now=5),
                     lambda: sim.void("cell-a", "L1", "late", idem="z2", now=5),
                     lambda: sim.issue("cell-a", "L1", "compute", 1, "cell-b", ttl=10, idem="z3", now=5)):
            with self.assertRaises(E0Error):
                call()
        self.assertEqual(state_fingerprint(sim), before)


class CompensationProbes(unittest.TestCase):
    """Void restores balances exactly and appends instead of rewriting."""

    def test_void_restores_every_balance_and_keeps_history(self):
        sim = make()
        sim.issue("cell-a", "L0", "storage", 5, "cell-c", ttl=100, idem="i0", now=0)
        before = {a: {c: v for c, v in r.items() if v} for a, r in sim.balances().items()}
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        sim.reserve("cell-a", "L1", agreement(), idem="r", now=1)
        head = [e["entry_hash"] for e in sim.journal]
        sim.void("cell-a", "L1", "founder decision", idem="v", now=2)
        after = {a: {c: v for c, v in r.items() if v} for a, r in sim.balances().items()}
        self.assertEqual({a: r for a, r in after.items() if r}, {a: r for a, r in before.items() if r})
        self.assertEqual([e["entry_hash"] for e in sim.journal[:len(head)]], head)
        self.assertEqual(sim.lot("L1").status, "voided")

    def test_failure_opens_an_obligation_and_releases_the_lot(self):
        sim = make()
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        sim.reserve("cell-a", "L1", agreement(), idem="r", now=1)
        out = sim.record_failure("cell-a", "ag-1", "ob-1", idem="f", now=2)
        self.assertEqual(out["released"], ["L1"])
        self.assertEqual(sim.balance("available:cell-b", "compute"), 10)
        sim.close_obligation("cell-a", "ob-1", "compensated", idem="o", now=3)
        self.assertEqual(sim.state["obligations"]["ob-1"]["status"], "compensated")
        with self.assertRaises(E0Error):
            sim.close_obligation("cell-a", "ob-1", "disputed", idem="o2", now=4)


class RevocationProbes(unittest.TestCase):
    def test_freeze_blocks_every_use_but_void(self):
        sim = make()
        sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
        sim.issue("cell-a", "L2", "compute", 10, "cell-b", ttl=100, idem="i2", now=0)
        sim.reserve("cell-a", "L2", agreement(aid="ag-2"), idem="r2", now=1)
        sim.freeze("cell-a", "cell-b", idem="fz", now=2)
        for call in (lambda: sim.issue("cell-a", "L3", "compute", 1, "cell-b", ttl=10, idem="a", now=3),
                     lambda: sim.reserve("cell-a", "L1", agreement(), idem="b", now=3),
                     lambda: sim.consume("cell-a", "L2", EVIDENCE, idem="c", now=3),
                     lambda: sim.release("cell-a", "L2", idem="d", now=3)):
            with self.assertRaises(E0Error):
                call()
        sim.void("cell-a", "L1", "revoked node", idem="v", now=4)   # founder policy decides the outcome
        self.assertEqual(sim.check_invariants(), [])


class ReplayProbes(unittest.TestCase):
    def test_random_scenarios_keep_invariants_and_replay_exactly(self):
        for seed in range(40):
            sim = run_random_scenario(random.Random(seed), steps=120)
            self.assertEqual(sim.check_invariants(), [], seed)
            self.assertTrue(sim.verify_chain())
            rebuilt = replay(sim.journal)
            self.assertEqual(json.dumps(rebuilt, sort_keys=True, default=list),
                             json.dumps(sim.state, sort_keys=True, default=list), seed)

    def test_tampered_journal_is_detected(self):
        sim = full_cycle()
        sim.journal[1]["event"]["postings"][1] = ("reserved:cell-b", "compute", 999)
        self.assertFalse(sim.verify_chain())
        with self.assertRaises(E0Error):
            replay(sim.journal)

    def test_metrics_report_quantities_only(self):
        sim = full_cycle()
        self.assertEqual(sim.metrics(), {"compute": {"consumed": 10, "issued_total": 10}})


class MutationProbes(unittest.TestCase):
    """Removing a cap, expiry, idempotency or scope check must make a probe fail (§10 last bullet)."""

    MUTATIONS = {
        "cap": ("if sum(l[\"quantity\"] for l in window) + r[\"quantity\"] > self.cap_per_period:", "if False:"),
        "expiry": ("if lot[\"expires\"] <= now:", "if False:"),
        "idempotency": ("if seen[\"body_sha256\"] != body_hash:", "if False:"),
        "scope": ("if r[\"holder\"] not in self.scope:", "if False:"),
        "actor_scope": ("if actor not in self.scope:", "if False:"),
        "evidence": ("if r[\"evidence_sha256\"] != a[\"evidence_sha256\"]:", "if False:"),
        "negative": ("if row[c] < 0 and not acc.startswith(\"issuance:\"):\n            raise", "if False:\n            raise"),
    }

    def load_mutant(self, old, new):
        src = E0_SOURCE.read_text(encoding="utf-8")
        self.assertEqual(src.count(old), 1, old)
        mod = types.ModuleType("sreil_e0_mutant")
        sys.modules[mod.__name__] = mod          # dataclasses resolve their module by name
        self.addCleanup(sys.modules.pop, mod.__name__, None)
        exec(compile(src.replace(old, new), "mutant", "exec"), mod.__dict__)
        return mod

    def probes(self, m):
        """Return the names of probes that still pass on module m."""
        survived = []

        def refused(fn):
            try:
                fn()
            except m.E0Error:
                return True
            return False

        def fresh(**kw):
            sim = make(m, **kw)
            sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i", now=0)
            return sim

        s = fresh(cap_per_period=10)
        survived.append(refused(lambda: s.issue("cell-a", "L2", "compute", 1, "cell-b", ttl=100, idem="i2", now=0)))
        s = fresh()
        survived.append(refused(lambda: s.reserve("cell-a", "L1", agreement(m, expires=500), idem="r", now=100)))
        s = fresh()
        survived.append(refused(lambda: s.issue("cell-a", "L9", "storage", 1, "cell-b", ttl=100, idem="i", now=0)))
        s = fresh()
        survived.append(refused(lambda: s.issue("cell-a", "L3", "storage", 1, "outsider", ttl=100, idem="i3", now=0)))
        s2 = make(m, permits={a: ["outsider"] for a in m.ACTIONS})
        survived.append(refused(lambda: s2.issue("outsider", "L1", "compute", 1, "cell-b", ttl=10, idem="i", now=0)))
        s = fresh()
        s.reserve("cell-a", "L1", agreement(m), idem="r1", now=1)
        survived.append(refused(lambda: s.consume("cell-a", "L1", "f" * 64, idem="c", now=2)))
        s3 = make(m)
        s3.state["balances"]["available:cell-b"] = {"compute": 0}
        survived.append(refused(lambda: s3._commit({"kind": "x", "idem": "n", "body_sha256": "", "result": {},
                                                     "postings": [("available:cell-b", "compute", -1),
                                                                  ("issuance:cell-a", "compute", 1)]})))
        return all(survived)

    def test_baseline_passes_every_probe(self):
        self.assertTrue(self.probes(sys.modules["sreil.e0"]))

    def test_each_mutation_is_killed(self):
        for name, (old, new) in self.MUTATIONS.items():
            with self.subTest(name):
                self.assertFalse(self.probes(self.load_mutant(old, new)), f"mutation {name} survived")


def full_cycle():
    sim = make()
    sim.issue("cell-a", "L1", "compute", 10, "cell-b", ttl=100, idem="i1", now=0)
    sim.reserve("cell-a", "L1", agreement(), idem="r1", now=1)
    sim.consume("cell-a", "L1", EVIDENCE, idem="c1", now=2)
    return sim


def run_random_scenario(rng, steps):
    sim = make(cap_per_period=200, period=1_000, max_ttl=300)
    now, n, done = 0, 0, []
    for _ in range(steps):
        now += rng.randint(0, 20)
        n += 1
        lots = list(sim.state["lots"])
        lot = rng.choice(lots) if lots else "none"
        holder = rng.choice(SCOPE + ["outsider"])
        op = rng.choice(["issue", "issue", "reserve", "consume", "release", "void", "expire", "fail", "freeze",
                         "replay"])
        call = None
        if op == "issue":
            call = functools.partial(sim.issue, "cell-a", f"L{n}", rng.choice(["compute", "storage"]),
                                     rng.randint(1, 40), holder, ttl=rng.randint(1, 300), idem=f"k{n}", now=now)
        elif op == "reserve" and lot != "none":
            l = sim.state["lots"][lot]
            provider = rng.choice([p for p in SCOPE if p != l["holder"]] or SCOPE)
            call = functools.partial(sim.reserve, "cell-a", lot,
                                     agreement(aid=f"ag{n}", consumer=l["holder"], provider=provider,
                                               cls=l["class_id"], qty=l["quantity"], expires=now + rng.randint(1, 100)),
                                     idem=f"k{n}", now=now)
        elif op == "consume":
            call = functools.partial(sim.consume, "cell-a", lot, EVIDENCE if rng.random() < .8 else "f" * 64,
                                     idem=f"k{n}", now=now)
        elif op == "release":
            call = functools.partial(sim.release, "cell-a", lot, idem=f"k{n}", now=now)
        elif op == "void":
            call = functools.partial(sim.void, "cell-a", lot, "random", idem=f"k{n}", now=now)
        elif op == "expire":
            call = functools.partial(sim.expire_due, "cell-a", idem=f"k{n}", now=now)
        elif op == "fail" and sim.state["agreements"]:
            call = functools.partial(sim.record_failure, "cell-a", rng.choice(list(sim.state["agreements"])),
                                     f"ob{n}", idem=f"k{n}", now=now)
        elif op == "freeze" and rng.random() < .1:
            call = functools.partial(sim.freeze, "cell-a", holder, idem=f"k{n}", now=now)
        elif op == "replay" and done:
            before = state_fingerprint(sim)
            rng.choice(done)()                  # same key, same request: first result, no write
            assert state_fingerprint(sim) == before
            continue
        if call is None:
            continue
        before = state_fingerprint(sim)
        try:
            call()
            done.append(call)
        except E0Error:
            assert state_fingerprint(sim) == before, "a refused transition wrote state"
    return sim


if __name__ == "__main__":
    unittest.main()

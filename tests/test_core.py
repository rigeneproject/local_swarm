"""Test L0 e L3 delle fondazioni F0, senza modelli: python -m unittest tests.test_core -v"""
import asyncio
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import envelope  # noqa: E402
from core.brain import Brain, ConfigError, check_config  # noqa: E402
from core.connectome import Connectome, ConnectomeError  # noqa: E402
from core.events import EventLog, chain_problems, load, trace  # noqa: E402

PROFILES = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))["agents"]
BRAIN = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
AREAS = [a["name"] for a in BRAIN["areas"]]


def run(coro):
    return asyncio.run(coro)


class TestEnvelope(unittest.TestCase):
    """F0-01: messaggi non validi rifiutati (L0)."""

    def good(self):
        return envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "task", "fai x")

    def test_valid(self):
        self.assertEqual(envelope.validate(self.good()), [])

    def test_reply_keeps_trace(self):
        a = self.good()
        b = envelope.reply(a, "Esecuzione/coding/Coder", "Cervelletto", "result", "fatto")
        self.assertEqual((b["trace_id"], b["parent_id"]), (a["trace_id"], a["id"]))

    def test_invalid_cases(self):
        base = self.good()
        cases = {
            "manca to": lambda e: e.pop("to"),
            "manca trace_id": lambda e: e.pop("trace_id"),
            "campo estraneo": lambda e: e.update(extra=1),
            "tipo sconosciuto": lambda e: e.update(type="ordine"),
            "id corto": lambda e: e.update(id="abc"),
            "indirizzo con spazi": lambda e: e.update(to="Esecuzione coder"),
            "indirizzo troppo profondo": lambda e: e.update(to="A/b/c/d"),
            "priority fuori scala": lambda e: e.update(priority=7),
            "priority booleana": lambda e: e.update(priority=True),
            "salience > 1": lambda e: e.update(salience=1.5),
            "confidence testo": lambda e: e.update(confidence="alta"),
            "budget con campo estraneo": lambda e: e.update(budget={"tokens": 10, "gpu": 1}),
            "budget negativo": lambda e: e.update(budget={"seconds": -1}),
            "content numero": lambda e: e.update(content=42),
            "content enorme": lambda e: e.update(content="x" * (envelope.MAX_CONTENT_CHARS + 1)),
            "artifacts non lista": lambda e: e.update(artifacts="a.py"),
            "ts negativo": lambda e: e.update(ts=-5),
            "parent_id non valido": lambda e: e.update(parent_id="zz"),
        }
        for name, mutate in cases.items():
            e = copy.deepcopy(base)
            mutate(e)
            with self.subTest(name):
                self.assertTrue(envelope.validate(e), name)
        self.assertTrue(envelope.validate("non un oggetto"))
        with self.assertRaises(envelope.InvalidEnvelope):
            envelope.make("Esecutivo", "Esecuzione", "comando", "x")

    def test_schema_in_sync(self):
        """Validatore e schema JSON usano gli stessi campi e tipi."""
        s = json.loads((ROOT / "swarm" / "core" / "envelope.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(set(s["properties"]), envelope.FIELDS)
        self.assertEqual(tuple(s["properties"]["type"]["enum"]), envelope.TYPES)
        self.assertEqual(len(envelope.TYPES), 10)


class TestConnectome(unittest.TestCase):
    """F0-02: solo le connessioni del connettoma (L3)."""

    def setUp(self):
        self.c = Connectome(AREAS, BRAIN["connectome"])

    def ok(self, frm, to, t="task"):
        return self.c.check({"from": frm, "to": to, "type": t})[0]

    def test_allowed(self):
        for frm, to, t in [("Moderatore", "Talamo", "percept"), ("Talamo", "Esecutivo", "intent"),
                           ("Esecutivo", "Esecuzione", "task"), ("Esecuzione", "Cervelletto", "result"),
                           ("Cervelletto", "Esecuzione", "review"), ("Cervelletto", "Esecutivo", "result"),
                           ("Esecuzione", "Amigdala", "action"), ("Amigdala", "Esecuzione", "signal"),
                           ("Linguaggio", "Memoria", "memory"), ("Esecuzione/coding/Coder", "Moderatore", "signal")]:
            with self.subTest(f"{frm}->{to}"):
                self.assertTrue(self.ok(frm, to, t))

    def test_denied(self):
        for frm, to, t in [("Moderatore", "Esecuzione", "percept"), ("Moderatore", "Talamo", "task"),
                           ("Esecuzione", "Esecutivo", "result"), ("Talamo", "Esecuzione", "task"),
                           ("Amigdala", "Esecuzione", "task"), ("Esecuzione", "Moderatore", "result"),
                           ("Memoria", "Esecuzione", "memory"), ("Omeostasi", "Esecuzione", "task")]:
            with self.subTest(f"{frm}->{to}"):
                self.assertFalse(self.ok(frm, to, t))

    def test_bad_spec(self):
        with self.assertRaises(ConnectomeError):
            Connectome(AREAS, [{"from": "Talamo", "to": "Ippocampo"}])
        with self.assertRaises(ConnectomeError):
            Connectome(AREAS, [{"from": "Talamo", "to": "Esecutivo", "kind": "magica"}])
        with self.assertRaises(ConnectomeError):
            Connectome(AREAS, [{"from": "Talamo", "to": "Esecutivo", "types": ["ordine"]}])


def fake_agent(script):
    """Agente finto: risponde con il prossimo testo previsto per il suo nome."""
    calls = []

    async def run_agent(agent, env):
        calls.append((agent["name"], env["type"], env["from"]))
        return script[agent["name"]].pop(0)
    return run_agent, calls


class TestBrain(unittest.TestCase):
    def make(self, script, cfg=None, max_turns=None):
        self.tmp = tempfile.TemporaryDirectory()
        log = EventLog(Path(self.tmp.name) / "events.jsonl")
        ra, calls = fake_agent(script)
        b = Brain(cfg or copy.deepcopy(BRAIN), PROFILES, log, ra)
        b.max_turns = max_turns
        return b, calls, log

    def tearDown(self):
        if hasattr(self, "tmp"):
            self.tmp.cleanup()

    def test_flow_and_completion(self):
        """Piano -> codice -> verifica con bug -> correzione -> verifica [FATTO] -> esito al Moderatore."""
        b, calls, log = self.make({"Architetto": ["piano"], "Coder": ["scritto", "corretto"],
                                   "Revisore": ["bug riga 3", "test ok [FATTO]"]})
        env = b.start("crea x")
        run(b.bus.run_until_idle())
        self.assertEqual([c[0] for c in calls], ["Architetto", "Coder", "Revisore", "Coder", "Revisore"])
        self.assertEqual([c[1] for c in calls], ["intent", "task", "result", "review", "result"])
        self.assertIsNotNone(b.outcome)
        self.assertEqual((b.outcome["type"], b.outcome["from"]), ("result", "Esecutivo"))
        self.assertIn("[FATTO]", b.outcome["content"])
        # F0-05 / RF-03: catena completa e senza buchi dal percept all'esito
        evs = trace(load(log.path), env["trace_id"])
        sent = [e for e in evs if e["ev"] == "sent"]
        self.assertEqual(len(sent), 8)
        self.assertEqual(chain_problems(evs), [])
        self.assertEqual(sent[0]["env"]["from"], "Moderatore")
        self.assertEqual(sent[-1]["env"]["to"], "Moderatore")

    def test_premature_done_ignored(self):
        """RF-06 nella struttura: il [FATTO] dell'Architetto non chiude, il compito va comunque al Coder."""
        b, calls, _ = self.make({"Architetto": ["piano [FATTO]"], "Coder": ["ok"], "Revisore": ["[FATTO]"]})
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual([c[0] for c in calls], ["Architetto", "Coder", "Revisore"])

    def test_coder_done_not_completion(self):
        b, calls, _ = self.make({"Architetto": ["p"], "Coder": ["finito [FATTO]"], "Revisore": ["[FATTO]"]})
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual(calls[-1][0], "Revisore")

    def test_moderator_question_stops(self):
        b, calls, _ = self.make({"Architetto": ["@Moderatore quale database?"], "Coder": [], "Revisore": []})
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual(len(calls), 1)
        self.assertEqual((b.outcome["type"], b.outcome["to"]), ("signal", "Moderatore"))

    def test_moderator_mention_without_question_continues(self):
        b, calls, _ = self.make({"Architetto": ["1. piano\n@Moderatore: conferma il compito."], "Coder": ["ok"],
                                 "Revisore": ["[FATTO]"]})
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual([c[0] for c in calls], ["Architetto", "Coder", "Revisore"])

    def test_turn_limit(self):
        b, calls, _ = self.make({"Architetto": ["p"], "Coder": ["c"] * 5, "Revisore": ["bug"] * 5}, max_turns=4)
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual(len(calls), 3)  # F2-11: il 4o turno e' della verifica, il Coder non lo usa
        self.assertTrue(b.stopped)

    def test_dropped_logged(self):
        """RF-02: un messaggio lungo una connessione non prevista viene scartato e registrato."""
        b, calls, log = self.make({"Architetto": [], "Coder": [], "Revisore": []})
        env = envelope.make("Esecuzione/coding/Coder", "Esecutivo", "result", "salto il revisore")
        self.assertFalse(b.bus.publish(env))
        bad = dict(env, type="ordine")
        self.assertFalse(b.bus.publish(bad))
        run(b.bus.run_until_idle())
        self.assertEqual(calls, [])
        evs = load(log.path)
        self.assertEqual([e["ev"] for e in evs], ["dropped", "invalid"])
        self.assertIn("nessuna connessione Esecuzione -> Esecutivo", evs[0]["reason"])
        self.assertEqual(b.bus.stats["dropped"], 1)

    def test_new_area_from_config(self):
        """RF-01: un'area nuova (Linguaggio con un redattore) si aggiunge solo nel file di configurazione."""
        cfg = copy.deepcopy(BRAIN)
        ling = next(a for a in cfg["areas"] if a["name"] == "Linguaggio")
        ling.update({"kind": "llm", "swarms": [{"name": "redazione", "agents": [
            {"name": "Redattore", "profile": "Coder", "role": "Scrivi il riepilogo per il Moderatore."}]}],
            "routes": [{"when": "default", "to": "Memoria", "type": "memory"}]})
        # FH-01: un'area nuova dichiara anche il suo contratto, e chi le scrive lo prevede nel proprio
        ling["contract"] = {"tipo": "llm", "ingressi": ["task"], "uscite": {"Memoria": ["memory"]},
                            "operazioni": ["list_dir", "read_file", "search_files"],
                            "limiti": {"secondi": 600, "token": 6000, "joule": 15000}, "prova": "nessuna",
                            "violazione": "segnala"}
        ese = next(a for a in cfg["areas"] if a["name"] == "Esecutivo")
        ese["routes"] = [{"when": "default", "to": "Linguaggio", "type": "task"}]
        ese["contract"]["uscite"]["Linguaggio"] = ["task"]
        b, calls, log = self.make({"Architetto": ["riassumi"], "Redattore": ["riepilogo"], "Coder": [], "Revisore": []}, cfg)
        b.start("x")
        run(b.bus.run_until_idle())
        self.assertEqual([c[0] for c in calls], ["Architetto", "Redattore"])
        self.assertTrue(any(e["ev"] == "memory" for e in load(log.path)))
        self.assertEqual(b.agent_for(ling)["address"], "Linguaggio/redazione/Redattore")
        self.assertEqual(b.agent_for(ling)["model"], next(p for p in PROFILES if p["name"] == "Coder")["model"])

    def test_config_errors(self):
        bad = copy.deepcopy(BRAIN)
        next(a for a in bad["areas"] if a["name"] == "Esecuzione")["routes"] = [
            {"when": "default", "to": "Esecutivo", "type": "result"}]
        with self.assertRaises(ConfigError):  # route non ammessa dal connettoma
            check_config(bad, PROFILES)
        bad = copy.deepcopy(BRAIN)
        bad["areas"][1]["swarms"][0]["agents"][0]["profile"] = "Inesistente"
        with self.assertRaises(ConfigError):
            check_config(bad, PROFILES)
        bad = copy.deepcopy(BRAIN)
        bad["areas"][0]["handler"] = "magia"
        with self.assertRaises(ConfigError):
            check_config(bad, PROFILES)
        bad = copy.deepcopy(BRAIN)
        bad["areas"][1]["routes"] = [{"when": "done", "to": "Esecuzione", "type": "task"}]
        with self.assertRaises(ConfigError):  # manca il default
            check_config(bad, PROFILES)

    def test_metrics(self):
        log = EventLog(None)
        log.add_metric("Coder", turns=1, gen_tokens=100, wall_s=2.5)
        log.add_metric("Coder", turns=1, gen_tokens=50, wall_s=1.0)
        self.assertEqual(log.metrics["Coder"]["turns"], 2)
        self.assertEqual(log.metrics["Coder"]["gen_tokens"], 150)
        self.assertEqual(log.metrics["Coder"]["wall_s"], 3.5)


if __name__ == "__main__":
    unittest.main()

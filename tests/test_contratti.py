"""FH-01: contratti di nodo. Un componente senza contratto non parte; fuori dal contratto non manda, non fa, e chi
supera il bilancio viene registrato.

Nessun modello e nessuna rete. Quattro gruppi:
1. forma di un contratto (campo che manca, tipo sbagliato, operazione sconosciuta, bilancio che manca);
2. coerenza con il resto di brain.json (routes, connettoma, strumenti dell'agente, tetti dell'area);
3. il cervello al lavoro: messaggio, servizio, operazione e bilancio fuori contratto, con reazione "segnala" e "ferma";
4. il server vero con il modello sostituito: lo strumento fuori contratto non viene eseguito, il turno oltre il
   bilancio viene segnalato, l'Intermediario non esce dal suo contratto.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_contratti -v
"""
import asyncio
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import contract, envelope, intermediary  # noqa: E402
from core import events as eventlog  # noqa: E402
from core.brain import Brain, ConfigError, _Scoped, check_config  # noqa: E402
from core.connectome import Connectome  # noqa: E402
from core.events import EventLog  # noqa: E402
from tools import TOOL_SPECS  # noqa: E402
import server  # noqa: E402

CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
PROFILES = CFG["agents"]
BRAIN = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
AREAS = [a["name"] for a in BRAIN["areas"]]
LLM = {"tipo": "llm", "ingressi": ["task"], "uscite": {"Moderatore": ["signal"]}, "operazioni": ["read_file"],
       "limiti": {"secondi": 60, "token": 1000, "joule": 5000}, "prova": "nessuna", "violazione": "segnala"}


def area(cfg, name):
    return next(a for a in cfg["areas"] if a["name"] == name)


def changed(name, **fields):
    """Copia di brain.json con il contratto di un'area modificato (None = campo tolto)."""
    cfg = copy.deepcopy(BRAIN)
    c = area(cfg, name)["contract"]
    for k, v in fields.items():
        if v is None:
            c.pop(k, None)
        else:
            c[k] = v
    return cfg


# ------------------------------------------------------------------------------------------- 1. forma
class TestShape(unittest.TestCase):
    def errs(self, **fields):
        c = copy.deepcopy(LLM)
        for k, v in fields.items():
            if v is None:
                c.pop(k)
            else:
                c[k] = v
        return " | ".join(contract.shape_errors(c, AREAS))

    def test_the_real_file_has_a_valid_contract_for_every_area(self):
        self.assertEqual([a["name"] for a in BRAIN["areas"] if "contract" not in a], [])
        for a in BRAIN["areas"]:
            with self.subTest(a["name"]):
                self.assertEqual(contract.shape_errors(a["contract"], AREAS), [])
        self.assertEqual(contract.check(BRAIN), [])
        check_config(copy.deepcopy(BRAIN), PROFILES)                       # e il cervello nasce

    def test_good_contract(self):
        self.assertEqual(self.errs(), "")

    def test_every_field_is_required_and_unknown_fields_are_refused(self):
        for k in contract.CAMPI:
            with self.subTest(k):
                self.assertIn(f"manca il campo '{k}'", self.errs(**{k: None}))
        self.assertIn("campo sconosciuto 'limti'", self.errs(limti={}))
        self.assertEqual(self.errs(_nota="le note non contano"), "")
        self.assertEqual(contract.shape_errors("llm"), ["il contratto non e' un oggetto"])

    def test_malformed_values(self):
        for fields, piece in [
                ({"tipo": "neurone"}, "tipo 'neurone' non tra"),
                ({"ingressi": ["ordine"]}, "ingressi: serve un elenco"),
                ({"ingressi": ["task", "task"]}, "ingressi: serve un elenco"),
                ({"ingressi": "task"}, "ingressi: serve un elenco"),
                ({"uscite": ["Moderatore"]}, "uscite: serve un oggetto"),
                ({"uscite": {"Ippocampo": ["task"]}}, "destinatario 'Ippocampo' non dichiarato"),
                ({"uscite": {"Moderatore": []}}, "uscite verso Moderatore"),
                ({"uscite": {"Moderatore": ["ordine"]}}, "uscite verso Moderatore"),
                ({"operazioni": ["formatta_disco"]}, "operazioni sconosciute per il tipo 'llm': ['formatta_disco']"),
                ({"operazioni": ["memory"]}, "operazioni sconosciute per il tipo 'llm'"),      # un servizio non e' uno strumento
                ({"operazioni": "read_file"}, "operazioni: serve un elenco"),
                ({"limiti": {"secondi": 60, "token": 1000}}, "limiti: manca 'joule', obbligatorio per il tipo 'llm'"),
                ({"limiti": {"secondi": 0, "token": 1000, "joule": 1}}, "limiti.secondi: serve un numero maggiore di zero"),
                ({"limiti": {"secondi": True, "token": 1000, "joule": 1}}, "limiti.secondi: serve un numero"),
                ({"limiti": {"secondi": 60, "token": 1000, "joule": 1, "euro": 3}}, "bilancio sconosciuto 'euro'"),
                ({"limiti": 60}, "limiti: serve un oggetto"),
                ({"prova": "fiducia"}, "prova 'fiducia' non tra"),
                ({"violazione": "ignora"}, "violazione 'ignora' non tra")]:
            with self.subTest(fields):
                self.assertIn(piece, self.errs(**fields))

    def test_an_inactive_area_declares_nothing(self):
        off = {"tipo": "inattiva", "ingressi": [], "uscite": {}, "operazioni": [], "limiti": {}, "prova": "nessuna",
               "violazione": "segnala"}
        self.assertEqual(contract.shape_errors(off, AREAS), [])
        self.assertIn("un'area inattiva non riceve", " ".join(contract.shape_errors(dict(off, ingressi=["task"]), AREAS)))

    def test_future_component_types_have_a_shape_but_no_engine_yet(self):
        """Fogli di formule, connettori, organi e ambiente (FO-01..04, FA-04): il contratto si puo' gia' scrivere
        e controllare nella forma, ma un'area di quel tipo non parte finche' non c'e' il suo motore."""
        for tipo in ("formule", "connettore", "organo", "ambiente"):
            with self.subTest(tipo):
                c = {"tipo": tipo, "ingressi": ["action"], "uscite": {"Moderatore": ["result"]},
                     "operazioni": ["muovi", "leggi_sensore"], "limiti": {"secondi": 5}, "prova": "nessuna",
                     "violazione": "ferma"}
                self.assertEqual(contract.shape_errors(c, AREAS), [])
                self.assertIn("limiti: manca 'secondi'", " ".join(contract.shape_errors(dict(c, limiti={}), AREAS)))
                cfg = copy.deepcopy(BRAIN)
                area(cfg, "Linguaggio")["contract"] = c
                self.assertIn(f"il tipo '{tipo}' e' previsto dalla specifica ma non ha ancora un motore",
                              " | ".join(contract.check(cfg)))

    def test_the_operation_names_are_the_real_tools_and_services(self):
        tools = {t["function"]["name"] for t in TOOL_SPECS} | {intermediary.TOOL}
        self.assertEqual(set(contract.STRUMENTI), tools)
        used = {op for a in BRAIN["areas"] if a["kind"] == "deterministic" for op in a["contract"]["operazioni"]}
        self.assertLessEqual(used, set(contract.SERVIZI))


# --------------------------------------------------------------------------- 2. coerenza con brain.json
class TestCheck(unittest.TestCase):
    def errs(self, cfg):
        return " | ".join(contract.check(cfg))

    def refused(self, cfg, piece):
        self.assertIn(piece, self.errs(cfg))
        with self.assertRaises(ConfigError) as cm:                        # e il cervello non nasce
            check_config(cfg, PROFILES)
        self.assertIn("contratti non validi", str(cm.exception))
        self.assertIn(piece, str(cm.exception))

    def test_an_area_without_contract_does_not_start(self):
        for name in ("Esecuzione", "Memoria", "Linguaggio", "Rete di default", "Intermediario"):
            with self.subTest(name):
                cfg = copy.deepcopy(BRAIN)
                del area(cfg, name)["contract"]
                self.refused(cfg, f"area {name}: manca il contratto (un componente senza contratto non parte)")
        cfg = copy.deepcopy(BRAIN)
        del area(cfg, "Esecuzione")["contract"]
        with self.assertRaises(ConfigError):
            Brain(cfg, PROFILES, EventLog(None), None)

    def test_a_malformed_contract_does_not_start(self):
        self.refused(changed("Esecuzione", limiti={"secondi": 3600, "token": 25000}),
                     "area Esecuzione: contratto: limiti: manca 'joule'")
        self.refused(changed("Esecutivo", violazione=None), "area Esecutivo: contratto: manca il campo 'violazione'")

    def test_type_must_match_the_kind_of_the_area(self):
        self.refused(changed("Memoria", tipo="llm", operazioni=[], limiti={"secondi": 1, "token": 1, "joule": 1}),
                     "area Memoria: contratto: il tipo 'llm' non e' quello di un'area di kind 'deterministic'")

    def test_contract_cannot_promise_what_the_connectome_forbids(self):
        cfg = changed("Esecuzione", uscite={"Cervelletto": ["result"], "Esecutivo": ["result"], "Moderatore": ["signal"]})
        self.refused(cfg, "area Esecuzione: il contratto prevede result verso Esecutivo, ma il connettoma no")

    def test_every_route_must_be_in_the_contract(self):
        self.refused(changed("Esecutivo", uscite={"Moderatore": ["signal", "result"]}),
                     "area Esecutivo: route default manda task a Esecuzione, ma il contratto non lo prevede")
        self.refused(changed("Cervelletto", uscite={"Esecuzione": ["review"], "Moderatore": ["signal"]}),
                     "manda result a Esecutivo, ma il contratto non lo prevede")
        self.refused(changed("Talamo", uscite={"Esecutivo": ["intent"], "Memoria": ["intent"], "Amigdala": ["intent"]}),
                     "area Talamo: smistamento del Talamo manda intent a Omeostasi, ma il contratto non lo prevede")
        self.refused(changed("Memoria", uscite={}),
                     "area Memoria: gestore memoria manda result a Moderatore, ma il contratto non lo prevede")

    def test_the_receiver_must_accept_what_is_sent(self):
        self.refused(changed("Esecuzione", ingressi=["review"]),
                     "area Esecutivo: route default manda task a Esecuzione, che per contratto non lo accetta")
        self.refused(changed("Amigdala", ingressi=[]), "manda intent a Amigdala, che per contratto non lo accetta")

    def test_agent_tools_are_the_contract_operations(self):
        self.refused(changed("Esecutivo", operazioni=["list_dir", "read_file", "search_files", "write_file"]),
                     "area Esecutivo: gli strumenti dell'agente Architetto")
        cfg = copy.deepcopy(BRAIN)
        area(cfg, "Cervelletto")["swarms"][0]["agents"][0]["tools"] = ["read_file"]
        self.refused(cfg, "area Cervelletto: gli strumenti dell'agente Revisore ['read_file'] non sono le operazioni")

    def test_only_who_closes_a_task_declares_outcomes_and_needs_the_test_gate(self):
        self.refused(changed("Cervelletto", prova="nessuna"), "area Cervelletto: chi puo' chiudere un compito")
        self.refused(changed("Esecuzione", prova="test"), "area Esecuzione: chi puo' chiudere un compito")
        self.refused(changed("Memoria", prova="test"), "area Memoria: solo un'area con un modello e la route 'done'")

    def test_contract_limits_are_the_ceilings_of_the_area(self):
        cfg = copy.deepcopy(BRAIN)
        area(cfg, "Rete di default")["params"]["budget_s"] = 999
        self.refused(cfg, "area Rete di default: limiti.secondi del contratto (240) diverso da params.budget_s (999)")


# ------------------------------------------------------------------------------- 3. il cervello al lavoro
def fake_agent(script, during=None):
    calls = []

    async def run_agent(agent, env):
        calls.append(agent["name"])
        if during:
            during(agent, env)
        return script[agent["name"]].pop(0)
    return run_agent, calls


class TestRuntime(unittest.TestCase):
    def make(self, script=None, cfg=None, during=None, services=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = EventLog(Path(tmp.name) / "events.jsonl")
        self.notes = []

        async def notify(text, level="info"):
            self.notes.append((level, text))
        ra, self.calls = fake_agent(script or {"Architetto": [], "Coder": [], "Revisore": []}, during)
        return Brain(cfg or copy.deepcopy(BRAIN), PROFILES, self.log, ra, notify, services)

    def violations(self):
        return [e for e in self.log.events if e["ev"] == "contract_violation"]

    def test_normal_task_has_no_violation(self):
        b = self.make({"Architetto": ["piano"], "Coder": ["scritto"], "Revisore": ["[FATTO]"]})
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(self.calls, ["Architetto", "Coder", "Revisore"])
        self.assertEqual((self.violations(), b.violations, b.bus.stats["dropped"]), ([], 0, 0))
        self.assertEqual(b.outcome["to"], "Moderatore")

    def test_message_outside_contract_is_dropped_and_recorded(self):
        """Il connettoma lascia passare Esecutivo -> Esecuzione con qualsiasi tipo; il contratto dell'Esecutivo
        prevede solo `task`. Il messaggio non arriva, la violazione e' nel registro e il Moderatore e' avvisato."""
        b = self.make()
        env = envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "result", "mi invento un esito")
        self.assertTrue(Connectome(AREAS, BRAIN["connectome"]).check(env)[0])

        async def go():
            ok = b.bus.publish(env)
            await b.bus.run_until_idle()
            await asyncio.sleep(0)                                           # l'avviso parte appena il ciclo e' libero
            return ok
        self.assertFalse(asyncio.run(go()))
        self.assertEqual(self.calls, [])                                     # il Coder non ha lavorato
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["reaction"], e["type"], e["to"]) for e in v],
                         [("Esecutivo", "messaggio", "segnala", "result", "Esecuzione")])
        self.assertEqual(v[0]["trace_id"], env["trace_id"])
        self.assertIn("il contratto di Esecutivo non prevede messaggi result verso Esecuzione", v[0]["reason"])
        dropped = [e for e in self.log.events if e["ev"] == "dropped"]
        self.assertEqual((len(dropped), b.bus.stats["dropped"], b.violations, b.stopped), (1, 1, 1, False))
        self.assertEqual([lv for lv, _ in self.notes], ["warn"])
        self.assertIn("Contratto: messaggio scartato", self.notes[0][1])

    def test_message_outside_contract_with_reaction_ferma_stops_the_task(self):
        b = self.make(cfg=changed("Esecutivo", violazione="ferma"))
        env = envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "result", "mi invento un esito")
        b.bus.queue.append(envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "task", "lavoro in coda"))
        self.assertFalse(b.bus.publish(env))
        asyncio.run(b.bus.run_until_idle())
        self.assertTrue(b.stopped)
        self.assertEqual(self.calls, [])                                     # il lavoro in coda non e' partito
        self.assertEqual((b.outcome["type"], b.outcome["to"]), ("signal", "Moderatore"))
        self.assertIn("Compito fermato", b.outcome["content"])
        self.assertEqual(self.violations()[0]["reaction"], "ferma")

    def test_help_and_errors_always_reach_the_moderator(self):
        c = contract.Contracts(BRAIN)
        for src in ("Esecuzione", "Memoria", "Selezione", "Rete di default"):
            for t in contract.SEMPRE_AL_MODERATORE:
                self.assertTrue(c.check_message({"from": src, "to": "Moderatore", "type": t})[0], (src, t))
        self.assertTrue(c.check_message({"from": "Cervelletto/x/Revisore", "to": "Cervelletto", "type": "review"})[0])
        self.assertEqual(c.check_message({"from": "Esecuzione", "to": "Moderatore", "type": "result"})[::2],
                         (False, "Esecuzione"))                              # un esito no: non spetta al Coder
        self.assertEqual(c.check_message({"from": "Moderatore", "to": "Talamo", "type": "task"})[::2],
                         (False, "Talamo"))                                  # chi riceve non lo accetta

    def test_rule_area_sees_only_the_services_of_its_contract(self):
        async def unload():
            return "scaricato"
        b = self.make(services={"memory": "la memoria", "unload": unload, "stats": lambda: {}})
        mem, omeo = _Scoped(b, "Memoria"), _Scoped(b, "Omeostasi")
        self.assertEqual(mem.services.get("memory"), "la memoria")
        self.assertIn("memory", mem.services)
        self.assertIsNone(mem.services.get("unload"))                        # non e' nel contratto della Memoria
        self.assertNotIn("unload", mem.services)
        with self.assertRaises(KeyError):
            mem.services["unload"]
        self.assertIs(omeo.services.get("unload"), unload)                   # e' nel contratto dell'Omeostasi
        self.assertIsNone(mem.services.get("amigdala"))                      # servizio che il server non ha dato: niente
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["op"]) for e in v], [("Memoria", "operazione", "unload")])  # una volta
        self.assertIs(mem.log, b.log)                                        # il resto del cervello e' lo stesso
        mem.turns = 3
        self.assertEqual(b.turns, 3)

    def test_agent_tools_are_the_contract_operations(self):
        b = self.make()
        got = {a["area"]: a["tools"] for a in b.agents()}
        self.assertEqual(got, {n: area(BRAIN, n)["contract"]["operazioni"] for n in ("Esecutivo", "Esecuzione", "Cervelletto")})
        self.assertNotIn("write_file", got["Esecutivo"])
        self.assertNotIn("write_file", got["Cervelletto"])
        self.assertTrue(b.contracts.allows("Esecuzione", "write_file"))
        self.assertFalse(b.contracts.allows("Esecutivo", "run_command"))

    def test_operation_outside_contract_is_recorded(self):
        b = self.make()
        env = envelope.make("Talamo", "Esecutivo", "intent", "x")
        self.assertEqual(b.refuse_operation(env, "Esecutivo", "write_file"), "segnala")
        self.assertEqual(b.refuse_operation(None, "Intermediario", "run_command"), "segnala")
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["op"], e["trace_id"]) for e in v],
                         [("Esecutivo", "operazione", "write_file", env["trace_id"]),
                          ("Intermediario", "operazione", "run_command", None)])
        self.assertFalse(b.stopped)

    def test_operation_outside_contract_with_reaction_ferma_ends_the_task_after_that_turn(self):
        def during(agent, env):
            if agent["name"] == "Architetto":
                self.assertEqual(self.brain.refuse_operation(env, agent["area"], "write_file"), "ferma")
        b = self.brain = self.make({"Architetto": ["ho provato a scrivere"], "Coder": ["non dovrei lavorare"],
                                    "Revisore": []}, changed("Esecutivo", violazione="ferma"), during)
        b.start("x")
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual(self.calls, ["Architetto"])                         # il Coder non parte
        self.assertTrue(b.stopped)
        self.assertEqual((b.outcome["type"], b.outcome["to"]), ("signal", "Moderatore"))
        self.assertIn("l'area Esecutivo ha chiesto l'operazione write_file", b.outcome["content"])
        # fuori da un compito (env = None) non c'e' niente da fermare
        b2 = self.make(cfg=changed("Intermediario", violazione="ferma"))
        self.assertEqual(b2.refuse_operation(None, "Intermediario", "write_file"), "ferma")
        self.assertFalse(b2.stopped)

    def test_turn_over_budget_is_recorded_and_told(self):
        b = self.make()
        env = envelope.make("Talamo", "Esecutivo", "intent", "x")
        lim = area(BRAIN, "Esecutivo")["contract"]["limiti"]
        self.assertEqual(asyncio.run(b.account(env, "Esecutivo", lim["secondi"], lim["token"], lim["joule"])), [])
        self.assertEqual(asyncio.run(b.account(env, "Esecutivo", 12.0, None, None)), [])   # una misura che manca non si giudica
        self.assertEqual(self.violations(), [])
        over = asyncio.run(b.account(env, "Esecutivo", lim["secondi"] + 0.5, lim["token"] + 1, None))
        self.assertEqual([(o["bilancio"], o["limite"]) for o in over], [("secondi", lim["secondi"]), ("token", lim["token"])])
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["bilancio"], e["reaction"]) for e in v],
                         [("Esecutivo", "bilancio", "secondi", "segnala"), ("Esecutivo", "bilancio", "token", "segnala")])
        self.assertEqual(len(self.notes), 1)
        self.assertIn("il turno dell'area Esecutivo ha superato il bilancio", self.notes[0][1])
        self.assertFalse(b.stopped)
        # un'area a regole non ha bilancio: niente da giudicare
        self.assertEqual(asyncio.run(b.account(env, "Memoria", 9999, 9999, 9999)), [])

    def test_turn_over_budget_with_reaction_ferma_stops_the_task(self):
        b = self.make(cfg=changed("Esecuzione", violazione="ferma"))
        env = envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "task", "x")
        over = asyncio.run(b.account(env, "Esecuzione", 10, 10, 10 ** 9))
        self.assertEqual([o["bilancio"] for o in over], ["joule"])
        self.assertTrue(b.stopped)
        asyncio.run(b.bus.run_until_idle())
        self.assertEqual((b.outcome["type"], b.outcome["to"]), ("signal", "Moderatore"))
        self.assertIn("Compito fermato", self.notes[0][1])
        b2 = self.make(cfg=changed("Intermediario", violazione="ferma"))     # fuori dal bus: registrato, niente da fermare
        self.assertEqual(len(asyncio.run(b2.account(None, "Intermediario", 10 ** 6, None, None))), 1)
        self.assertFalse(b2.stopped)


# ------------------------------------------------------------------- 4. il server, con il modello sostituito
class TestServer(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.ws = self.base / "workspace"
        (self.ws / "demo").mkdir(parents=True)
        (self.ws / "demo" / "calc.py").write_text("def somma(a, b):\n    return a + b\n", encoding="utf-8")
        (self.base / "sessions").mkdir()
        mem = self.base / "memory"
        self.patches = [mock.patch.object(server, n, v) for n, v in (
            ("SESS_DIR", self.base / "sessions"), ("SNAP_DIR", self.base / "snapshots"),
            ("PROJECTS_PATH", mem / "progetti.jsonl"), ("MEMORY_PATH", mem / "episodes.jsonl"),
            ("STATE_PATH", mem / "stato.json"), ("PROPOSALS_PATH", mem / "proposte.json"),
            ("PLANS_DIR", self.base / "piani"), ("STAGES_PATH", mem / "tappe.json"),
            ("INTER_PATH", mem / "intermediario.json"), ("REPORT_DIR", self.base / "report"),
            ("DEMAND_PATH", mem / "turn_demand.json"), ("REPLAY_DIR", mem / "replay"),
            ("REPLAY_ARCHIVE", self.base / "archive"), ("CPM_PATH", mem / "cpm01.json"),
            ("CFG_PATH", self.base / "config.json"), ("load_cfg", self.load_cfg))]
        for p in self.patches:
            p.start()
        s = self.s = server.Swarm()
        self.replies, self.offered = [], []

        async def no_model(model):
            s.loaded_model = model

        async def chat(a, msgs, eid, use_tools, think=None):
            self.offered.append((a["name"], list(a.get("tools") or [])))
            text, calls, tokens = self.replies.pop(0)
            s.turn_tokens += tokens
            s.last_stats = {"model": a["model"], "gen_tokens": tokens, "done_reason": "stop"}
            return text, "", calls
        s.ensure_model, s.chat = no_model, chat

    def load_cfg(self):
        cfg = json.loads(json.dumps(CFG))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)],
                   auto_approve_commands=False, energy_baseline_s=0, replay_records=False, cpm01={"enabled": False})
        return cfg

    async def asyncTearDown(self):
        self.s.shutting_down = True
        for t in (self.s.run_task, self.s.queue_task, self.s.inter_task):
            if t and not t.done():
                t.cancel()
        await asyncio.sleep(0)
        await self.s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def violations(self):
        return [e for e in eventlog.load(self.s.events.path) if e["ev"] == "contract_violation"]

    def notes(self):
        return " | ".join(e.get("text", "") for e in self.s.transcript if e.get("kind") == "system")

    async def turn(self, area_name, replies, trigger=("Talamo", "intent")):
        s = self.s
        self.replies = list(replies)
        agent = s.brain.agent_for(s.brain.areas[area_name])
        env = envelope.make(trigger[0], area_name, trigger[1], "compito di prova")
        text = await s.run_agent_bus(agent, env)
        self.assertEqual(self.replies, [], "non tutte le risposte previste sono state chieste")
        return text, env

    def test_the_server_gives_the_brain_only_known_services(self):
        self.assertLessEqual(set(self.s.brain.services), set(contract.SERVIZI))

    async def test_tool_outside_contract_is_not_executed(self):
        """L'Architetto pianifica e non scrive: una chiamata a write_file non parte, resta nel registro come
        violazione di contratto e il Moderatore la legge in chat. Il turno prosegue (reazione "segnala")."""
        write = [{"function": {"name": "write_file", "arguments": {"path": "demo/abuso.py", "content": "x = 1\n"}}}]
        text, env = await self.turn("Esecutivo", [("Scrivo io il file.", write, 30), ("Piano: il Coder scrive demo/abuso.py.", [], 30)])
        self.assertFalse((self.ws / "demo" / "abuso.py").exists())
        self.assertEqual(self.offered[0], ("Architetto", ["list_dir", "read_file", "search_files"]))
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["op"], e["reaction"], e["trace_id"]) for e in v],
                         [("Esecutivo", "operazione", "write_file", "segnala", env["trace_id"])])
        entry = next(e for e in self.s.transcript if e.get("kind") == "agent")
        self.assertIn("ERRORE: write_file non e' tra le operazioni dell'area Esecutivo", entry["tools"][0]["result"])
        self.assertIn("Il lavoro sui file spetta al Coder", entry["tools"][0]["result"])
        self.assertIn("Contratto: Architetto ha chiesto write_file", self.notes())
        self.assertTrue(text.endswith("Piano: il Coder scrive demo/abuso.py."))
        self.assertFalse(self.s.brain.stopped)

    async def test_tool_inside_contract_runs_and_leaves_no_violation(self):
        read = [{"function": {"name": "read_file", "arguments": {"path": "demo/calc.py"}}}]
        await self.turn("Esecutivo", [("Leggo.", read, 30), ("Piano pronto.", [], 30)])
        entry = next(e for e in self.s.transcript if e.get("kind") == "agent")
        self.assertIn("def somma(a, b)", entry["tools"][0]["result"])
        self.assertEqual(self.violations(), [])
        self.assertNotIn("Contratto:", self.notes())

    async def test_tool_outside_contract_with_reaction_ferma_closes_the_turn(self):
        s = self.s
        s.brain.contracts.by["Esecutivo"] = dict(s.brain.contracts.by["Esecutivo"], violazione="ferma")
        write = [{"function": {"name": "write_file", "arguments": {"path": "demo/abuso.py", "content": "x = 1\n"}}}]
        text, _ = await self.turn("Esecutivo", [("Scrivo io il file.", write, 30)])    # nessuna seconda chiamata al modello
        self.assertFalse((self.ws / "demo" / "abuso.py").exists())
        self.assertTrue(s.brain.stopped)
        self.assertIn("turno chiuso: operazione fuori dal contratto", text)
        self.assertEqual(self.violations()[0]["reaction"], "ferma")

    async def test_turn_over_the_token_budget_is_recorded_and_told(self):
        lim = self.s.brain.contracts.by["Esecutivo"]["limiti"]["token"]
        await self.turn("Esecutivo", [("Un piano lunghissimo.", [], lim + 500)])
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["bilancio"], e["limite"], e["misura"]) for e in v],
                         [("Esecutivo", "bilancio", "token", lim, lim + 500)])
        self.assertIn("il turno dell'area Esecutivo ha superato il bilancio (token", self.notes())
        turn = [e for e in eventlog.load(self.s.events.path) if e["ev"] == "turn"]
        self.assertEqual(turn[0]["tokens"], lim + 500)                       # la misura e' quella del registro dei turni

    async def test_the_intermediary_stays_inside_its_contract(self):
        s = self.s
        name = intermediary.NAME
        self.assertEqual(s.inter_agent()["tools"], ["list_dir", "read_file", "search_files", "istruzione"])
        write = [{"function": {"name": "write_file", "arguments": {"path": "demo/abuso.py", "content": "x = 1\n"}}}]
        self.replies = [("Sistemo io.", write, 40), ("Non posso scrivere file: lo chiedo allo swarm.", [], 40)]
        await s.user_message("Correggi tu il file.", channel=name)
        for _ in range(600):
            if s.inter_task is None and not s.inter_busy and not s.inter_todo:
                break
            await asyncio.sleep(0.01)
        else:
            self.fail("l'Intermediario non ha finito")
        self.assertEqual(self.replies, [])
        self.assertFalse((self.ws / "demo" / "abuso.py").exists())
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["op"], e["trace_id"]) for e in v],
                         [(name, "operazione", "write_file", None)])
        # con un contratto senza `istruzione` lo strumento non viene nemmeno offerto al modello
        s.brain.contracts.by[name] = dict(s.brain.contracts.by[name], operazioni=["read_file"])
        a = s.inter_agent()
        self.assertEqual((a["tools"], [t["function"]["name"] for t in a["specs"]]), (["read_file"], ["read_file"]))

    async def test_the_intermediary_over_budget_is_recorded(self):
        s = self.s
        name = intermediary.NAME
        lim = s.brain.contracts.by[name]["limiti"]["token"]
        self.replies = [("Una risposta lunghissima.", [], lim + 100)]
        await s.user_message("Come va?", channel=name)
        for _ in range(600):
            if s.inter_task is None and not s.inter_busy and not s.inter_todo:
                break
            await asyncio.sleep(0.01)
        else:
            self.fail("l'Intermediario non ha finito")
        await asyncio.sleep(0.05)
        v = self.violations()
        self.assertEqual([(e["area"], e["kind"], e["bilancio"], e["trace_id"]) for e in v], [(name, "bilancio", "token", None)])
        self.assertIn(f"il turno dell'area {name} ha superato il bilancio", self.notes())


if __name__ == "__main__":
    unittest.main()

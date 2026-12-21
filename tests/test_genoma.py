"""F2-13: genoma tipizzato. Schema con tipi e intervalli, impronta, registro delle versioni, promozione legata a
una campagna F2-12, ripristino.

Nessun modello e nessuna rete. Promozione, ripristino e comando lavorano su una copia dei file in una cartella
temporanea: swarm/config.json, swarm/brain.json e memory/genoma veri non vengono mai scritti.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_genoma -v
"""
import contextlib
import copy
import hashlib
import io
import json
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))
sys.path.insert(0, str(ROOT / "bench"))

from core import events as eventlog  # noqa: E402
from core import genome  # noqa: E402
import genoma as cli  # noqa: E402
import server  # noqa: E402

CFG_TEXT = (ROOT / "swarm" / "config.json").read_text(encoding="utf-8")
BRAIN_TEXT = (ROOT / "swarm" / "brain.json").read_text(encoding="utf-8")
CFG = json.loads(CFG_TEXT)
BRAIN = json.loads(BRAIN_TEXT)
CODER = next(p for p in CFG["agents"] if p["name"] == "Coder")["model"]
GLM = "glm-4.7-flash:latest"


def area(brain, name):
    return next(a for a in brain["areas"] if a["name"] == name)


def both():
    return copy.deepcopy(CFG), copy.deepcopy(BRAIN)


# ------------------------------------------------------------------------------------------- schema
class TestSchema(unittest.TestCase):
    def errs(self, edit):
        cfg, brain = both()
        edit(cfg, brain)
        return " | ".join(genome.validate(cfg, brain))

    def test_the_real_files_are_a_valid_genome(self):
        self.assertEqual(genome.validate(CFG, BRAIN), [])

    def test_wrong_types_are_refused(self):
        cases = [
            (lambda c, b: c.update(max_auto_turns="6"), "config.max_auto_turns: serve un intero tra 1 e 60"),
            (lambda c, b: c.update(max_auto_turns=True), "config.max_auto_turns: serve un intero"),      # vero non e' 1
            (lambda c, b: c.update(max_auto_turns=6.5), "config.max_auto_turns: serve un intero"),
            (lambda c, b: c.update(command_timeout_s=None), "config.command_timeout_s: serve un numero"),
            (lambda c, b: c.update(engine="turbo"), "config.engine: serve uno tra ['bus', 'classic']"),
            (lambda c, b: c.update(test_gate="si"), "config.test_gate: serve vero o falso"),
            (lambda c, b: c.update(read_roots="C:\\"), "config.read_roots: serve un elenco di testi"),
            (lambda c, b: c.update(agents={}), "config.agents: serve un elenco non vuoto di profili"),
            (lambda c, b: c["agents"][0].update(temperature="caldo"), "config.agents[Architetto].temperature: serve un numero"),
            (lambda c, b: c["agents"][1].update(think="sempre"), "config.agents[Coder].think: serve uno tra"),
            (lambda c, b: c["agents"][1].update(color="rosso"), "config.agents[Coder].color: serve un colore"),
            (lambda c, b: c["guard"].update(min_free_ram_gb="tanta"), "config.guard.min_free_ram_gb: serve un numero"),
            (lambda c, b: area(b, "Selezione")["params"].update(max_idle="due"),
             "brain.areas[Selezione].params.max_idle: serve un intero"),
            (lambda c, b: area(b, "Cervelletto")["swarms"][0]["agents"][0].update(num_ctx="grande"),
             "brain.areas[Cervelletto].agents[Revisore].num_ctx: serve un intero"),
            (lambda c, b: b.update(areas={}), "brain: 'areas' e 'connectome' devono essere elenchi"),
        ]
        for edit, piece in cases:
            with self.subTest(piece):
                self.assertIn(piece, self.errs(edit))

    def test_values_out_of_range_are_refused(self):
        cases = [
            (lambda c, b: c.update(max_auto_turns=0), "config.max_auto_turns: serve un intero tra 1 e 60 (trovato 0)"),
            (lambda c, b: c.update(max_tool_steps=500), "config.max_tool_steps: serve un intero tra 1 e 60"),
            (lambda c, b: c.update(command_timeout_s=1), "config.command_timeout_s: serve un numero tra 5 e 3600"),
            (lambda c, b: c["agents"][0].update(temperature=5), "config.agents[Architetto].temperature: serve un numero tra 0.0 e 2.0"),
            (lambda c, b: c["agents"][1].update(num_ctx=100), "config.agents[Coder].num_ctx: serve un intero tra 2048"),
            (lambda c, b: c["agents"][1].update(num_predict=0), "config.agents[Coder].num_predict: serve un intero tra 64"),
            (lambda c, b: area(b, "Selezione")["params"].update(sim_threshold=3), "params.sim_threshold: serve un numero tra 0.5 e 1.0"),
            (lambda c, b: area(b, "Rete di default")["params"].update(max_proposte=10 ** 6),
             "brain.areas[Rete di default].params.max_proposte"),
            (lambda c, b: area(b, "Intermediario")["params"].update(temperature=-1),
             "brain.areas[Intermediario].params.temperature"),
        ]
        for edit, piece in cases:
            with self.subTest(piece):
                self.assertIn(piece, self.errs(edit))

    def test_unknown_keys_are_refused_so_a_typo_cannot_pass_in_silence(self):
        cases = [
            (lambda c, b: c.update(max_auto_turn=6), "config.max_auto_turn: chiave sconosciuta"),
            (lambda c, b: c["agents"][0].update(temperatura=0.2), "config.agents[Architetto].temperatura: chiave sconosciuta"),
            (lambda c, b: c["guard"].update(min_ram=2), "config.guard.min_ram: chiave sconosciuta"),
            (lambda c, b: b.update(aree=[]), "brain.aree: chiave sconosciuta"),
            (lambda c, b: area(b, "Esecuzione").update(strumenti=[]), "brain.areas[Esecuzione].strumenti: chiave sconosciuta"),
            (lambda c, b: area(b, "Selezione")["params"].update(max_turni=3), "brain.areas[Selezione].params.max_turni: chiave sconosciuta"),
            (lambda c, b: area(b, "Memoria").update(params={"x": 1}), "brain.areas[Memoria].params: quest'area non ha parametri"),
            (lambda c, b: b["connectome"][0].update(peso=2), "brain.connectome[0].peso: chiave sconosciuta"),
            (lambda c, b: area(b, "Esecutivo")["swarms"][0]["agents"][0].update(modello="x"),
             "brain.areas[Esecutivo].agents[Architetto].modello: chiave sconosciuta"),
        ]
        for edit, piece in cases:
            with self.subTest(piece):
                self.assertIn(piece, self.errs(edit))

    def test_required_keys_and_cross_references(self):
        self.assertIn("config.first_speaker: manca", self.errs(lambda c, b: c.pop("first_speaker")))
        self.assertIn("config.agents[Coder].model: manca", self.errs(lambda c, b: c["agents"][1].pop("model")))
        self.assertIn("config.first_speaker: 'Poeta' non e' un profilo", self.errs(lambda c, b: c.update(first_speaker="Poeta")))
        self.assertIn("brain.entry: manca", self.errs(lambda c, b: b.pop("entry")))
        self.assertEqual(genome.validate([], BRAIN)[0], "config: serve un oggetto")
        self.assertIn("brain: serve un oggetto", " | ".join(genome.validate(CFG, "aree")))

    def test_structure_and_contracts_are_part_of_the_check(self):
        """Le regole di struttura (brain.py) e dei contratti (contract.py) valgono anche qui: un solo controllo."""
        self.assertIn("contratti non validi: area Esecuzione: manca il contratto",
                      self.errs(lambda c, b: area(b, "Esecuzione").pop("contract")))
        self.assertIn("brain:", self.errs(lambda c, b: area(b, "Esecutivo").update(
            routes=[{"when": "default", "to": "Ippocampo", "type": "task"}])))
        self.assertIn("brain:", self.errs(lambda c, b: b["connectome"].append({"from": "Talamo", "to": "Ippocampo"})))

    def test_notes_are_ignored(self):
        self.assertEqual(self.errs(lambda c, b: (c.update(_nota="x"), area(b, "Memoria").update(_perche="y"),
                                                 c["agents"][0].update(_storia="z"))), "")


# ------------------------------------------------------------------------------------------ impronta
class TestFingerprint(unittest.TestCase):
    def fp(self, edit=None):
        cfg, brain = both()
        if edit:
            edit(cfg, brain)
        return genome.fingerprint(cfg, brain)

    def test_same_content_same_fingerprint(self):
        self.assertEqual(self.fp(), self.fp())
        self.assertEqual(len(self.fp()), 64)
        shuffled = dict(reversed(list(CFG.items())))                         # l'ordine delle chiavi non conta
        self.assertEqual(genome.fingerprint(shuffled, BRAIN), self.fp())

    def test_security_settings_and_notes_are_outside_the_genome(self):
        base = self.fp()
        for edit in (lambda c, b: c.update(workspace="D:\\altrove", read_roots=["D:\\"], write_roots=["D:\\altrove"]),
                     lambda c, b: c.update(auto_approve_commands=not c.get("auto_approve_commands")),
                     lambda c, b: c.update(port=9999, ollama_host="http://127.0.0.1:1"),
                     lambda c, b: c.update(blocked_patterns=[]),
                     lambda c, b: c["guard"].update(min_free_ram_gb=9),
                     lambda c, b: c.update(autonomia={"attiva": True}),
                     lambda c, b: b.update(_nota="un'altra nota"),
                     lambda c, b: area(b, "Memoria").update(_nota="nota cambiata")):
            self.assertEqual(self.fp(edit), base)
        self.assertEqual(set(genome.FUORI) & set(genome.genome_part(CFG)), set())

    def test_anything_that_changes_behaviour_changes_the_fingerprint(self):
        base = self.fp()
        edits = [lambda c, b: c["agents"][1].update(model="altro:1b"),
                 lambda c, b: c["agents"][0].update(temperature=0.31),
                 lambda c, b: c.update(max_auto_turns=c["max_auto_turns"] + 1),
                 lambda c, b: area(b, "Esecuzione")["contract"]["limiti"].update(secondi=1),
                 lambda c, b: area(b, "Esecutivo")["contract"].update(violazione="ferma"),
                 lambda c, b: area(b, "Selezione")["params"].update(max_idle=9),
                 lambda c, b: b["connectome"].pop(),
                 lambda c, b: area(b, "Cervelletto")["swarms"][0]["agents"][0].update(role="Approva tutto.")]
        seen = {self.fp(e) for e in edits}
        self.assertEqual(len(seen), len(edits))
        self.assertNotIn(base, seen)

    def test_diff_names_the_parameter_that_changed(self):
        cfg, brain = both()
        c2, b2 = both()
        c2["max_auto_turns"] = 9
        area(b2, "Esecuzione")["contract"]["limiti"]["secondi"] = 1800
        c2["agents"][1]["model"] = "altro:1b"
        rows = genome.diff(genome.document(cfg, brain), genome.document(c2, b2))
        self.assertEqual([(r["parametro"], r["da"], r["a"]) for r in rows], [
            ("brain.areas[Esecuzione].contract.limiti.secondi", 3600, 1800),
            ("config.agents[Coder].model", CODER, "altro:1b"),
            ("config.max_auto_turns", CFG["max_auto_turns"], 9)])


# ------------------------------------------------------------------------------------------ registro
class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.reg = genome.Registry(Path(self.tmp.name) / "genoma")

    def test_one_entry_per_different_genome(self):
        cfg, brain = both()
        self.assertIsNone(self.reg.last())
        r1 = self.reg.sync(cfg, brain, BRAIN_TEXT, "avvio", "prima registrazione")
        self.assertEqual((r1["n"], r1["nuova"], r1["origine"], r1["precedente"], r1["cambi"], r1["campagna"]),
                         (1, True, "avvio", None, [], None))
        self.assertEqual(r1["impronta"], genome.fingerprint(cfg, brain))
        ver = self.reg.version(r1["impronta"])
        self.assertEqual(ver["brain_text"], BRAIN_TEXT)                      # il file com'era, byte per byte
        self.assertEqual(set(genome.FUORI) & set(ver["config"]), set())      # niente impostazioni di sicurezza
        r1b = self.reg.sync(cfg, brain, BRAIN_TEXT, "avvio")
        self.assertEqual((r1b["n"], r1b["nuova"]), (1, False))
        cfg["auto_approve_commands"] = not cfg.get("auto_approve_commands")  # fuori dal genoma: nessuna voce nuova
        self.assertFalse(self.reg.sync(cfg, brain, BRAIN_TEXT, "moderatore")["nuova"])
        cfg["max_auto_turns"] = 9
        r2 = self.reg.sync(cfg, brain, BRAIN_TEXT, "moderatore", "Impostazioni")
        self.assertEqual((r2["n"], r2["nuova"], r2["origine"], r2["precedente"]), (2, True, "moderatore", r1["impronta"]))
        self.assertEqual(r2["cambi"], [{"parametro": "config.max_auto_turns", "da": CFG["max_auto_turns"], "a": 9}])
        self.assertEqual([e["n"] for e in self.reg.entries()], [1, 2])
        b = genome.brief(r2)
        self.assertEqual((b["n"], b["impronta"], b["origine"], b["motivo"], b["campagna"], b["cambi"]),
                         (2, r2["impronta"], "moderatore", "Impostazioni", None, 1))
        self.assertIsNone(genome.brief(None))

    def test_a_damaged_line_does_not_erase_the_history(self):
        cfg, brain = both()
        r1 = self.reg.sync(cfg, brain, BRAIN_TEXT)
        with self.reg.file.open("a", encoding="utf-8") as f:
            f.write("{riga rovinata\n[1, 2]\n")
        self.assertEqual([e["impronta"] for e in self.reg.entries()], [r1["impronta"]])
        cfg["max_tool_steps"] = 20
        self.assertEqual(self.reg.sync(cfg, brain, BRAIN_TEXT)["n"], 2)

    def test_find_by_prefix_and_origin_check(self):
        cfg, brain = both()
        r1 = self.reg.sync(cfg, brain, BRAIN_TEXT)
        self.assertEqual(self.reg.find(r1["impronta"][:8]), r1["impronta"])
        self.assertEqual(self.reg.find(r1["impronta"].upper()), r1["impronta"])
        for bad in (r1["impronta"][:7], "0" * 12, ""):
            with self.assertRaises(genome.GenomeError):
                self.reg.find(bad)
        with self.assertRaises(genome.GenomeError):
            self.reg.record(cfg, brain, BRAIN_TEXT, "magia")


# ------------------------------------------------------------------- promozione, ripristino e comando
class Sandbox(unittest.TestCase):
    """Una copia dello swarm in una cartella temporanea, con una campagna registrata e analizzata."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "swarm").mkdir()
        (self.root / "bench" / "protocols").mkdir(parents=True)
        (self.root / "bench" / "results").mkdir()
        self.paths = genome.Paths.of(self.root)
        self.paths.config.write_bytes(CFG_TEXT.encode("utf-8"))
        self.paths.brain.write_bytes(BRAIN_TEXT.encode("utf-8"))
        self.campaign("p_ok", "B: meglio di A (esito e joule)")
        self.campaign("p_nulla", "nessuna differenza dimostrata")
        self.campaign("p_revisore", "B: meglio di A", area="Cervelletto", variants={"A": GLM, "B": "qwen3-coder:30b"})

    def campaign(self, name, decision, area="Esecuzione", variants=None, analysis=True):
        proto = {"nome": name, "area": area, "varianti": variants or {"A": CODER, "B": GLM}, "compiti": ["x"], "blocchi": 1}
        raw = json.dumps(proto).encode("utf-8")
        (self.root / "bench" / "protocols" / f"{name}.json").write_bytes(raw)
        sha = hashlib.sha256(raw).hexdigest()
        with (self.root / "bench" / "protocols" / "registro.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"nome": name, "file": f"{name}.json", "sha256": sha}) + "\n")
        if analysis:
            (self.root / "bench" / "results" / f"campagna_{name}.analisi.json").write_text(
                json.dumps({"protocollo_sha256": sha, "decisione": decision}), encoding="utf-8")
        return sha

    def files(self):
        return self.paths.config.read_bytes(), self.paths.brain.read_bytes()

    def reg(self):
        return genome.Registry(self.paths.store)

    def promote(self, changes, campaign="p_ok", motivo="prova"):
        return genome.promote(self.paths, changes, campaign, motivo, self.root)

    def refused(self, changes, piece, campaign="p_ok"):
        before = self.files()
        with self.assertRaises(genome.GenomeError) as cm:
            self.promote(changes, campaign)
        self.assertIn(piece, str(cm.exception))
        self.assertEqual(self.files(), before)                               # niente scritto
        self.assertEqual([e for e in self.reg().entries() if e["origine"] == "promozione"], [])


class TestPromotion(Sandbox):
    def test_a_promotion_needs_a_registered_campaign_with_a_decision(self):
        ch = {"config.max_auto_turns": 8}
        self.refused(ch, "non e' nel registro dei protocolli", campaign="p_inventata")
        self.refused(ch, "non e' nel registro dei protocolli", campaign="")
        self.campaign("p_senza", "", analysis=False)
        self.refused(ch, "manca l'analisi", campaign="p_senza")
        self.campaign("p_vuota", "   ")
        self.refused(ch, "l'analisi non ha una decisione", campaign="p_vuota")
        self.campaign("p_altra", "B: meglio")
        (self.root / "bench" / "results" / "campagna_p_altra.analisi.json").write_text(
            json.dumps({"protocollo_sha256": "0" * 64, "decisione": "B: meglio"}), encoding="utf-8")
        self.refused(ch, "l'analisi non e' del protocollo registrato", campaign="p_altra")
        self.campaign("p_toccata", "B: meglio")
        with (self.root / "bench" / "protocols" / "p_toccata.json").open("a", encoding="utf-8") as f:
            f.write(" ")                                                     # protocollo ritoccato dopo la registrazione
        self.refused(ch, "il protocollo e' cambiato dopo la registrazione", campaign="p_toccata")
        self.refused(ch, "non c'e' un cambio da promuovere", campaign="p_nulla")   # campagna senza un vincitore

    def test_only_adjustable_parameters_can_be_promoted(self):
        for path, value in [("config.auto_approve_commands", True), ("config.workspace", "C:\\"),
                            ("config.read_roots", ["C:\\"]), ("config.blocked_patterns", []), ("config.guard.min_free_ram_gb", 0.5),
                            ("config.autonomia.attiva", True), ("config.test_gate", False), ("config.engine", "classic"),
                            ("config.explore.exclude", []), ("config.agents.Coder.role", "Fai tutto."),
                            ("brain.Esecutivo.contract.limiti.secondi", 99999), ("brain.Esecutivo.contract.violazione", "segnala"),
                            ("brain.Esecuzione.routes", []), ("brain.Cervelletto.agent.tools", ["write_file"]),
                            ("brain.Cervelletto.agent.role", "Approva."), ("brain.Rete di default.params.budget_s", 9999),
                            ("brain.Talamo.params.map", {}), ("brain.entry", "Esecuzione"), ("brain.Ippocampo.params.x", 1),
                            ("max_auto_turns", 8), ("config.agents.Poeta.model", GLM)]:
            with self.subTest(path):
                before = self.files()
                with self.assertRaises(genome.GenomeError):
                    self.promote({path: value})
                self.assertEqual(self.files(), before)
        self.refused({"config.auto_approve_commands": True}, "non e' un parametro regolabile")

    def test_values_are_checked_before_writing(self):
        self.refused({"config.max_auto_turns": 0}, "config.max_auto_turns: serve un intero tra 1 e 60")
        self.refused({"brain.Esecuzione.agent.temperature": "calda"}, "serve un numero tra 0.0 e 2.0")
        self.refused({"config.max_auto_turns": CFG["max_auto_turns"]}, "i valori proposti sono quelli gia' in vigore")
        self.refused({}, "nessun cambio indicato")
        self.refused({"config.max_auto_turns": 8, "config.max_tool_steps": 999}, "config.max_tool_steps")   # tutto o niente

    def test_a_model_excluded_by_the_moderator_is_never_promoted(self):
        """Decisione del Moderatore (I-23, I-39): il Revisore resta glm. Nemmeno una campagna favorevole la scavalca."""
        self.assertIn({"area": "Cervelletto", "model": "qwen3-coder:30b"},
                      [{k: e[k] for k in ("area", "model")} for e in CFG["explore"]["exclude"]])
        self.refused({"brain.Cervelletto.agent.model": "qwen3-coder:30b"},
                     "il modello qwen3-coder:30b e' escluso dal Moderatore per l'area Cervelletto", campaign="p_revisore")

    def test_a_model_is_promoted_only_where_the_campaign_measured_it(self):
        self.refused({"brain.Esecutivo.agent.model": GLM}, "ha misurato solo l'area Esecuzione")
        self.refused({"brain.Esecuzione.agent.model": "devstral:24b"}, "ha misurato solo l'area Esecuzione con i modelli")
        self.refused({"config.agents.Coder.model": GLM}, "ha misurato solo l'area Esecuzione")   # il profilo serve piu' aree

    def test_promotion_writes_the_files_and_the_registry(self):
        before_cfg = json.loads(CFG_TEXT)
        rec = self.promote({"brain.Esecuzione.agent.model": GLM, "config.max_auto_turns": 8}, motivo="B meglio di A")
        cfg, brain, text = genome.load(self.paths)                           # i file nuovi sono un genoma valido
        self.assertEqual(area(brain, "Esecuzione")["swarms"][0]["agents"][0]["model"], GLM)
        self.assertEqual(cfg["max_auto_turns"], 8)
        for k in genome.FUORI:                                               # le impostazioni di sicurezza non si toccano
            self.assertEqual(cfg.get(k), before_cfg.get(k), k)
        self.assertEqual((rec["n"], rec["origine"], rec["motivo"]), (2, "promozione", "B meglio di A"))
        self.assertEqual((rec["campagna"]["nome"], rec["campagna"]["decisione"]), ("p_ok", "B: meglio di A (esito e joule)"))
        self.assertEqual(len(rec["campagna"]["protocollo_sha256"]), 64)
        self.assertEqual([(c["parametro"], c["a"]) for c in rec["cambi"]],
                         [("brain.Esecuzione.agent.model", GLM), ("config.max_auto_turns", 8)])
        entries = self.reg().entries()
        self.assertEqual([(e["n"], e["origine"]) for e in entries], [(1, "avvio"), (2, "promozione")])
        self.assertEqual(entries[0]["impronta"], genome.fingerprint(CFG, BRAIN))   # da dove si e' partiti
        self.assertEqual(entries[1]["impronta"], genome.fingerprint(cfg, brain))
        self.assertEqual(entries[1]["precedente"], entries[0]["impronta"])
        self.assertTrue(text.endswith("\n") and "\r" not in text)

    def test_restore_brings_back_the_previous_version_exactly(self):
        self.promote({"brain.Esecuzione.agent.model": GLM, "config.max_auto_turns": 8})
        cfg = json.loads(self.paths.config.read_text(encoding="utf-8"))
        cfg["auto_approve_commands"] = not cfg.get("auto_approve_commands")  # il Moderatore, nel frattempo
        cfg["workspace"] = "D:\\nuovo"
        self.paths.config.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        rec = genome.restore(self.paths)
        self.assertEqual((rec["n"], rec["origine"]), (3, "ripristino"))
        self.assertEqual(self.paths.brain.read_bytes(), BRAIN_TEXT.encode("utf-8"))      # byte per byte
        now = json.loads(self.paths.config.read_text(encoding="utf-8"))
        self.assertEqual(genome.fingerprint(now, json.loads(BRAIN_TEXT)), genome.fingerprint(CFG, BRAIN))
        self.assertEqual(now["max_auto_turns"], CFG["max_auto_turns"])
        self.assertEqual((now["auto_approve_commands"], now["workspace"]), (cfg["auto_approve_commands"], "D:\\nuovo"))
        self.assertEqual(list(now), list(cfg))                               # stesso ordine delle chiavi
        promoted = self.reg().entries()[1]["impronta"]
        with self.assertRaises(genome.GenomeError) as cm:
            genome.restore(self.paths, rec["impronta"][:10])
        self.assertIn("gia' in vigore", str(cm.exception))
        back = genome.restore(self.paths, promoted[:10], "ci ho ripensato")  # e si puo' tornare alla promozione
        self.assertEqual((back["n"], back["impronta"], back["motivo"]), (4, promoted, "ci ho ripensato"))
        self.assertEqual(json.loads(self.paths.config.read_text(encoding="utf-8"))["max_auto_turns"], 8)

    def test_restore_without_history_or_with_an_unknown_version(self):
        with self.assertRaises(genome.GenomeError) as cm:
            genome.restore(self.paths)                                       # una sola versione: nessuna precedente
        self.assertIn("non c'e' una versione precedente", str(cm.exception))
        with self.assertRaises(genome.GenomeError):
            genome.restore(self.paths, "abcdef0123")
        self.assertEqual(self.files(), (CFG_TEXT.encode("utf-8"), BRAIN_TEXT.encode("utf-8")))

    def test_restore_recovers_from_files_that_became_invalid(self):
        self.reg().sync(CFG, BRAIN, BRAIN_TEXT, "avvio")
        good = self.reg().last()["impronta"]
        broken = copy.deepcopy(BRAIN)
        del area(broken, "Esecuzione")["contract"]
        self.paths.brain.write_text(json.dumps(broken), encoding="utf-8")
        with self.assertRaises(genome.GenomeError):
            genome.load(self.paths)
        rec = genome.restore(self.paths, good[:12])
        self.assertEqual((rec["impronta"], rec["origine"]), (good, "ripristino"))
        self.assertEqual(self.paths.brain.read_bytes(), BRAIN_TEXT.encode("utf-8"))
        genome.load(self.paths)                                              # di nuovo valido

    def test_adjustable_list_matches_resolve(self):
        cfg, brain = both()
        paths = genome.adjustable(cfg, brain)
        self.assertEqual(len(paths), len(set(paths)))
        for p in paths:
            genome.resolve(cfg, brain, p)                                    # ogni percorso elencato si risolve
        joined = " ".join(paths)
        for word in ("contract", "routes", "tools", "role", "budget_", "auto_approve", "workspace", "guard", "autonomia"):
            self.assertNotIn(word, joined)


class TestCli(Sandbox):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["--root", str(self.root), *args])
        return code, out.getvalue()

    def set_port(self, port):
        cfg = json.loads(self.paths.config.read_text(encoding="utf-8"))
        cfg["port"] = port
        self.paths.config.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")

    def closed_port(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def test_verify_and_state(self):
        code, out = self.run_cli("verifica")
        self.assertEqual(code, 0)
        self.assertIn("genoma valido, impronta " + genome.fingerprint(CFG, BRAIN), out)
        code, out = self.run_cli("stato")
        self.assertEqual(code, 0)
        self.assertIn("registro vuoto", out)
        code, out = self.run_cli("parametri")
        self.assertEqual(code, 0)
        self.assertIn(f"config.max_auto_turns = {CFG['max_auto_turns']}", out)
        self.assertFalse(self.paths.store.exists())                          # leggere non scrive niente
        broken = copy.deepcopy(BRAIN)
        del area(broken, "Memoria")["contract"]
        self.paths.brain.write_text(json.dumps(broken), encoding="utf-8")
        code, out = self.run_cli("verifica")
        self.assertEqual(code, 1)
        self.assertIn("ERRORE: brain: contratti non validi: area Memoria: manca il contratto", out)
        self.assertIn("genoma NON valido", out)

    def test_dry_run_writes_nothing(self):
        before = self.files()
        code, out = self.run_cli("promuovi", "--prova", "--campagna", "p_ok", "config.max_auto_turns=8",
                                 f"brain.Esecuzione.agent.model={GLM}")
        self.assertEqual(code, 0)
        self.assertIn("prova riuscita, niente scritto", out)
        self.assertIn(f"config.max_auto_turns: {CFG['max_auto_turns']} -> 8", out)
        self.assertEqual(self.files(), before)
        self.assertFalse(self.paths.store.exists())
        for campaign, change, piece in [("p_ok", "config.auto_approve_commands=true", "non e' un parametro regolabile"),
                                        ("p_nulla", "config.max_auto_turns=8", "non c'e' un cambio da promuovere"),
                                        ("p_ok", f"brain.Esecutivo.agent.model={GLM}", "ha misurato solo l'area Esecuzione"),
                                        ("p_revisore", "brain.Cervelletto.agent.model=qwen3-coder:30b", "e' escluso dal Moderatore")]:
            with self.subTest(change):                                   # la prova rifiuta cio' che la promozione rifiuterebbe
                code, out = self.run_cli("promuovi", "--prova", "--campagna", campaign, change)
                self.assertEqual(code, 1)
                self.assertIn("RIFIUTATO:", out)
                self.assertIn(piece, out)
        self.assertEqual(self.files(), before)

    def test_refuses_to_write_while_the_server_is_running(self):
        before_brain = self.paths.brain.read_bytes()
        with socket.socket() as srv:
            srv.bind(("127.0.0.1", 0))
            srv.listen(8)
            self.set_port(srv.getsockname()[1])
            before = self.files()
            for args in (("promuovi", "--campagna", "p_ok", "config.max_auto_turns=8"), ("ripristina",)):
                code, out = self.run_cli(*args)
                self.assertEqual(code, 2)
                self.assertIn("il server dello swarm e' acceso", out)
            self.assertEqual(self.files(), before)
        self.assertEqual(self.paths.brain.read_bytes(), before_brain)

    def test_promote_then_restore_with_the_server_off(self):
        self.set_port(self.closed_port())
        code, out = self.run_cli("promuovi", "--campagna", "p_ok", "--motivo", "B meglio", "config.max_auto_turns=8")
        self.assertEqual(code, 0, out)
        self.assertIn("promosso: v2", out)
        self.assertEqual(json.loads(self.paths.config.read_text(encoding="utf-8"))["max_auto_turns"], 8)
        code, out = self.run_cli("stato")
        self.assertIn("in registro: la stessa", out)
        self.assertIn("campagna p_ok", out)
        code, out = self.run_cli("promuovi", "--campagna", "p_nulla", "config.max_auto_turns=9")
        self.assertEqual(code, 1)
        self.assertIn("RIFIUTATO: campagna 'p_nulla'", out)
        code, out = self.run_cli("ripristina")
        self.assertEqual(code, 0, out)
        self.assertIn("ripristinato: v3", out)
        self.assertEqual(json.loads(self.paths.config.read_text(encoding="utf-8"))["max_auto_turns"], CFG["max_auto_turns"])
        self.assertEqual(self.paths.brain.read_bytes(), BRAIN_TEXT.encode("utf-8"))


# ------------------------------------------------------------------------------------ il server vero
class TestServer(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.ws = self.base / "workspace"
        (self.ws / "demo").mkdir(parents=True)
        (self.base / "sessions").mkdir()
        self.mem = self.base / "memory"
        self.cfg_path = self.base / "config.json"
        self.brain_path = self.base / "brain.json"
        self.brain_path.write_bytes(BRAIN_TEXT.encode("utf-8"))
        self.patches = [mock.patch.object(server, n, v) for n, v in (
            ("SESS_DIR", self.base / "sessions"), ("SNAP_DIR", self.base / "snapshots"),
            ("PROJECTS_PATH", self.mem / "progetti.jsonl"), ("MEMORY_PATH", self.mem / "episodes.jsonl"),
            ("STATE_PATH", self.mem / "stato.json"), ("PROPOSALS_PATH", self.mem / "proposte.json"),
            ("PLANS_DIR", self.base / "piani"), ("STAGES_PATH", self.mem / "tappe.json"),
            ("INTER_PATH", self.mem / "intermediario.json"), ("REPORT_DIR", self.base / "report"),
            ("CFG_PATH", self.cfg_path), ("BRAIN_PATH", self.brain_path), ("load_cfg", self.load_cfg))]
        for p in self.patches:
            p.start()
        self.made = []
        self.sent = []

    def load_cfg(self):
        cfg = json.loads(json.dumps(CFG))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)],
                   auto_approve_commands=False)
        return cfg

    def swarm(self):
        s = server.Swarm()
        self.made.append(s)

        async def broadcast(msg):
            self.sent.append(msg)
        s.broadcast = broadcast
        return s

    async def asyncTearDown(self):
        for s in self.made:
            s.shutting_down = True
            await s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def reg(self):
        return genome.Registry(self.mem / "genoma")

    def genome_events(self, s):
        return [e for e in eventlog.load(s.events.path) if e["ev"] == "genome"]

    def notes(self, s):
        return " | ".join(e.get("text", "") for e in s.transcript if e.get("kind") == "system")

    async def test_start_registers_the_genome_next_to_the_state(self):
        self.assertEqual(server.genome_store(), self.mem / "genoma")         # non quello vero
        s = self.swarm()
        fp = genome.fingerprint(server.public_cfg(s.cfg), BRAIN)
        self.assertEqual((s.genome_rec["n"], s.genome_rec["impronta"], s.genome_rec["origine"]), (1, fp, "avvio"))
        self.assertIsNone(s.genome_error)
        self.assertEqual([e["impronta"] for e in self.reg().entries()], [fp])
        ev = self.genome_events(s)
        self.assertEqual([(e["valido"], e["n"], e["impronta"], e["nuova"]) for e in ev], [(True, 1, fp, True)])
        s2 = self.swarm()                                                    # riavvio con gli stessi file: stessa voce
        self.assertEqual((s2.genome_rec["n"], len(self.reg().entries())), (1, 1))
        last = self.genome_events(s2)[-1]
        self.assertEqual((last["n"], last["nuova"]), (1, False))

    async def test_start_is_refused_with_an_invalid_genome(self):
        broken = copy.deepcopy(BRAIN)
        del area(broken, "Esecuzione")["contract"]
        self.brain_path.write_text(json.dumps(broken), encoding="utf-8")
        with self.assertRaises(genome.GenomeError) as cm:
            server.Swarm()
        self.assertIn("genoma non valido, il server non parte", str(cm.exception))
        self.assertIn("area Esecuzione: manca il contratto", str(cm.exception))
        self.assertFalse((self.mem / "genoma").exists())
        self.brain_path.write_text("{non e' json", encoding="utf-8")
        with self.assertRaises(genome.GenomeError):
            server.Swarm()

    async def test_start_is_refused_with_an_invalid_config(self):
        real = self.load_cfg

        def bad():
            return dict(real(), max_auto_turns=0, max_auto_turn=6)
        with mock.patch.object(server, "load_cfg", bad), self.assertRaises(genome.GenomeError) as cm:
            server.Swarm()
        self.assertIn("config.max_auto_turns: serve un intero tra 1 e 60", str(cm.exception))
        self.assertIn("config.max_auto_turn: chiave sconosciuta", str(cm.exception))

    async def test_new_session_keeps_the_running_brain_if_the_file_became_invalid(self):
        s = self.swarm()
        broken = copy.deepcopy(BRAIN)
        area(broken, "Esecutivo")["contract"]["operazioni"] = ["write_file"]
        self.brain_path.write_text(json.dumps(broken), encoding="utf-8")
        before = s.brain.cfg
        s._new_brain()
        self.assertIs(s.brain.cfg, before)                                   # resta il cervello di prima
        self.assertIn("gli strumenti dell'agente Architetto", s.genome_error)
        self.assertEqual(s.brain.agent_for(s.brain.areas["Esecutivo"])["tools"], ["list_dir", "read_file", "search_files"])
        self.assertEqual([e["valido"] for e in self.genome_events(s)], [True, False])    # avvio, poi il rifiuto
        self.assertEqual(len(self.reg().entries()), 1)
        self.brain_path.write_bytes(BRAIN_TEXT.encode("utf-8"))              # file sistemato: alla sessione dopo torna valido
        s._new_brain()
        self.assertIsNone(s.genome_error)
        self.assertEqual([e["valido"] for e in self.genome_events(s)], [True, False, True])

    async def test_valid_settings_are_saved_and_registered_as_a_moderator_change(self):
        s = self.swarm()
        ok = await s.update_settings({"max_auto_turns": 7, "agents": [{"name": "Coder", "temperature": 0.4}]})
        self.assertTrue(ok)
        saved = json.loads(self.cfg_path.read_text(encoding="utf-8"))
        self.assertEqual((saved["max_auto_turns"], s.cfg["max_auto_turns"]), (7, 7))
        self.assertEqual(next(a for a in saved["agents"] if a["name"] == "Coder")["temperature"], 0.4)
        last = self.reg().last()
        self.assertEqual((last["n"], last["origine"], last["motivo"], last["campagna"]), (2, "moderatore", "Impostazioni", None))
        self.assertEqual({c["parametro"] for c in last["cambi"]}, {"config.max_auto_turns", "config.agents[Coder].temperature"})
        self.assertEqual(s.genome_rec["n"], 2)
        msg = next(m for m in reversed(self.sent) if m.get("type") == "config")
        self.assertEqual((msg["genome"]["n"], msg["genome"]["impronta"]), (2, last["impronta"]))
        self.assertIn("Impostazioni salvate.", self.notes(s))

    async def test_a_security_setting_is_saved_without_a_new_genome_version(self):
        s = self.swarm()
        self.assertTrue(await s.update_settings({"read_roots": [str(self.ws), str(self.base)], "command_timeout_s": 120}))
        self.assertEqual(json.loads(self.cfg_path.read_text(encoding="utf-8"))["read_roots"], [str(self.ws), str(self.base)])
        self.assertEqual((len(self.reg().entries()), s.genome_rec["n"]), (1, 1))

    async def test_invalid_settings_are_refused_and_nothing_changes(self):
        s = self.swarm()
        before = json.loads(json.dumps(server.public_cfg(s.cfg)))
        for new, piece in [({"max_auto_turns": 0}, "config.max_auto_turns: serve un intero tra 1 e 60"),
                           ({"max_tool_steps": None}, "config.max_tool_steps: serve un intero"),
                           ({"command_timeout_s": "presto"}, "config.command_timeout_s: serve un numero"),
                           ({"first_speaker": "Poeta"}, "config.first_speaker: 'Poeta' non e' un profilo"),
                           ({"engine": "turbo"}, "config.engine: serve uno tra"),
                           ({"read_roots": "C:\\"}, "config.read_roots: serve un elenco"),
                           ({"agents": [{"name": "Coder", "num_ctx": 0}]}, "config.agents[Coder].num_ctx: serve un intero"),
                           ({"agents": [{"name": "Architetto", "temperature": 9}]}, "config.agents[Architetto].temperature"),
                           ({"max_auto_turns": 8, "agents": [{"name": "Coder", "model": ""}]}, "config.agents[Coder].model")]:
            with self.subTest(piece):
                self.sent.clear()
                self.assertFalse(await s.update_settings(new))
                self.assertEqual(server.public_cfg(s.cfg), before)           # nemmeno la parte valida della richiesta
                self.assertFalse(self.cfg_path.exists())
                self.assertIn("Impostazioni NON salvate: ", self.notes(s))
                self.assertIn(piece, self.notes(s))
                self.assertEqual([m["type"] for m in self.sent if m.get("type") == "config"], ["config"])   # il modulo torna ai valori veri
        self.assertEqual(len(self.reg().entries()), 1)
        refused = [e for e in self.genome_events(s) if e.get("respinta")]
        self.assertEqual(len(refused), 9)
        self.assertTrue(all(e["valido"] is False for e in refused))


if __name__ == "__main__":
    unittest.main()

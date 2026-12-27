"""FA-01 (modalita' persistente) e FA-02 (figura proattiva in sola proposta).

Nessun modello e nessuna rete: le chiamate a Ollama sono sostituite. Stato, proposte, sessioni ed esiti vanno in una
cartella temporanea, cosi' i test non toccano memory/ e sessions/ veri.
Uso: .venv\\Scripts\\python.exe -m unittest tests.test_fa -v
"""
import asyncio
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import brainview, persist, proactive, projects  # noqa: E402
from core.brain import ConfigError, check_config, load_config  # noqa: E402
import custode  # noqa: E402
import server  # noqa: E402

CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
BRAIN = load_config(ROOT / "swarm" / "brain.json", CFG["agents"])
FREE = {"ram_free_gb": 24.0, "vram_used_gb": 1.0, "gpu_util": 3, "cpu_pct": 8}


# ------------------------------------------------------------------ FA-01: stato e PC libero
class TestStato(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory" / "stato.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_trip(self):
        st = persist.StateStore(self.path)
        self.assertEqual(st.load()["queue"], [])
        self.assertIsNone(st.load()["autonomia"])                 # mai deciso: vale il default della configurazione
        self.assertTrue(st.save(["b", "c"], "a", "session_20260101_000000.json", True))
        got = persist.StateStore(self.path).load()
        self.assertEqual((got["queue"], got["running"], got["session"], got["autonomia"]),
                         (["b", "c"], "a", "session_20260101_000000.json", True))
        self.assertFalse(self.path.with_name("stato.json.tmp").exists())

    def test_broken_file_is_set_aside(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text('{"queue": ["a", ', encoding="utf-8")   # scrittura interrotta
        self.assertEqual(persist.StateStore(self.path).load(), dict(persist.EMPTY, queue=[]))
        self.assertTrue(self.path.with_name("stato.rotto.json").exists())
        self.path.write_text('{"queue": "a", "running": 3}', encoding="utf-8")
        self.assertEqual(persist.StateStore(self.path).load()["queue"], [])

    def test_recover_puts_the_interrupted_project_first(self):
        r = persist.recover({"queue": ["b", "sparito", "a", "c"], "running": "a"}, lambda n: n != "sparito")
        self.assertEqual(r, {"queue": ["a", "b", "c"], "interrupted": "a", "dropped": ["sparito"]})
        r = persist.recover({"queue": ["b"], "running": "sparito"}, lambda n: n != "sparito")
        self.assertEqual((r["queue"], r["interrupted"]), (["b"], None))
        self.assertEqual(persist.recover({"queue": [], "running": None}, lambda n: True)["queue"], [])

    def test_settings_defaults_and_limits(self):
        s = persist.settings({})
        self.assertFalse(s["attiva"])                              # spenta finche' il Moderatore non la accende
        self.assertEqual((s["campioni"], s["inattivita_min_s"]), (3, 180))
        s = persist.settings({"autonomia": {"attiva": True, "campioni": 0, "ram_libera_min_gb": 0.5,
                                            "gpu_uso_max_pct": "tanto", "cpu_uso_max_pct": 70, "controllo_s": True}})
        self.assertTrue(s["attiva"])
        self.assertEqual((s["campioni"], s["ram_libera_min_gb"], s["gpu_uso_max_pct"], s["cpu_uso_max_pct"],
                          s["controllo_s"]), (3, 6.0, 20, 70, 30))  # fuori limite o di tipo sbagliato = default


class TestPcLibero(unittest.TestCase):
    S = persist.settings({})

    def test_free(self):
        self.assertEqual(persist.pc_free(FREE, self.S, 600, False), (True, ""))

    def test_each_threshold_blocks(self):
        cases = [(dict(FREE), 20, "stai usando il PC"),
                 (dict(FREE, ram_free_gb=18.0), 600, "RAM libera"),         # 18 - 14 del modello < 6
                 (dict(FREE, vram_used_gb=6.5), 600, "VRAM"),
                 (dict(FREE, gpu_util=85), 600, "GPU in uso"),
                 (dict(FREE, cpu_pct=92), 600, "CPU in uso")]
        for stats, idle, word in cases:
            ok, why = persist.pc_free(stats, self.S, idle, False)
            self.assertFalse(ok, word)
            self.assertIn(word, why)

    def test_own_model_already_loaded(self):
        # con il modello dello swarm gia' in memoria la VRAM occupata e' sua e la RAM non scende ancora
        stats = dict(FREE, ram_free_gb=8.0, vram_used_gb=11.0)
        self.assertFalse(persist.pc_free(stats, self.S, 600, False)[0])
        self.assertTrue(persist.pc_free(stats, self.S, 600, True)[0])
        self.assertFalse(persist.pc_free(dict(stats, ram_free_gb=4.0), self.S, 600, True)[0])

    def test_missing_data_does_not_block(self):
        self.assertTrue(persist.pc_free({"ram_free_gb": 24.0, "cpu_pct": 5}, self.S, None, False)[0])   # senza GPU NVIDIA
        s = dict(self.S, inattivita_min_s=0)
        self.assertTrue(persist.pc_free(FREE, s, 1, False)[0])    # 0 = controllo dell'inattivita' disattivato

    def test_idle_gate_needs_consecutive_passes(self):
        g = persist.IdleGate(3)
        self.assertEqual([g.feed(x) for x in (True, True, False, True, True, True)],
                         [False, False, False, False, False, True])

    def test_user_idle_is_a_number_or_none(self):
        v = persist.user_idle_s()
        self.assertTrue(v is None or v >= 0)


class TestCustode(unittest.TestCase):
    def test_custode_unico(self):
        """Un secondo custode, lanciato mentre il primo riavvia il server, deve trovare la guardia occupata."""
        primo = custode.solo_io(39111)
        self.assertIsNotNone(primo)
        try:
            self.assertIsNone(custode.solo_io(39111))
        finally:
            primo.close()
        dopo = custode.solo_io(39111)
        self.assertIsNotNone(dopo)
        dopo.close()

    def test_backoff(self):
        self.assertEqual([custode.backoff_s(n) for n in (1, 2, 3, 4, 5, 9)], [3, 6, 12, 24, 30, 30])

    def test_too_many_crashes_in_the_window(self):
        crashes = [0.0, 100.0, 200.0, 300.0]
        self.assertFalse(custode.too_many(crashes, 300.0))
        crashes.append(400.0)
        self.assertTrue(custode.too_many(crashes, 400.0))
        old = [0.0, 10.0, 20.0, 30.0, 700.0]                      # le prime quattro sono fuori dai 10 minuti
        self.assertFalse(custode.too_many(old, 700.0))
        self.assertEqual(old, [700.0])


# ------------------------------------------------------------------ FA-02: fatti, proposte, registro
def events():
    ev = [{"ev": "turn", "agent": "Esecuzione/sviluppo/Coder", "seconds": 60, "tokens": 900},
          {"ev": "turn", "agent": "Cervelletto/verifica/Revisore", "seconds": 30, "tokens": 200},
          {"ev": "model", "before": "a", "after": "b"}, {"ev": "model", "before": "b", "after": "a"},
          {"ev": "gate", "ok": True, "projects": ["saldo"], "runs": [{"failed": 0, "errors": 0}], "missing": [], "shrunk": []},
          {"ev": "gate", "ok": False, "projects": ["conv_temp"], "runs": [{"failed": 0, "errors": 0, "passed": 6}],
           "missing": [], "shrunk": [], "refused": False},
          {"ev": "note", "text": "fine compito", "esito": "limite turni"},
          {"ev": "note", "text": "fine compito", "esito": "result da Esecutivo"},
          {"ev": "selection", "agent": "Coder", "stop": "ripete lo stesso messaggio"},
          {"ev": "amigdala", "command": "python csv_stat.py dati.csv", "rule": "ALLOW", "llm": "BLOCK", "final": "BLOCK"},
          {"ev": "amigdala", "command": "python -m unittest", "rule": "ALLOW", "llm": "ALLOW", "final": "ALLOW"},
          {"ev": "energia", "net_j": 4000.0}, {"ev": "energia", "net_j": 6000.0},
          {"ev": "cpm", "agree": False}, {"ev": "cpm", "agree": True},
          {"ev": "turn_demand", "label": "ESECUZIONE", "D": 6.4, "n": 5}]
    return ev


OUTCOMES = {"saldo": {"esito": "result da Esecutivo", "verified": True, "turni": 3, "secondi": 140, "ts": 30},
            "romani": {"esito": "limite turni", "verified": None, "turni": 6, "secondi": 702, "ts": 20},
            "conv_temp": {"esito": "signal da Selezione", "verified": False, "turni": 5, "secondi": 343, "ts": 10}}
EPISODES = [{"date": "2026-12-20 11:45", "task": "Progetto «saldo» nella cartella condivisa. Consegna...",
             "outcome": "result da Esecutivo", "seconds": 135, "files": ["saldo/saldo.py"]}]
BRIEF = ("Scrivi nella cartella il modulo orbite.py con la funzione periodo(a_km, mu) che restituisce il periodo "
         "orbitale in secondi con la terza legge di Keplero, e test_orbite.py con unittest: i test devono passare.")


def good(tipo="progetto", **kw):
    base = {"tipo": tipo, "titolo": "Calcolo del periodo orbitale", "fonti": ["P:saldo"],
            "motivo": "I compiti numerici con test dati sono stati chiusi tutti: si puo' salire di difficolta'."}
    if tipo == "progetto":
        base.update(cartella="orbite", consegna=BRIEF)
    else:
        base.update(titolo="Dire agli agenti quale file ha test non raccolti",
                    modifica="Nel messaggio del controllo dei test aggiungere il nome del file con funzioni test_ non raccolte.",
                    misura="Su un lotto di dieci progetti contare i respingimenti ripetuti per lo stesso motivo.")
    base.update(kw)
    return base


class TestFatti(unittest.TestCase):
    def test_event_facts_are_counts(self):
        text = "\n".join(proactive.event_facts(events()))
        for piece in ("Coder 1 (media 60 s)", "Revisore 1", "Scambi di modello: 2 in 2 turni", "1 superati, 1 respinti",
                      "respinti: conv_temp", "tutti i test eseguiti passavano", "limite turni 1",
                      "Selezione ha fermato 1 volte: ripete lo stesso messaggio", "la regola dava ALLOW e il parere del modello BLOCK",
                      "python csv_stat.py dati.csv", "media 5.0 kJ su 2 compiti", "1 pareri diversi dalla scelta reale su 2",
                      "ESECUZIONE: 6.4"):
            self.assertIn(piece, text)
        self.assertEqual(proactive.event_facts([]), [])
        self.assertEqual(proactive.event_facts([{"ev": "turn"}, {"nonsense": 1}])[0][:6], "Turni:")   # campi mancanti: nessun errore

    def test_digest_gives_every_fact_an_id(self):
        old = [{"id": "p001", "tipo": "swarm", "titolo": "Alzare il limite di turni", "stato": "rifiutata",
                "nota": "prima misuriamo"}]
        text, src = proactive.digest(OUTCOMES, EPISODES, events(), old, ["saldo", "romani"], 7000)
        self.assertEqual(set(src) & {"P:saldo", "P:romani", "P:conv_temp", "C:1", "R:p001", "E:1"},
                         {"P:saldo", "P:romani", "P:conv_temp", "C:1", "R:p001", "E:1"})
        for sid, line in src.items():
            self.assertIn(f"[{sid}] {line}", text)                 # cio' che e' citabile e' nel testo, parola per parola
        self.assertIn("test NON superati", src["P:conv_temp"])
        self.assertIn("chiuso senza verdetto dei test", src["P:romani"])
        self.assertIn("progetto saldo", src["C:1"])
        self.assertNotIn("Consegna...", src["C:1"])                # la consegna intera non entra nel riassunto
        self.assertIn("rifiutata", src["R:p001"])
        self.assertIn("prima misuriamo", src["R:p001"])
        self.assertIn("non riproporli): romani, saldo", text)

    def test_a_fact_cut_from_the_text_cannot_be_cited(self):
        many = {f"p{i:02d}": dict(OUTCOMES["saldo"], ts=i) for i in range(14)}
        text, src = proactive.digest(many, [], [], [], [], 1000)
        cited = [k for k in src if k.startswith("P:")]
        self.assertLess(len(cited), 14)
        self.assertGreater(len(cited), 0)
        for k in cited:
            self.assertIn(f"[{k}]", text)
        self.assertEqual(text.count("[P:"), len(cited))

    def test_recent_events_reads_the_last_files(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(3):
                p = Path(d) / f"events_2026010{i}_000000.jsonl"
                p.write_text(json.dumps({"ev": "turn", "n": i}) + "\nriga rovinata\n", encoding="utf-8")
                import os
                os.utime(p, (1000 + i, 1000 + i))
            got = proactive.recent_events(Path(d), 2)
            self.assertEqual([e["n"] for e in got], [1, 2])


class TestRisposta(unittest.TestCase):
    def test_parse_tolerates_wrappers(self):
        one = {"tipo": "swarm", "titolo": "x"}
        for text in (json.dumps({"proposte": [one]}), "```json\n" + json.dumps({"proposte": [one]}) + "\n```",
                     "Ecco le proposte:\n" + json.dumps({"proposte": [one]}) + "\nFine.", json.dumps([one]),
                     json.dumps(one), json.dumps({"proposals": [one]})):
            self.assertEqual(proactive.parse(text), [one], text[:30])
        for text in ("", "non lo so", "{rotto", json.dumps({"proposte": "nessuna"}), json.dumps({"proposte": [1, "a"]}), None):
            self.assertEqual(proactive.parse(text), [])

    def test_validate_keeps_only_grounded_proposals(self):
        src = {"P:saldo": "progetto saldo: ok", "E:1": "Turni: ...", "R:p001": "proposta rifiutata"}
        old = [{"id": "p001", "tipo": "swarm", "titolo": "Alzare il limite di turni dei compiti", "stato": "rifiutata"},
               {"id": "p002", "tipo": "progetto", "titolo": "Frazioni", "cartella": "frazioni", "stato": "nuova"}]
        items = [good(), good("swarm", fonti=["[e:1]", "E:99"]),
                 good(titolo="Senza fonte vera", cartella="altro", fonti=["P:inventato"]),
                 good(titolo="Senza fonti proprio", cartella="altro2", fonti=[]),
                 good(tipo="ricerca"),
                 good("swarm", titolo="Alzare il limite di turni dei compiti."),        # gia' rifiutata
                 good(titolo="Calcolo del periodo orbitale!", cartella="orbite2"),      # doppione nel ciclo
                 good(titolo="Statistiche su file di testo", cartella="saldo"),         # cartella esistente
                 good(titolo="Operazioni con le frazioni", cartella="frazioni"),        # gia' proposta
                 good(titolo="Consegna troppo corta", cartella="corta", consegna="Fai qualcosa."),
                 good("swarm", titolo="Modifica senza misura", misura=""),
                 good(titolo="Nome di cartella da ricavare", cartella="Nome Non Valido!!"),
                 {"titolo": "manca tutto"}, good(titolo="corto")]
        ok, bad = proactive.validate(items, src, old, ["saldo"], limit=6)
        self.assertEqual([p["titolo"] for p in ok], ["Calcolo del periodo orbitale",
                                                    "Dire agli agenti quale file ha test non raccolti",
                                                    "Nome di cartella da ricavare"])
        self.assertEqual(ok[1]["fonti"], ["E:1"])                   # fonte normalizzata; quella inesistente e' tolta
        self.assertEqual(ok[2]["cartella"], "nome_non_valido")
        self.assertEqual(set(ok[0]), {"tipo", "titolo", "motivo", "fonti", "cartella", "consegna"})
        self.assertEqual(set(ok[1]), {"tipo", "titolo", "motivo", "fonti", "modifica", "misura"})
        why = {b["titolo"]: b["perche"] for b in bad}
        self.assertEqual(len(bad), len(items) - 3)
        self.assertIn("nessuna fonte", why["Senza fonte vera"])
        self.assertIn("nessuna fonte", why["Senza fonti proprio"])
        self.assertIn("gia' proposta", why["Alzare il limite di turni dei compiti."])
        self.assertIn("gia' proposta", why["Calcolo del periodo orbitale!"])
        self.assertIn("esiste gia'", why["Statistiche su file di testo"])
        self.assertIn("esiste gia'", why["Operazioni con le frazioni"])
        self.assertIn("consegna", why["Consegna troppo corta"])
        self.assertIn("misurare", why["Modifica senza misura"])

    def test_validate_limit_per_cycle(self):
        src = {"P:saldo": "x"}
        items = [good(titolo=f"Progetto numero {w} di prova", cartella=f"prova_{w}") for w in ("uno", "due", "tre")]
        ok, bad = proactive.validate(items, src, [], [], limit=2)
        self.assertEqual(len(ok), 2)
        self.assertIn("massimo", bad[0]["perche"])

    def test_same_title_is_about_words_not_letters(self):
        n = proactive._norm
        self.assertTrue(proactive._same(n("Alzare il limite di turni dei compiti"), n("Alzare il limite dei turni per i compiti!")))
        self.assertFalse(proactive._same(n("Calcolo dell'area del cerchio"), n("Calcolo dell'area del triangolo")))
        self.assertFalse(proactive._same(n("Orbite"), n("Orbite ellittiche")))
        self.assertFalse(proactive._same("", ""))

    def test_prompt_asks_for_sources_and_gives_no_tools(self):
        msgs = proactive.build_messages("FATTI", 3)
        self.assertEqual([m["role"] for m in msgs], ["system", "user"])
        self.assertIn("fonti", msgs[0]["content"])
        self.assertIn("Non esegui nulla", msgs[0]["content"])
        self.assertIn("FATTI", msgs[1]["content"])
        self.assertIn("Scrivi 3 proposte", msgs[1]["content"])


class TestRegistroProposte(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory" / "proposte.json"
        self.st = proactive.ProposalStore(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_decide_and_reload(self):
        cid = self.st.add_cycle({"ts": 100.0, "esito": "ok"})
        a, b, c = self.st.add([good(), good("swarm"), good(titolo="Terza proposta di prova", cartella="terza")], cid,
                              {"P:saldo": "progetto saldo: ok"})
        self.assertEqual((a["id"], b["id"], c["id"], a["stato"], a["ciclo"]), ("p001", "p002", "p003", "nuova", "c001"))
        self.assertEqual(a["fonti_testo"], {"P:saldo": "progetto saldo: ok"})
        self.st.decide("p001", "approvata", "  bene   cosi' ")
        self.st.decide("p002", "rifiutata", edit={"misura": "Contare i respingimenti su venti progetti."})
        again = proactive.ProposalStore(self.path)
        self.assertEqual([p["stato"] for p in again.items()], ["approvata", "rifiutata", "nuova"])
        self.assertEqual(again.get("p001")["nota"], "bene cosi'")
        self.assertTrue(again.get("p002")["modificata"])
        self.assertEqual(again.stats(), {"nuove": 1, "approvate": 1, "rifiutate": 1, "utili_pct": 50, "cicli": 1})
        self.assertEqual([p["id"] for p in again.pending()], ["p003"])
        self.assertEqual(again.add([good(titolo="Quarta proposta di prova", cartella="quarta")], None)[0]["id"], "p004")

    def test_decide_errors(self):
        self.st.add([good()], None)
        with self.assertRaises(proactive.ProposalError):
            self.st.decide("p999", "approvata")
        with self.assertRaises(proactive.ProposalError):
            self.st.decide("p001", "forse")
        with self.assertRaises(proactive.ProposalError):
            self.st.decide("p001", "approvata", edit={"cartella": "../fuori"})
        self.assertEqual(self.st.get("p001")["stato"], "nuova")
        self.st.decide("p001", "approvata", edit={"cartella": "orbite_due", "tipo": "swarm", "stato": "x"})
        self.assertEqual((self.st.get("p001")["cartella"], self.st.get("p001")["tipo"]), ("orbite_due", "progetto"))
        with self.assertRaises(proactive.ProposalError):
            self.st.decide("p001", "rifiutata")                    # una decisione non si ripete

    def test_broken_file_starts_empty(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{", encoding="utf-8")
        self.assertEqual(proactive.ProposalStore(self.path).items(), [])

    def test_due(self):
        s = proactive.settings({"intervallo_h": 6, "max_in_attesa": 2})
        self.assertEqual(proactive.due(self.st, s, 1000.0), (True, ""))        # mai fatto un ciclo
        self.st.add_cycle({"ts": 1000.0, "esito": "ok"})
        ok, why = proactive.due(self.st, s, 1000.0 + 3600)
        self.assertFalse(ok)
        self.assertIn("5 h 0 min", why)
        self.assertTrue(proactive.due(self.st, s, 1000.0 + 6 * 3600 + 1)[0])
        self.st.add_cycle({"ts": 50000.0, "esito": "interrotto"})               # uno interrotto non conta
        self.assertTrue(proactive.due(self.st, s, 1000.0 + 6 * 3600 + 1)[0])
        self.st.add([good(), good("swarm")], None)
        ok, why = proactive.due(self.st, s, 9e9)
        self.assertFalse(ok)
        self.assertIn("2 proposte aspettano", why)

    def test_settings_limits(self):
        s = proactive.settings({"profile": "Architetto", "budget_s": 5, "max_proposte": 99, "temperature": 0.2})
        self.assertEqual((s["profile"], s["budget_s"], s["max_proposte"], s["temperature"]), ("Architetto", 240, 3, 0.2))
        self.assertEqual(proactive.settings(None)["profile"], "Coder")


# ------------------------------------------------------------------ cervello: area fuori dal bus
class TestAreaRiposo(unittest.TestCase):
    def test_brain_json_declares_the_area(self):
        area = next(a for a in BRAIN["areas"] if a["name"] == proactive.AREA)
        self.assertEqual(area["kind"], "background")
        from core.brain import Brain
        from core.events import EventLog

        async def nobody(agent, env):
            return ""
        brain = Brain(BRAIN, CFG["agents"], EventLog(None), nobody)
        self.assertNotIn(proactive.AREA, [a["area"] for a in brain.agents()])   # nessun agente del bus, nessuna chat diretta
        s = brainview.structure(brain.cfg, brain.agents(), brain.profiles)
        node = next(n for n in s["nodes"] if n["name"] == proactive.AREA)
        self.assertEqual((node["kind"], node["model"]), ("background", brain.profiles["Coder"]["model"]))
        self.assertEqual(node["params"]["max_proposte"], 3)
        self.assertNotIn("profile", node["params"])
        edges = {(e["from"], e["to"]): e for e in s["edges"]}
        self.assertEqual(edges[("Memoria", proactive.AREA)]["kinds"], ["eccitatoria"])
        self.assertIn("interfaccia", edges[(proactive.AREA, "Moderatore")]["kinds"])
        # nessuna area che lavora sui compiti puo' scrivere alla Rete di default
        for src in ("Talamo", "Esecutivo", "Esecuzione", "Cervelletto"):
            self.assertNotIn((src, proactive.AREA), edges)

    def test_config_checks(self):
        cfg = json.loads(json.dumps(BRAIN))
        area = next(a for a in cfg["areas"] if a["name"] == proactive.AREA)
        area["params"]["profile"] = "Nessuno"
        with self.assertRaises(ConfigError):
            check_config(cfg, CFG["agents"])
        area["params"]["profile"] = "Coder"
        cfg["entry"] = proactive.AREA
        with self.assertRaises(ConfigError):
            check_config(cfg, CFG["agents"])

    def test_view_counts_a_cycle(self):
        v = brainview.BrainView([a["name"] for a in BRAIN["areas"]])
        a = v.apply({"ev": "proactive", "ts": 1.0, "phase": "inizio", "area": proactive.AREA, "sources": 12})
        self.assertEqual((a["k"], a["from"], a["to"]), ("msg", "Memoria", proactive.AREA))
        self.assertIn("12 fatti", a["text"])
        b = v.apply({"ev": "proactive", "ts": 2.0, "phase": "fine", "area": proactive.AREA, "esito": "ok",
                     "proposte": 2, "seconds": 61.4, "tokens": 800})
        self.assertEqual((b["from"], b["to"], b["edge"]), (proactive.AREA, "Moderatore", "interfaccia"))
        c = v.counters()
        self.assertEqual(c["edges"][f"Memoria>{proactive.AREA}"], 1)
        self.assertEqual(c["edges"][f"{proactive.AREA}>Moderatore"], 1)
        area = c["areas"][proactive.AREA]
        self.assertEqual((area["turns"], area["tokens"], area["seconds"]), (1, 800, 61.4))
        d = v.apply({"ev": "proactive", "ts": 3.0, "phase": "fine", "area": proactive.AREA, "esito": "budget di tempo superato (240 s)"})
        self.assertEqual(d["k"], "nota")
        self.assertIn("senza proposte", d["text"])
        self.assertEqual(v.counters()["edges"][f"{proactive.AREA}>Moderatore"], 1)
        for rec in ({"ev": "resume", "queue": ["a", "b"]}, {"ev": "autonomy", "on": True, "why": "Moderatore"},
                    {"ev": "proposal_decision", "id": "p001", "stato": "approvata", "project": "orbite"}):
            self.assertEqual(v.apply(dict(rec, ts=4.0))["k"], "nota")


# ------------------------------------------------------------------ server
class FakeWS:
    def __init__(self):
        self.sent = []

    async def send_text(self, data):
        self.sent.append(json.loads(data))


class ServerCase(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.ws = self.base / "workspace"
        self.ws.mkdir()
        (self.base / "sessions").mkdir()
        self.patches = [mock.patch.object(server, "SESS_DIR", self.base / "sessions"),
                        mock.patch.object(server, "PROJECTS_PATH", self.base / "memory" / "progetti.jsonl"),
                        mock.patch.object(server, "MEMORY_PATH", self.base / "memory" / "episodes.jsonl"),
                        mock.patch.object(server, "STATE_PATH", self.base / "memory" / "stato.json"),
                        mock.patch.object(server, "PROPOSALS_PATH", self.base / "memory" / "proposte.json"),
                        mock.patch.object(server, "load_cfg", self.load_cfg)]
        for p in self.patches:
            p.start()
        self.swarms = []
        self.s = self.new_swarm()

    def load_cfg(self):
        cfg = json.loads(json.dumps(CFG))
        cfg.update(workspace=str(self.ws), write_roots=[str(self.ws)], read_roots=[str(self.ws)])
        return cfg

    def new_swarm(self):
        s = server.Swarm()
        s.cycle_poll_s = 0.01
        s.idle_fn = lambda: 9999.0

        async def no_model(model):
            s.loaded_model = model

        async def nothing_loaded():
            return []
        s.ensure_model = no_model
        s.ollama_ps = nothing_loaded
        self.swarms.append(s)
        return s

    async def asyncTearDown(self):
        for s in self.swarms:
            s.shutting_down = True
            for t in (s.run_task, s.queue_task):
                if t:
                    t.cancel()
            await asyncio.sleep(0)
            await s.http.aclose()
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def project(self, name, brief_text="Consegna di prova"):
        (self.ws / name).mkdir()
        (self.ws / name / "COMPITO.md").write_text(brief_text, encoding="utf-8")

    def state(self):
        return json.loads((self.base / "memory" / "stato.json").read_text(encoding="utf-8"))

    async def wait(self, cond, what="condizione"):
        for _ in range(500):
            if cond():
                return
            await asyncio.sleep(0.01)
        self.fail(f"attesa scaduta: {what}")

    def fake_runs(self, s, gate=True, hold=None):
        """Sostituisce il compito sul bus: registra il progetto e aspetta `hold` (se dato) prima di chiudere.
        Ogni hold.set() lascia chiudere un solo progetto: il successivo resta in attesa."""
        seen = []

        async def fake_bus():
            seen.append(s.run_project)
            try:
                if hold is not None:
                    await hold.wait()
                    hold.clear()
                s.task_gate = gate
                s.project_done("tr-" + s.run_project, "result da Esecutivo", 1.0)
            finally:
                s.run_task = None

        async def fake_message(text, target="auto", channel=None, project=None, ws=None):
            s.run_task = asyncio.create_task(fake_bus())
        s.user_message = fake_message
        return seen


class TestRiavvio(ServerCase):
    async def test_forced_stop_mid_queue_then_restart(self):
        for n in ("alfa", "beta", "gamma"):
            self.project(n)
        hold = asyncio.Event()
        seen = self.fake_runs(self.s, hold=hold)
        await self.s.notice("prima del riavvio")
        await self.s.queue_add(["alfa", "beta", "gamma"])
        await self.wait(lambda: self.s.run_project == "alfa" and self.state()["running"] == "alfa", "alfa in corso")
        hold.set()
        await self.wait(lambda: self.s.run_project == "beta", "beta in corso")
        st = self.state()
        self.assertEqual((st["running"], st["queue"]), ("beta", ["gamma"]))
        session = self.s.session_file.name
        self.assertEqual(st["session"], session)
        # arresto forzato: il processo sparisce, niente viene chiuso con ordine. Resta solo cio' che e' su disco
        s2 = self.new_swarm()
        self.assertEqual(s2.queue, ["beta", "gamma"])               # il progetto interrotto torna in testa
        self.assertTrue(s2.queue_hold)
        self.assertIsNone(s2.queue_task)                            # nulla riparte da solo all'avvio
        self.assertIsNone(s2.run_task)
        self.assertEqual(s2.session_file.name, session)             # stessa sessione, stessa trascrizione
        self.assertIn("prima del riavvio", [e.get("text") for e in s2.transcript])
        self.assertEqual(set(s2.project_last), {"alfa"})            # l'esito gia' registrato non si perde
        self.assertEqual(s2.events.events[-1]["ev"], "resume")
        self.assertEqual(s2.events.events[-1]["interrupted"], "beta")
        await s2.after_start()
        note = s2.transcript[-1]["text"]
        self.assertIn("beta (interrotto a meta')", note)
        self.assertIn("L'autonomia e' spenta", note)
        seen2 = self.fake_runs(s2)
        self.assertTrue(await s2.queue_resume())
        await self.wait(lambda: s2.queue_task is None and s2.run_task is None, "coda finita")
        self.assertEqual(seen + seen2, ["alfa", "beta", "beta", "gamma"])
        outcomes = [json.loads(x)["project"] for x in
                    (self.base / "memory" / "progetti.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(outcomes, ["alfa", "beta", "gamma"])       # un esito per progetto, nessun "interrotto"
        st = self.state()
        self.assertEqual((st["running"], st["queue"]), (None, []))
        self.assertFalse(await s2.queue_resume())                   # niente da riprendere

    async def test_clean_shutdown_keeps_the_saved_queue(self):
        self.project("alfa")
        self.project("beta")
        hold = asyncio.Event()
        self.fake_runs(self.s, hold=hold)
        await self.s.queue_add(["alfa", "beta"])
        await self.wait(lambda: self.s.run_project == "alfa", "alfa in corso")
        self.s.shutting_down = True                                 # come fa la chiusura del server
        self.s.queue_task.cancel()
        self.s.run_task.cancel()
        await self.wait(lambda: self.s.run_task is None, "compito fermato")
        self.s.project_done("tr", "interrotto", 1.0)                # cio' che farebbe il compito cancellato
        st = self.state()
        self.assertEqual((st["running"], st["queue"]), ("alfa", ["beta"]))
        self.assertFalse((self.base / "memory" / "progetti.jsonl").exists())
        self.assertEqual(self.new_swarm().queue, ["alfa", "beta"])

    async def test_missing_project_is_dropped_and_reported(self):
        self.project("alfa")
        server.persist.StateStore(server.STATE_PATH).save(["alfa", "sparito"], None, None, True)
        s2 = self.new_swarm()
        self.assertEqual((s2.queue, s2.resumed["dropped"], s2.autonomy), (["alfa"], ["sparito"], True))
        await s2.after_start()
        self.assertIn("sparito", s2.transcript[-1]["text"])
        self.assertIn("Riparte da sola quando il PC e' libero", s2.transcript[-1]["text"])

    async def test_adding_a_project_restarts_a_held_queue(self):
        self.project("alfa")
        self.project("beta")
        server.persist.StateStore(server.STATE_PATH).save(["alfa"], None, None, False)
        s2 = self.new_swarm()
        seen = self.fake_runs(s2)
        self.assertTrue(s2.queue_hold)
        await s2.queue_add(["beta"])                                # una richiesta esplicita del Moderatore
        await self.wait(lambda: s2.queue_task is None and s2.run_task is None, "coda finita")
        self.assertEqual(seen, ["alfa", "beta"])

    async def test_stop_all(self):
        self.project("alfa")
        self.project("beta")
        hold = asyncio.Event()
        self.fake_runs(self.s, hold=hold)
        await self.s.set_autonomy(True)
        await self.s.queue_add(["alfa", "beta"])
        await self.wait(lambda: self.s.run_project == "alfa", "alfa in corso")
        task = self.s.run_task
        await self.s.stop_all()
        await self.wait(lambda: task.cancelled() or task.done(), "compito fermato")
        self.assertEqual(self.s.queue, [])
        self.assertFalse(self.s.autonomy)                           # dopo Stop lo swarm non avvia nulla da solo
        st = self.state()
        self.assertEqual((st["queue"], st["autonomia"]), ([], False))
        self.assertIn("Autonomia spenta con Stop", " ".join(e.get("text", "") for e in self.s.transcript))
        self.assertFalse(self.new_swarm().autonomy)                 # e resta spenta dopo un riavvio

    async def test_new_session_and_session_file_are_saved(self):
        self.assertEqual(self.state()["session"], self.s.session_file.name)
        await self.s.notice("uno")
        self.assertFalse(self.s.session_file.with_name(self.s.session_file.name + ".tmp").exists())
        self.assertEqual(json.loads(self.s.session_file.read_text(encoding="utf-8"))[-1]["text"], "uno")
        server.persist.StateStore(server.STATE_PATH).save([], None, "../../config.json", False)
        self.assertEqual(self.new_swarm().transcript, [])           # un nome di sessione strano non viene aperto


class TestAutonomia(ServerCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.stats = dict(FREE)
        self.snap = mock.patch.object(server.monitor, "snapshot", lambda: dict(self.stats))
        self.snap.start()
        self.S = persist.settings({})

    async def asyncTearDown(self):
        self.snap.stop()
        await super().asyncTearDown()

    async def held_queue(self):
        self.project("alfa")
        server.persist.StateStore(server.STATE_PATH).save(["alfa"], None, None, True)
        s2 = self.new_swarm()
        return s2, self.fake_runs(s2)

    async def test_off_means_nothing_starts(self):
        self.project("alfa")
        server.persist.StateStore(server.STATE_PATH).save(["alfa"], None, None, False)
        s2 = self.new_swarm()
        seen = self.fake_runs(s2)
        started = []
        s2.start_cycle = lambda trigger: started.append(trigger)
        for _ in range(6):
            self.assertIsNone(await s2.autonomy_tick(self.S))
        self.assertEqual((seen, started, s2.auto_why), ([], [], "spenta"))
        self.assertIsNone(s2.queue_task)

    async def test_queue_resumes_after_three_free_checks(self):
        s2, seen = await self.held_queue()
        self.assertIsNone(await s2.autonomy_tick(self.S))
        self.assertIn("controllo 1 di 3", s2.auto_why)
        self.stats["gpu_util"] = 90                                 # il Moderatore apre un gioco
        self.assertIsNone(await s2.autonomy_tick(self.S))
        self.assertIn("GPU in uso al 90%", s2.auto_why)
        self.stats["gpu_util"] = 3
        self.assertEqual([await s2.autonomy_tick(self.S) for _ in range(3)], [None, None, "coda"])   # il conto riparte
        await self.wait(lambda: s2.queue_task is None and s2.run_task is None, "coda finita")
        self.assertEqual(seen, ["alfa"])
        self.assertFalse(s2.queue_hold)

    async def test_nothing_starts_while_the_moderator_uses_the_pc(self):
        s2, seen = await self.held_queue()
        s2.idle_fn = lambda: 12.0
        for _ in range(5):
            self.assertIsNone(await s2.autonomy_tick(self.S))
        self.assertIn("stai usando il PC", s2.auto_why)
        self.assertEqual(seen, [])

    async def test_ollama_down_or_swarm_busy(self):
        s2, seen = await self.held_queue()

        async def down():
            raise OSError("connessione rifiutata")
        s2.ollama_ps = down
        for _ in range(4):
            self.assertIsNone(await s2.autonomy_tick(self.S))
        self.assertIn("Ollama non risponde", s2.auto_why)
        hold = asyncio.Event()
        s2.run_task = asyncio.create_task(hold.wait())
        self.assertIsNone(await s2.autonomy_tick(self.S))
        self.assertEqual(s2.auto_why, "lo swarm sta lavorando")
        hold.set()
        await s2.run_task
        s2.run_task = None
        self.assertEqual(seen, [])

    async def test_cycle_only_when_due(self):
        await self.s.set_autonomy(True)
        started = []
        self.s.start_cycle = lambda trigger: started.append(trigger)
        self.assertEqual([await self.s.autonomy_tick(self.S) for _ in range(3)], [None, None, "ciclo"])
        self.assertEqual(started, ["autonomo"])
        self.s.proposals.add_cycle({"ts": time.time(), "esito": "ok"})
        self.assertIsNone(await self.s.autonomy_tick(self.S))
        self.assertIn("prossimo ciclo di proposte tra 5 h", self.s.auto_why)
        self.s.proposals.data["cycles"].clear()
        self.s.proposals.add([good(titolo=f"Proposta di prova numero {w}", cartella=f"prova_{w}")
                              for w in ("uno", "due", "tre", "quattro", "cinque", "sei")], None)
        for _ in range(4):
            self.assertIsNone(await self.s.autonomy_tick(self.S))
        self.assertIn("6 proposte aspettano", self.s.auto_why)
        self.assertEqual(started, ["autonomo"])

    async def test_payload_and_broadcast_only_on_change(self):
        ws = FakeWS()
        self.s.clients.add(ws)
        await self.s.broadcast_auto()
        await self.s.broadcast_auto()
        self.assertEqual([m["type"] for m in ws.sent], ["auto"])
        await self.s.set_autonomy(True, "Moderatore")
        self.assertEqual((ws.sent[-1]["on"], self.state()["autonomia"]), (True, True))
        self.assertEqual(self.s.events.events[-1]["ev"], "autonomy")


class TestCiclo(ServerCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.project("saldo")
        self.s.project_last = {"saldo": dict(OUTCOMES["saldo"])}
        self.reply = json.dumps({"proposte": [good(), good("swarm"), good(titolo="Senza fonte vera", cartella="altro",
                                                                          fonti=["P:inventato"])]})
        self.calls = []

        async def cycle_call(prof, messages, ps):
            self.calls.append({"model": prof["model"], "messages": messages})
            return self.reply, {"tokens": 321, "prompt_tokens": 1500, "load_s": 0.0}
        self.s.cycle_call = cycle_call

    def tree(self):
        return sorted(str(p.relative_to(self.ws)) for p in self.ws.rglob("*"))

    async def run_cycle(self, trigger="moderatore"):
        self.assertTrue(self.s.start_cycle(trigger))
        await self.wait(lambda: self.s.run_task is None, "ciclo finito")

    async def test_cycle_writes_proposals_and_starts_nothing(self):
        before = self.tree()
        ws = FakeWS()
        self.s.clients.add(ws)
        await self.run_cycle()
        items = self.s.proposals.items()
        self.assertEqual([(p["id"], p["tipo"], p["stato"]) for p in items],
                         [("p001", "progetto", "nuova"), ("p002", "swarm", "nuova")])
        self.assertIn("progetto saldo", items[0]["fonti_testo"]["P:saldo"])      # la fonte com'era, accanto alla proposta
        cyc = self.s.proposals.data["cycles"][-1]
        self.assertEqual((cyc["esito"], cyc["proposte"], cyc["lette"], cyc["tokens"], cyc["trigger"]),
                         ("ok", 2, 3, 321, "moderatore"))
        self.assertEqual(cyc["scartate"][0]["titolo"], "Senza fonte vera")
        self.assertEqual(self.tree(), before)                       # niente scritto nel workspace
        self.assertEqual((self.s.queue, self.s.queue_task, self.s.run_project, self.s.state), ([], None, None, "idle"))
        self.assertIsNone(self.s.run_kind)
        evs = [e for e in self.s.events.events if e["ev"] == "proactive"]
        self.assertEqual([e["phase"] for e in evs], ["inizio", "fine"])
        self.assertEqual((evs[1]["proposte"], evs[1]["ids"], evs[1]["scartate"]), (2, ["p001", "p002"], 1))
        self.assertIn("[P:saldo]", self.calls[0]["messages"][1]["content"])
        self.assertEqual(self.calls[0]["model"], self.s.brain.profiles["Coder"]["model"])
        self.assertIn("Nessun compito e' stato avviato", self.s.transcript[-1]["text"])
        last = [m for m in ws.sent if m["type"] == "proposals"][-1]
        self.assertEqual((last["busy"], last["stats"]["nuove"], last["items"][0]["id"]), (False, 2, "p002"))
        json.dumps(self.s.proposals_payload())

    async def test_garbage_answer_gives_no_proposal(self):
        self.reply = "Mi dispiace, non ho capito."
        await self.run_cycle()
        self.assertEqual(self.s.proposals.items(), [])
        self.assertEqual(self.s.proposals.data["cycles"][-1]["esito"], "nessuna proposta valida")
        self.assertEqual(self.s.state, "idle")

    async def test_time_budget_stops_the_call(self):
        gone = []

        async def slow(prof, messages, ps):
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                gone.append(True)
                raise
        self.s.cycle_call = slow
        self.s.pro_settings = lambda: dict(proactive.settings(None), budget_s=0.05)
        await self.run_cycle()
        self.assertIn("budget di tempo superato", self.s.proposals.data["cycles"][-1]["esito"])
        await asyncio.sleep(0.05)
        self.assertEqual(gone, [True])                              # la chiamata al modello e' stata davvero fermata
        self.assertEqual((self.s.proposals.items(), self.s.state, self.s.run_task), ([], "idle", None))

    async def test_energy_budget_stops_the_call(self):
        joules = iter(range(0, 10 ** 9, 30000))

        async def slow(prof, messages, ps):
            await asyncio.sleep(30)
        self.s.cycle_call = slow
        with mock.patch.object(server.monitor, "energy_j", lambda: float(next(joules))):
            await self.run_cycle()
        self.assertIn("budget di energia superato", self.s.proposals.data["cycles"][-1]["esito"])
        self.assertEqual(self.s.proposals.items(), [])

    async def test_model_error_is_reported_not_raised(self):
        async def broken(prof, messages, ps):
            raise RuntimeError("Ollama 500: errore")
        self.s.cycle_call = broken
        await self.run_cycle()
        self.assertIn("errore: RuntimeError", self.s.proposals.data["cycles"][-1]["esito"])
        self.assertEqual(self.s.transcript[-1]["level"], "error")
        self.assertEqual(self.s.state, "idle")

    async def test_stop_interrupts_a_cycle(self):
        async def slow(prof, messages, ps):
            await asyncio.sleep(30)
        self.s.cycle_call = slow
        self.assertTrue(self.s.start_cycle("autonomo"))
        await self.wait(lambda: self.calls == [] and self.s.state == "running", "ciclo avviato")
        self.assertFalse(self.s.start_cycle("moderatore"))          # uno alla volta
        ws = FakeWS()
        n = len(self.s.transcript)
        await self.s.user_message("compito per il gruppo", ws=ws)   # il gruppo aspetta la fine del ciclo
        self.assertEqual((len(self.s.transcript), ws.sent[0]["type"]), (n, "busy"))
        await self.s.stop_all()
        await self.wait(lambda: self.s.run_task is None, "ciclo fermato")
        self.assertEqual(self.s.proposals.data["cycles"][-1]["esito"], "interrotto")
        self.assertIsNone(self.s.proposals.last_cycle_ts())         # un ciclo interrotto non fa aspettare sei ore

    async def test_autonomous_cycle_frees_the_model(self):
        freed = []

        async def unload(keep=None):
            freed.append(keep)
            self.s.loaded_model = None
        self.s.unload = unload
        await self.run_cycle("moderatore")
        self.assertEqual(freed, [])                                 # chiesto dal Moderatore: il modello resta pronto
        self.reply = json.dumps({"proposte": [good(titolo="Un altro progetto di prova", cartella="altro_progetto")]})
        await self.run_cycle("autonomo")
        self.assertEqual(freed, [None])                             # avviato da solo: la VRAM torna al Moderatore


class TestDecisione(ServerCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.project("saldo")
        self.s.proposals.add([good(), good("swarm"), good(titolo="Statistiche su file di testo", cartella="saldo"),
                              good(titolo="Terza proposta di progetto", cartella="terza")], None)

    async def test_approving_a_project_creates_the_folder_and_does_not_start_it(self):
        rec = await self.s.decide_proposal("p001", "approva", "ottima idea")
        self.assertEqual((rec["stato"], rec["project"], rec["nota"]), ("approvata", "orbite", "ottima idea"))
        text = (self.ws / "orbite" / "COMPITO.md").read_text(encoding="utf-8")
        self.assertIn("periodo(a_km, mu)", text)
        self.assertEqual((self.s.queue, self.s.queue_task, self.s.run_task), ([], None, None))   # parte solo se messo in coda
        self.assertEqual(self.s.events.events[-1]["ev"], "proposal_decision")
        self.assertEqual(proactive.ProposalStore(server.PROPOSALS_PATH).get("p001")["project"], "orbite")
        with self.assertRaises(proactive.ProposalError):
            await self.s.decide_proposal("p001", "approva")

    async def test_approve_and_queue(self):
        seen = self.fake_runs(self.s)
        await self.s.decide_proposal("p001", "approva", queue=True)
        await self.wait(lambda: self.s.queue_task is None and self.s.run_task is None, "coda finita")
        self.assertEqual(seen, ["orbite"])

    async def test_edit_before_approving(self):
        rec = await self.s.decide_proposal("p004", "approva", edit={"cartella": "kepler", "consegna": BRIEF + " Usa solo math."})
        self.assertEqual((rec["project"], rec["cartella"], rec["modificata"]), ("kepler", "kepler", True))
        self.assertIn("Usa solo math.", (self.ws / "kepler" / "COMPITO.md").read_text(encoding="utf-8"))
        self.assertFalse((self.ws / "terza").exists())

    async def test_brief_without_test_rule_gets_one(self):
        await self.s.decide_proposal("p004", "approva", edit={"consegna": "Scrivi un modulo che calcola la media mobile "
                                                                         "di una lista di numeri con finestra n. " * 2})
        self.assertIn("python -m unittest", (self.ws / "terza" / "COMPITO.md").read_text(encoding="utf-8"))

    async def test_swarm_proposal_changes_nothing(self):
        before = sorted(str(p) for p in self.ws.rglob("*"))
        cfg_before = (ROOT / "swarm" / "config.json").read_bytes(), (ROOT / "swarm" / "brain.json").read_bytes()
        rec = await self.s.decide_proposal("p002", "approva")
        self.assertEqual((rec["stato"], rec.get("project")), ("approvata", None))
        self.assertEqual(sorted(str(p) for p in self.ws.rglob("*")), before)
        self.assertEqual(((ROOT / "swarm" / "config.json").read_bytes(), (ROOT / "swarm" / "brain.json").read_bytes()), cfg_before)
        self.assertEqual((self.s.queue, self.s.run_task), ([], None))

    async def test_reject_and_errors(self):
        rec = await self.s.decide_proposal("p001", "rifiuta", "troppo presto")
        self.assertEqual(rec["stato"], "rifiutata")
        self.assertFalse((self.ws / "orbite").exists())
        with self.assertRaises(projects.ProjectError):              # la cartella esiste gia': la proposta resta da decidere
            await self.s.decide_proposal("p003", "approva")
        self.assertEqual(self.s.proposals.get("p003")["stato"], "nuova")
        with self.assertRaises(projects.ProjectError):
            await self.s.decide_proposal("p004", "approva", edit={"cartella": "..\\fuori"})
        self.assertEqual(self.s.proposals.get("p004")["stato"], "nuova")
        for pid, action in (("p999", "approva"), ("p004", "esegui")):
            with self.assertRaises(proactive.ProposalError):
                await self.s.decide_proposal(pid, action)
        self.assertEqual(self.s.proposals.stats()["utili_pct"], 0)


if __name__ == "__main__":
    unittest.main()

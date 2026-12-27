"""I-66: modello per area e modelli in cloud (swarm/core/providers.py). Nessuna rete vera e nessuna chiave vera:
i provider sono un server finto su 127.0.0.1 e le chiavi sono testi inventati in una cartella temporanea.

python -m unittest tests.test_provider -v"""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "swarm"))

from core import envelope, genome, providers  # noqa: E402
from core.brain import Brain  # noqa: E402
from core.events import EventLog  # noqa: E402

try:
    import anthropic  # noqa: F401
except ImportError:
    anthropic = None

BRAIN = json.loads((ROOT / "swarm" / "brain.json").read_text(encoding="utf-8"))
CFG = json.loads((ROOT / "swarm" / "config.json").read_text(encoding="utf-8"))
FINTA = "chiave-finta-di-prova-0123456789"
STRUMENTO = {"type": "function", "function": {"name": "read_file", "description": "Legge un file",
                                              "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                                                             "required": ["path"]}}}


class Finto(BaseHTTPRequestHandler):
    """Risponde come un provider. Le risposte da dare e le richieste ricevute stanno sul server."""

    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.server.seen.append(("GET", self.path, dict(self.headers), None))
        self._send(200, {"data": [{"id": "modello-a"}, {"id": "text-embedding-x"}, {"id": "modello-b"}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        self.server.seen.append(("POST", self.path, dict(self.headers), body))
        code, obj = self.server.replies.pop(0)
        self._send(code, obj)


class ConServer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = Path(self.tmp.name) / ".env"
        self.env.write_text("NODE_KEY_LOCAL_SWARM_EXP_01=valore-del-nodo\n# commento\n", encoding="utf-8")
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Finto)
        self.srv.seen, self.srv.replies = [], []
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.p = [mock.patch.object(providers, "ENV_FILE", self.env),
                  mock.patch.dict(providers.PROVIDERS["openai"], {"base": base + "/v1"}),
                  mock.patch.dict(providers.PROVIDERS["anthropic"], {"base": base}),
                  mock.patch.dict("os.environ", {p["env"]: "" for p in providers.PROVIDERS.values()})]
        for x in self.p:
            x.start()
        providers._models.clear()
        providers._raw.clear()

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()
        providers._models.clear()


class Nomi(unittest.TestCase):
    def test_nomi(self):
        self.assertEqual(providers.split("@anthropic/claude-opus-5-6"), ("anthropic", "claude-opus-5-6"))
        self.assertEqual(providers.split("@openrouter/meta/llama-3"), ("openrouter", "meta/llama-3"))
        for locale in ("qwen3-coder:30b", "zhamm/Muse-Glimmer:1.5-30B", "@sconosciuto/x", "@anthropic", "", None, 3):
            self.assertFalse(providers.is_cloud(locale), locale)


class Chiavi(ConServer):
    def test_scrive_toglie_e_non_tocca_le_altre_righe(self):
        self.assertEqual(providers.key("openai"), ("", ""))
        providers.set_key("openai", "  " + FINTA + " ")
        self.assertEqual(providers.key("openai"), (FINTA, "file"))
        righe = self.env.read_text(encoding="utf-8").splitlines()
        self.assertEqual(righe[:2], ["NODE_KEY_LOCAL_SWARM_EXP_01=valore-del-nodo", "# commento"])
        providers.set_key("openai", FINTA + "-nuova")          # sostituisce, non duplica
        self.assertEqual(sum(1 for r in self.env.read_text(encoding="utf-8").splitlines() if r.startswith("OPENAI_")), 1)
        providers.set_key("openai", "")
        self.assertEqual(self.env.read_text(encoding="utf-8"), "NODE_KEY_LOCAL_SWARM_EXP_01=valore-del-nodo\n# commento\n")

    def test_rifiuta_chiavi_non_valide(self):
        for cattiva in ("corta", "con spazio dentro 123", "riga\nNODE_KEY_LOCAL_SWARM_EXP_01=x"):
            with self.assertRaises(providers.ProviderError):
                providers.set_key("openai", cattiva)
        with self.assertRaises(providers.ProviderError):
            providers.set_key("inesistente", FINTA)
        self.assertNotIn("OPENAI", self.env.read_text(encoding="utf-8"))

    def test_lo_stato_non_contiene_mai_la_chiave(self):
        providers.set_key("openai", FINTA)
        providers.models("openai")
        testo = json.dumps(providers.status())
        self.assertNotIn(FINTA, testo)
        self.assertNotIn("valore-del-nodo", testo)
        st = {p["id"]: p for p in providers.status()}
        self.assertEqual((st["openai"]["chiave"], st["openai"]["modelli"], st["mistral"]["chiave"]), (True, 2, False))

    def test_ambiente_vince_sul_file(self):
        providers.set_key("openai", FINTA)
        with mock.patch.dict("os.environ", {"OPENAI_API_KEY": "dall-ambiente-12345"}):
            self.assertEqual(providers.key("openai"), ("dall-ambiente-12345", "ambiente"))

    def test_elenco_modelli_solo_con_chiave_e_senza_modelli_non_di_chat(self):
        self.assertEqual(providers.all_models(), [])
        self.assertEqual(self.srv.seen, [])                     # senza chiave nessuna richiesta parte
        providers.set_key("openai", FINTA)
        self.assertEqual(providers.all_models(), ["@openai/modello-a", "@openai/modello-b"])
        self.assertEqual(self.srv.seen[0][2].get("Authorization"), "Bearer " + FINTA)


class Conversazione(unittest.TestCase):
    MSG = [{"role": "system", "content": "regole"}, {"role": "user", "content": "leggi a.txt"},
           {"role": "assistant", "content": "", "tool_calls": [
               {"function": {"name": "read_file", "arguments": {"path": "a.txt"}}},
               {"function": {"name": "read_file", "arguments": '{"path": "b.txt"}'}}]},
           {"role": "tool", "content": "contenuto di a", "tool_name": "read_file"},
           {"role": "user", "content": "[Moderatore]: basta cosi'"}]

    def test_openai_ogni_chiamata_ha_il_suo_risultato(self):
        out = providers._to_openai(self.MSG)
        ids = [c["id"] for c in out[2]["tool_calls"]]
        self.assertEqual(len(set(ids)), 2)
        self.assertEqual([m.get("tool_call_id") for m in out[3:5]], ids)        # la seconda riceve un segnaposto
        self.assertEqual(out[4]["content"], "(non eseguita)")
        self.assertEqual(json.loads(out[2]["tool_calls"][1]["function"]["arguments"]), {"path": "b.txt"})
        self.assertEqual(out[5], {"role": "user", "content": "[Moderatore]: basta cosi'"})

    def test_anthropic_sistema_a_parte_e_risultati_in_un_solo_messaggio(self):
        system, out = providers._to_anthropic(self.MSG)
        self.assertEqual(system, "regole")
        self.assertEqual([m["role"] for m in out], ["user", "assistant", "user"])
        self.assertEqual([b["type"] for b in out[1]["content"]], ["tool_use", "tool_use"])
        self.assertEqual([b["type"] for b in out[2]["content"]], ["tool_result", "tool_result", "text"])
        self.assertEqual([b["tool_use_id"] for b in out[2]["content"][:2]], [b["id"] for b in out[1]["content"]])

    def test_anthropic_inizia_con_utente_e_non_finisce_con_assistente(self):
        _, out = providers._to_anthropic([{"role": "assistant", "content": "piano"}])
        self.assertEqual([m["role"] for m in out], ["user", "assistant", "user"])

    def test_risultato_senza_chiamata_diventa_testo(self):
        out = providers._to_openai([{"role": "tool", "content": "x", "tool_name": "list_dir"}])
        self.assertEqual(out, [{"role": "user", "content": "[risultato di list_dir]: x"}])


class ChiamateOpenAI(ConServer):
    def setUp(self):
        super().setUp()
        providers.set_key("openai", FINTA)

    def test_strumenti_andata_e_ritorno(self):
        self.srv.replies.append((200, {"choices": [{"finish_reason": "tool_calls", "message": {"content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "read_file", "arguments": '{"path": "a.txt"}'}}]}}],
            "usage": {"prompt_tokens": 11, "completion_tokens": 7}}))
        r = providers.chat("@openai/modello-a", [{"role": "user", "content": "leggi"}], [STRUMENTO], 512, 0.3)
        self.assertEqual(r["calls"], [{"id": "c1", "function": {"name": "read_file", "arguments": {"path": "a.txt"}}}])
        self.assertEqual(r["stats"], {"prompt_tokens": 11, "gen_tokens": 7, "done_reason": "tool_calls"})
        _, path, headers, body = self.srv.seen[-1]
        self.assertEqual(path, "/v1/chat/completions")
        self.assertEqual(headers.get("Authorization"), "Bearer " + FINTA)
        self.assertEqual((body["model"], body["max_completion_tokens"], body["temperature"], body["tools"]),
                         ("modello-a", 512, 0.3, [STRUMENTO]))

    def test_senza_temperatura_se_il_modello_la_rifiuta(self):
        self.srv.replies += [(400, {"error": {"message": "Unsupported value: 'temperature'"}}),
                             (200, {"choices": [{"finish_reason": "stop", "message": {"content": "ciao"}}]})]
        r = providers.chat("@openai/modello-a", [{"role": "user", "content": "x"}], None, 64, 0.3)
        self.assertEqual(r["content"], "ciao")
        self.assertNotIn("temperature", self.srv.seen[-1][3])

    def test_errore_senza_chiave_dentro(self):
        self.srv.replies.append((401, {"error": {"message": f"Incorrect API key provided: {FINTA}"}}))
        with self.assertRaises(providers.ProviderError) as e:
            providers.chat("@openai/modello-a", [{"role": "user", "content": "x"}])
        self.assertIn("HTTP 401", str(e.exception))
        self.assertNotIn(FINTA, str(e.exception))

    def test_senza_chiave_non_parte(self):
        providers.set_key("openai", "")
        with self.assertRaises(providers.ProviderError):
            providers.chat("@openai/modello-a", [{"role": "user", "content": "x"}])
        self.assertEqual(self.srv.seen, [])


@unittest.skipIf(anthropic is None, "libreria anthropic non installata")
class ChiamateAnthropic(ConServer):
    def setUp(self):
        super().setUp()
        providers.set_key("anthropic", FINTA)

    def risposta(self, content, stop="end_turn"):
        return (200, {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                      "content": content, "stop_reason": stop, "stop_sequence": None,
                      "usage": {"input_tokens": 20, "output_tokens": 9}})

    def test_strumenti_e_ragionamento_che_torna_identico(self):
        blocchi = [{"type": "thinking", "thinking": "", "signature": "firma"},
                   {"type": "text", "text": "Leggo il file."},
                   {"type": "tool_use", "id": "toolu_1", "name": "read_file", "input": {"path": "a.txt"}}]
        self.srv.replies += [self.risposta(blocchi, "tool_use"), self.risposta([{"type": "text", "text": "Fatto."}])]
        msgs = [{"role": "system", "content": "regole"}, {"role": "user", "content": "leggi a.txt"}]
        r = providers.chat("@anthropic/claude-opus-5-6", msgs, [STRUMENTO], 4096, 0.3)
        self.assertEqual((r["content"], r["stats"]["done_reason"]), ("Leggo il file.", "tool_use"))
        self.assertEqual(r["calls"], [{"id": "toolu_1", "function": {"name": "read_file", "arguments": {"path": "a.txt"}}}])
        _, path, headers, body = self.srv.seen[-1]
        self.assertEqual(path, "/v1/messages")
        h = {k.lower(): v for k, v in headers.items()}       # l'SDK sceglie l'intestazione secondo la sua versione
        self.assertIn(FINTA, (h.get("x-api-key"), (h.get("authorization") or "").removeprefix("Bearer ")))
        self.assertEqual(body["system"], "regole")
        self.assertNotIn("temperature", body)                    # i modelli Claude di adesso la rifiutano
        self.assertGreaterEqual(body["max_tokens"], 16000)
        self.assertEqual(body["tools"][0]["input_schema"], STRUMENTO["function"]["parameters"])
        # secondo passo, come lo fa lo swarm: stessa chiamata piu' il risultato dello strumento
        msgs += [{"role": "assistant", "content": r["content"], "tool_calls": r["calls"]},
                 {"role": "tool", "content": "contenuto", "tool_name": "read_file"}]
        r2 = providers.chat("@anthropic/claude-opus-5-6", msgs, [STRUMENTO], 4096, 0.3)
        self.assertEqual((r2["content"], r2["calls"]), ("Fatto.", []))
        inviati = self.srv.seen[-1][3]["messages"]
        self.assertEqual([b["type"] for b in inviati[1]["content"]], ["thinking", "text", "tool_use"])
        self.assertEqual(inviati[1]["content"][0]["signature"], "firma")
        self.assertEqual(inviati[2]["content"][0], {"type": "tool_result", "tool_use_id": "toolu_1", "content": "contenuto"})

    def test_limite_di_uscita_e_rifiuto(self):
        self.srv.replies += [self.risposta([{"type": "text", "text": "meta'"}], "max_tokens"),
                             self.risposta([], "refusal")]
        m = [{"role": "user", "content": "x"}]
        self.assertEqual(providers.chat("@anthropic/claude-opus-5-6", m)["stats"]["done_reason"], "length")
        self.assertIn("rifiutato", providers.chat("@anthropic/claude-opus-5-6", m)["content"])

    def test_chiave_sbagliata(self):
        self.srv.replies.append((401, {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}))
        with self.assertRaises(providers.ProviderError) as e:
            providers.chat("@anthropic/claude-opus-5-6", [{"role": "user", "content": "x"}])
        self.assertIn("chiave non valida", str(e.exception))
        self.assertNotIn(FINTA, str(e.exception))


class ModelloPerArea(unittest.TestCase):
    def brain(self, scelte):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        async def run_agent(agent, env):
            return ""
        b = Brain(BRAIN, CFG["agents"], EventLog(Path(tmp.name) / "e.jsonl"), run_agent)
        b.area_models = scelte
        return b

    def test_la_scelta_vince_su_brain_json_e_sul_profilo(self):
        b = self.brain({"Cervelletto": "mio-modello:7b", "Talamo": "@openai/modello-a"})
        per_area = {a["area"]: a["model"] for a in b.agents()}
        self.assertEqual(per_area["Cervelletto"], "mio-modello:7b")
        self.assertEqual(per_area["Esecuzione"], self.brain({}).agent_for(BRAIN_AREA("Esecuzione"))["model"])
        self.assertEqual(b.area_profile("Talamo", "Coder")["model"], "@openai/modello-a")
        self.assertEqual(b.area_profile("Intermediario", "Coder")["model"], b.profiles["Coder"]["model"])
        self.assertEqual(b.profiles["Coder"]["model"], CFG_PROFILO("Coder"))       # il profilo non viene toccato

    def test_un_modello_in_cloud_non_conta_come_scambio(self):
        b = self.brain({"Cervelletto": "@anthropic/claude-opus-5-6"})
        self.assertIsNone(b.model_of(envelope.make("Esecuzione/coding/Coder", "Cervelletto", "result", "x")))
        self.assertIsNotNone(b.model_of(envelope.make("Esecutivo/piano/Architetto", "Esecuzione", "task", "x")))

    def test_genoma(self):
        cfg = json.loads(json.dumps(CFG))
        cfg["area_models"] = {"Cervelletto": "@anthropic/claude-opus-5-6"}
        self.assertEqual(genome.validate(cfg, BRAIN), [])
        cfg["area_models"] = {"Cervelletto": ""}
        self.assertTrue(any("area_models" in e for e in genome.validate(cfg, BRAIN)))


def BRAIN_AREA(nome):
    return next(a for a in BRAIN["areas"] if a["name"] == nome)


def CFG_PROFILO(nome):
    return next(p["model"] for p in CFG["agents"] if p["name"] == nome)


class Impostazioni(unittest.TestCase):
    def test_solo_aree_con_un_modello_e_vuoto_torna_al_predefinito(self):
        import server
        cfg = {"agents": []}
        aree = ("Cervelletto", "Talamo")
        server.apply_settings(cfg, {"area_models": {"Cervelletto": " x:1b ", "Memoria": "y", "Talamo": "", "Altro": 3}}, aree)
        self.assertEqual(cfg["area_models"], {"Cervelletto": "x:1b"})
        server.apply_settings(cfg, {"max_auto_turns": 3}, aree)            # altre impostazioni: la scelta resta
        self.assertEqual(cfg["area_models"], {"Cervelletto": "x:1b"})
        server.apply_settings(cfg, {"area_models": {}}, aree)
        self.assertNotIn("area_models", cfg)


if __name__ == "__main__":
    unittest.main()

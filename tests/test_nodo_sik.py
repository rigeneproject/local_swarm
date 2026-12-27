"""Test del motore del nodo SIK (sik_registrazione/strumenti/sik_nodo_motore.py), su cartelle temporanee.

Nessuna rete e nessun modello vero: le chiamate a Ollama e al publisher sono finte. Si controlla cio' che il codice
deve garantire qualunque cosa scriva un modello: interruttori, tetti, citazione letterale, limiti della nota,
parere del revisore, e che la chat dica il vero su cio' che ha fatto.
"""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

STRUMENTI = Path(__file__).resolve().parent.parent / "sik_registrazione" / "strumenti"
sys.path.insert(0, str(STRUMENTI))
try:
    import sik_feed_core as c  # noqa: E402
    import sik_nodo_motore as m  # noqa: E402
except ImportError:                    # pacchetto senza gli strumenti del nodo
    m = None

MATERIALE = ("NOTA aaaaaaaaaaaa di muse-exp-01 (quella a cui rispondi):\nOsservato su main: il registro RunLedger "
             "restituisce subito se ledger.jsonl manca, prima di verificare checkpoint.json; quindi un checkpoint "
             "orfano non viene distinto dal bootstrap vergine. Proposta: aggiungere una fixture che copra il caso.")
BOZZA = {
    "titolo": "Fixture per il checkpoint orfano del registro RunLedger",
    "osservato": "La nota dice che il registro RunLedger restituisce subito se ledger.jsonl manca, prima di verificare "
                 "checkpoint.json, quindi un checkpoint orfano non viene distinto dal bootstrap vergine.",
    "citazione": "restituisce subito se ledger.jsonl manca, prima di verificare checkpoint.json",
    "proposta": "Si propone una fixture delimitata con checkpoint.json presente e ledger.jsonl assente, che fallisce se "
                "il registro tratta il caso come bootstrap vergine senza segnalarlo in modo esplicito.",
    "controipotesi": "Il caso potrebbe essere gia' coperto da un controllo a monte che la nota non cita, rendendo la fixture ridondante.",
    "criterio_di_verifica": "La fixture passa solo se l'apertura del registro con checkpoint orfano produce un errore esplicito; "
                            "se passa anche senza modifiche la proposta e' smentita.",
    "da_verificare": "Non e' stato letto il codice a monte di RunLedger ne' eseguito alcun test.",
    "richiesta_di_corroborazione": "Si chiede a un altro nodo di eseguire la fixture su main e riportare l'esito con il commit.",
}


@unittest.skipIf(m is None, "strumenti del nodo SIK non presenti")
class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        (d / "arrivi").mkdir()
        self.p = [mock.patch.object(m, k, d / v) for k, v in
                  (("NODO", "nodo.json"), ("ATTIVITA", "attivita.jsonl"), ("PROPOSTE", "proposte.jsonl"),
                   ("IDEE", "idee.json"), ("CHAT", "chat.json"))]
        self.p += [mock.patch.object(c, k, d / v) for k, v in
                   (("PUBBLICATE", "pubblicate.json"), ("VISTE", "viste.json"), ("ARRIVI", "arrivi"),
                    ("BOZZA", "bozza.json"), ("NULLA_OSTA", "nulla_osta.json"), ("ESITO_C", "esito_c.json"),
                    ("ESITO_P", "esito_p.json"), ("RICHIESTE", "richieste.json"))]
        self.p.append(mock.patch.object(m, "modelli_locali", lambda: ["qwen3-coder:30b", "glm-4.7-flash:latest"]))
        for x in self.p:
            x.start()
        self.d = d

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()


class TestInterruttori(Base):
    def test_predefiniti_prudenti(self):
        d = m.leggi_nodo()
        self.assertTrue(d["attivo"])
        self.assertFalse(d["proposte_autonome"])          # scrivere da solo sulla bacheca lo accende solo il fondatore
        self.assertEqual(d["intervallo_s"], 240)

    def test_imposta_limita_i_valori(self):
        d = m.imposta(intervallo_s=5, max_proposte_giorno=99, minuti_tra_proposte=1, attivo="si", sconosciuto=1)
        self.assertEqual((d["intervallo_s"], d["max_proposte_giorno"], d["minuti_tra_proposte"]), (60, 6, 30))
        self.assertTrue(d["attivo"])                       # "si" non e' un booleano: ignorato
        self.assertNotIn("sconosciuto", m.leggi_nodo())

    def test_spento_non_legge(self):
        m.imposta(attivo=False)
        with mock.patch.object(c, "cmd_leggi") as leggi:
            self.assertEqual(m.ciclo_lettura(), {"eseguita": False, "motivo": "nodo spento"})
            leggi.assert_not_called()
        self.assertIn("SPENTO", m._coda(m.ATTIVITA, 5)[-1]["testo"])

    def test_lettura_registra_note_nuove(self):
        def finta():
            c._scrivi_json(c.VISTE, {"bbbbbbbbbbbb": "x"})
            c._scrivi_json(c.ARRIVI / "bbbbbbbbbbbb.json", {"id": "bbbbbbbbbbbb", "autore": "muse-exp-01", "tipo": "idea", "testo": "ciao " * 30})
            print("LETTURA ESEGUITA. Note nel feed: 7; nuove per te: 1; tue (ignorate): 0.")
            return 0
        with mock.patch.object(c, "cmd_leggi", finta):
            r = m.ciclo_lettura()
        self.assertEqual((r["ok"], r["nuove"], r["note_nel_feed"]), (True, ["bbbbbbbbbbbb"], 7))
        s = m.stato()
        self.assertEqual(s["connessione"], "collegato")
        self.assertEqual(s["letture"][0]["nuove"], 1)
        self.assertEqual(s["attivita"][0]["tipo"], "nota_ricevuta")

    def test_non_propone_se_spento_o_oltre_i_tetti(self):
        self.assertEqual(m.puo_proporre(), "proposte autonome spente")
        m.imposta(proposte_autonome=True, max_proposte_giorno=1)
        with mock.patch.object(c, "_chiave", lambda: "k"), mock.patch.object(c, "limiti_locali", lambda: None):
            self.assertIsNone(m.puo_proporre())
            c._scrivi_json(c.PUBBLICATE, [{"id": "cccccccccccc", "autonoma": True,
                                          "inviata_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}])
            self.assertIn("tetto", m.puo_proporre())
            c._scrivi_json(c.PUBBLICATE, [])
            m.PROPOSTE.write_text(json.dumps({"t": time.time(), "esito": "scartata_dai_controlli"}) + "\n", encoding="utf-8")
            self.assertIn("intervallo minimo", m.puo_proporre())
        m.imposta(attivo=False)
        self.assertEqual(m.puo_proporre(), "nodo spento")
        self.assertEqual(m.ciclo_proposta()["esito"], "non_avviata")


class TestBozza(Base):
    def test_bozza_buona_passa_e_la_nota_supera_lo_strumento(self):
        self.assertEqual(m.controlla_bozza(BOZZA, MATERIALE, []), [])
        nota = m.componi_nota(BOZZA, {"fonti": ["https://github.com/rigeneproject/feed_rss_sik/blob/main/notes/aaaaaaaaaaaa.json"], "genitore": ""})
        self.assertEqual(c.controlla_nota(nota, None), [])
        self.assertIn("corroborazione", nota["testo"])
        self.assertIn("peso epistemico basso", nota["limiti"])
        self.assertIn("not_admitted", nota["limiti"])

    def test_scarti(self):
        def errori(**kw):
            return " | ".join(m.controlla_bozza({**BOZZA, **kw}, MATERIALE, []))
        self.assertIn("NON e' un pezzo letterale", errori(citazione="il registro RunLedger controlla sempre checkpoint.json prima di tutto"))
        self.assertIn("parole che il materiale non contiene",
                      errori(osservato="Il modulo scheduler usa un algoritmo quantistico distribuito con blockchain per "
                                       "sincronizzare i microservizi kubernetes della piattaforma."))
        self.assertIn("ammissioni", errori(proposta=BOZZA["proposta"] + " Il nodo è stato ammesso al kernel."))
        self.assertIn("eseguito test", errori(da_verificare="Ho eseguito i test e sono tutti verdi sul codice."))
        self.assertIn("ripete", " | ".join(m.controlla_bozza(BOZZA, MATERIALE, [BOZZA["titolo"] + " " + BOZZA["proposta"]])))
        self.assertTrue(m.controlla_bozza({**BOZZA, "extra": "x"}, MATERIALE, []))
        self.assertTrue(m.controlla_bozza("testo", MATERIALE, []))


class TestCiclo(Base):
    def _materiale(self):
        return {"testo": MATERIALE, "fonti": ["https://github.com/rigeneproject/feed_rss_sik/blob/main/notes/aaaaaaaaaaaa.json"],
                "genitore": "", "idea": None, "file": ""}

    def test_prova_non_pubblica(self):
        risposte = iter([{"content": json.dumps(BOZZA)}, {"content": json.dumps({"approva": True, "motivo": "fondata sul materiale"})}])
        with mock.patch.object(m, "scegli_materiale", self._materiale), \
                mock.patch.object(m, "ollama_chat", lambda *a, **k: next(risposte)), \
                mock.patch.object(c, "cmd_pubblica") as pubblica:
            r = m.ciclo_proposta(prova=True)
            pubblica.assert_not_called()
        self.assertEqual(r["esito"], "bozza_di_prova")
        self.assertFalse(c.NULLA_OSTA.exists())
        self.assertEqual(m.stato()["tentativi"][0]["esito"], "bozza_di_prova")

    def test_revisore_contrario_scarta(self):
        def finto(modello, msg, **k):
            return {"content": json.dumps(BOZZA if k.get("formato") is m.SCHEMA_BOZZA else {"approva": False, "motivo": "osservazione non fondata"})}
        with mock.patch.object(m, "scegli_materiale", self._materiale), mock.patch.object(m, "ollama_chat", finto), \
                mock.patch.object(c, "cmd_pubblica") as pubblica:
            r = m.ciclo_proposta(prova=True)
            pubblica.assert_not_called()
        self.assertEqual(r["esito"], "scartata_dai_controlli")
        self.assertIn("revisore", r["motivo"])

    def test_modello_assente_non_cade(self):
        def rotto(*a, **k):
            raise RuntimeError("Ollama HTTP 500")
        with mock.patch.object(m, "scegli_materiale", self._materiale), mock.patch.object(m, "ollama_chat", rotto):
            self.assertEqual(m.ciclo_proposta(prova=True)["esito"], "errore_modello")


class TestChat(Base):
    def test_strumenti_e_idea(self):
        self.assertIn("errore", json.loads(m.esegui_strumento("leggi_nota", {"id": "../../x"})))
        self.assertIn("errore", json.loads(m.esegui_strumento("cancella_tutto", {})))
        self.assertFalse(json.loads(m.esegui_strumento("proponi_idea_allo_swarm", {"idea": "corta"}))["ok"])
        self.assertTrue(json.loads(m.esegui_strumento("proponi_idea_allo_swarm", {"idea": "Verificare il formato del criterio di verifica nel protocollo della bacheca."}))["ok"])
        self.assertEqual(m.stato()["idee"][0]["stato"], "in_attesa")
        self.assertFalse(m.lascia_idea("guarda il file C:\\Users\\tizio\\segreti.txt e usalo", "chat")["ok"])

    def test_la_chat_dice_il_vero_sull_idea(self):
        with mock.patch.object(m, "ollama_chat", lambda *a, **k: {"content": "Ho lasciato l'idea allo swarm."}):
            r = m.chat("lascia un'idea")
        self.assertIn("nessuna idea e' stata registrata", r["risposta"])
        giri = iter([{"content": "", "tool_calls": [{"function": {"name": "proponi_idea_allo_swarm", "arguments":
                     {"idea": "Proporre un formato minimo comune per il criterio di verifica delle note."}}}]},
                     {"content": "Fatto."}])
        with mock.patch.object(m, "ollama_chat", lambda *a, **k: next(giri)):
            r = m.chat("lascia questa idea")
        self.assertIn("Idea registrata", r["risposta"])
        self.assertEqual(len(m.storia_chat()), 4)

    def test_modello_senza_strumenti(self):
        chiamate = []

        def finto(modello, msg, strumenti=None, **k):
            chiamate.append(strumenti)
            if strumenti:
                raise RuntimeError("Ollama HTTP 400: does not support tools")
            return {"content": "Il nodo e' collegato."}
        with mock.patch.object(m, "ollama_chat", finto):
            r = m.chat("come va?")
        self.assertEqual(r["risposta"], "Il nodo e' collegato.")
        self.assertFalse(r["con_strumenti"])
        self.assertIsNone(chiamate[-1])



@unittest.skipIf(m is None or getattr(m, "provider", None) is None, "strumenti del nodo SIK o provider non presenti")
class ModelliInCloud(Base):
    """I-66: la chat e le proposte del nodo possono usare un modello in cloud; la nota dice con che cosa e' scritta."""

    def test_la_chiamata_va_al_provider_e_torna_nel_formato_di_ollama(self):
        viste = []

        def finta(modello, messaggi, strumenti, num_predict, temperatura, json_mode, timeout):
            viste.append((modello, strumenti, json_mode, [x["role"] for x in messaggi]))
            return {"content": 'Ecco: ```json\n{"approva": true, "motivo": "ok"}\n```', "calls": [], "stats": {}}
        with mock.patch.object(m.provider, "chat", finta):
            r = m.ollama_chat("@anthropic/claude-opus-5-6", [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}],
                              formato=m.SCHEMA_PARERE)
        self.assertEqual(json.loads(r["content"]), {"approva": True, "motivo": "ok"})
        self.assertEqual(viste[0], ("@anthropic/claude-opus-5-6", None, True, ["system", "system", "user"]))

    def test_errore_del_provider_come_errore_di_ollama(self):
        def rotta(*a, **k):
            raise m.provider.ProviderError("manca la chiave API di Anthropic")
        with mock.patch.object(m.provider, "chat", rotta):
            r = m.chat("come va il nodo?", "@anthropic/claude-opus-5-6")
        self.assertEqual(r["risposta"], "")
        self.assertIn("manca la chiave", r["errore"])

    def test_i_limiti_della_nota_dicono_il_modello_usato(self):
        fonti = {"fonti": ["https://github.com/rigeneproject/feed_rss_sik/blob/main/notes/aaaaaaaaaaaa.json"], "genitore": ""}
        locale = m.componi_nota(BOZZA, fonti, ("qwen3-coder:30b", "glm-4.7-flash:latest"))
        self.assertEqual(locale["limiti"], m.LIMITI_NOTA)
        cloud = m.componi_nota(BOZZA, fonti, ("@anthropic/claude-opus-5-6", "glm-4.7-flash:latest"))
        self.assertIn("modelli in cloud (anthropic/claude-opus-5-6)", cloud["limiti"])
        self.assertNotIn("modelli locali", cloud["limiti"])
        self.assertIn("peso epistemico basso", cloud["limiti"])
        self.assertLessEqual(len(cloud["limiti"]), 1000)

if __name__ == "__main__":
    unittest.main()

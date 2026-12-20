"""Tappa DA-12: test di accettazione del validatore. Regola: nessun successo senza prova. Scritti dal Moderatore
PRIMA del lavoro: sono la specifica. Non modificare questo file: conta la copia tenuta dal Moderatore."""
import unittest

import validatore


def dich(**kw):
    base = {"stato": "SUPERATO", "confidenza": 0.9,
            "evidenze": [{"fonte": "scheda_a", "citazione": "il valore misurato e' 12"},
                         {"fonte": "scheda_b", "citazione": "conferma: 12"}]}
    base.update(kw)
    return base


FONTI = ["scheda_a", "scheda_b"]


class TestValidatore(unittest.TestCase):
    def esito(self, d, fonti=FONTI, **kw):
        r = validatore.giudica(d, fonti, **kw)
        self.assertIsInstance(r, dict)
        self.assertIsInstance(r["motivi"], list)
        if r["esito"] == "VERIFICATO":
            self.assertEqual(r["motivi"], [])
        else:
            self.assertTrue(r["motivi"] and all(isinstance(m, str) and m.strip() for m in r["motivi"]), r)
        return r["esito"]

    def test_verificato(self):
        self.assertEqual(self.esito(dich()), "VERIFICATO")
        self.assertEqual(self.esito(dich(lacune=[])), "VERIFICATO")
        self.assertEqual(self.esito(dich(confidenza=1)), "VERIFICATO")
        self.assertEqual(self.esito(dich(confidenza=0.6)), "VERIFICATO")       # la soglia e' compresa

    def test_nessuna_fonte_richiesta(self):
        self.assertEqual(self.esito(dich(), []), "VERIFICATO")
        self.assertEqual(self.esito(dich(evidenze=[]), []), "NON_VERIFICATO")

    def test_non_chiaro_forma(self):
        for d in (None, "SUPERATO", [], dich(stato="FORSE"), dich(stato=None), dich(evidenze="scheda_a"),
                  dich(evidenze=[{"fonte": "scheda_a"}]), dich(evidenze=[{"fonte": 1, "citazione": "x"}]),
                  dich(evidenze=["scheda_a"]), dich(lacune="nessuna"), dich(lacune=[1])):
            self.assertEqual(self.esito(d), "NON_CHIARO", repr(d))

    def test_confidenza_fuori_scala(self):
        for c in (1.2, -0.1, "0.9", None, True):
            self.assertEqual(self.esito(dich(confidenza=c)), "NON_CHIARO", repr(c))
        d = dich()
        del d["confidenza"]
        self.assertEqual(self.esito(d), "NON_CHIARO")

    def test_lacuna_dichiarata_batte_la_prova(self):
        self.assertEqual(self.esito(dich(lacune=["non ho potuto leggere la scheda c"])), "LACUNA")
        self.assertEqual(self.esito(dich(lacune=["", "  "])), "VERIFICATO")    # lacune vuote non contano

    def test_fonte_richiesta_non_coperta(self):
        d = dich(evidenze=[{"fonte": "scheda_a", "citazione": "il valore misurato e' 12"}])
        r = validatore.giudica(d, ["scheda_a", "scheda_b", "scheda_c"])
        self.assertEqual(r["esito"], "LACUNA")
        testo = " ".join(r["motivi"])
        self.assertIn("scheda_b", testo)
        self.assertIn("scheda_c", testo)
        self.assertEqual(self.esito(dich(evidenze=[]), ["scheda_a"]), "LACUNA")

    def test_citazione_di_soli_spazi(self):
        d = dich(evidenze=[{"fonte": "scheda_a", "citazione": "   \n\t"}, {"fonte": "scheda_b", "citazione": "conferma: 12"}])
        self.assertEqual(self.esito(d), "LACUNA")                               # scheda_a non e' coperta
        d = dich(evidenze=[{"fonte": "scheda_a", "citazione": "  "}])
        self.assertEqual(self.esito(d, []), "NON_VERIFICATO")

    def test_spazi_attorno_al_nome_della_fonte(self):
        d = dich(evidenze=[{"fonte": " scheda_a ", "citazione": "12"}, {"fonte": "scheda_b", "citazione": "12"}])
        self.assertEqual(self.esito(d), "VERIFICATO")

    def test_confidenza_sotto_soglia(self):
        self.assertEqual(self.esito(dich(confidenza=0.59)), "NON_VERIFICATO")
        self.assertEqual(self.esito(dich(confidenza=0.59), soglia=0.5), "VERIFICATO")
        self.assertEqual(self.esito(dich(confidenza=0.9), soglia=0.95), "NON_VERIFICATO")

    def test_fallimento_provato(self):
        d = dich(stato="FALLITO", evidenze=[{"fonte": "prova", "citazione": "AssertionError: 3 != 4"}])
        self.assertEqual(self.esito(d), "FALLITO_VERIFICATO")
        self.assertEqual(self.esito(dich(stato="FALLITO", confidenza=0.1, evidenze=d["evidenze"])), "FALLITO_VERIFICATO")

    def test_fallimento_senza_prova(self):
        self.assertEqual(self.esito(dich(stato="FALLITO", evidenze=[])), "NON_VERIFICATO")
        self.assertEqual(self.esito(dich(stato="FALLITO", evidenze=[{"fonte": "prova", "citazione": " "}])), "NON_VERIFICATO")

    def test_ordine_delle_regole(self):
        # forma sbagliata batte tutto; la lacuna batte la confidenza bassa
        self.assertEqual(self.esito(dich(confidenza=2, lacune=["x"])), "NON_CHIARO")
        self.assertEqual(self.esito(dich(confidenza=0.1, lacune=["manca la scheda c"])), "LACUNA")

    def test_non_solleva_mai(self):
        for d in (object(), 3.5, {"stato": "SUPERATO"}, {}, dich(evidenze=None)):
            self.assertEqual(self.esito(d), "NON_CHIARO")

    # --- casi aggiunti il 2026-12-20 (tappa riaperta): l'ordine tra le regole 3 e 4 e gli ingressi malformati ---
    def test_fallimento_senza_prova_con_lacuna_dichiarata(self):
        # regola 3 prima della 4: un fallimento senza prova resta NON_VERIFICATO anche se l'agente dichiara lacune
        d = dich(stato="FALLITO", evidenze=[], lacune=["non ho potuto eseguire i test"])
        self.assertEqual(self.esito(d), "NON_VERIFICATO")
        self.assertEqual(self.esito(d, []), "NON_VERIFICATO")
        d = dich(stato="FALLITO", evidenze=[{"fonte": "prova", "citazione": "  "}], lacune=["manca la scheda c"])
        self.assertEqual(self.esito(d), "NON_VERIFICATO")

    def test_fallimento_provato_con_lacuna_dichiarata(self):
        # regola 2 prima della 4: un fallimento provato resta un risultato
        d = dich(stato="FALLITO", evidenze=[{"fonte": "prova", "citazione": "AssertionError: 3 != 4"}],
                 lacune=["non ho letto la scheda c"])
        self.assertEqual(self.esito(d), "FALLITO_VERIFICATO")

    def test_lacune_presente_ma_non_lista(self):
        for lacune in (None, 0, {"a": 1}, ["ok", None], [["x"]]):
            self.assertEqual(self.esito(dich(lacune=lacune)), "NON_CHIARO", repr(lacune))
            self.assertEqual(self.esito(dich(stato="FALLITO", lacune=lacune)), "NON_CHIARO", repr(lacune))

    def test_fonti_richieste_malformate(self):
        # senza sapere che cosa la prova deve coprire non si puo' dichiarare un successo: NON_CHIARO, mai un'eccezione
        for fonti in (None, "scheda_a", 3, 2.5, {"scheda_a": 1}, ["scheda_a", None], [1, 2], [["scheda_a"]]):
            self.assertEqual(self.esito(dich(), fonti), "NON_CHIARO", repr(fonti))
            self.assertEqual(self.esito(dich(stato="FALLITO"), fonti), "NON_CHIARO", repr(fonti))

    def test_spazi_attorno_al_nome_della_fonte_richiesta(self):
        self.assertEqual(self.esito(dich(), [" scheda_a ", "scheda_b\n"]), "VERIFICATO")
        r = validatore.giudica(dich(), [" scheda_c "])
        self.assertEqual(r["esito"], "LACUNA")
        self.assertIn("scheda_c", " ".join(r["motivi"]))

    def test_confidenza_non_numero(self):
        for c in (float("nan"), [0.9], {"v": 0.9}):
            self.assertEqual(self.esito(dich(confidenza=c)), "NON_CHIARO", repr(c))

    def test_lacuna_e_fonte_scoperta_insieme(self):
        d = dich(evidenze=[{"fonte": "scheda_a", "citazione": "12"}], lacune=["non ho letto la scheda b"])
        r = validatore.giudica(d, FONTI)
        self.assertEqual(r["esito"], "LACUNA")
        self.assertIn("scheda_b", " ".join(r["motivi"]))


if __name__ == "__main__":
    unittest.main()

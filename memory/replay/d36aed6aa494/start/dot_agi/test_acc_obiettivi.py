"""Tappa DA-13: test di accettazione del gestore degli obiettivi. Scritti dal Moderatore PRIMA del lavoro: sono la
specifica. Non modificare questo file: conta la copia tenuta dal Moderatore."""
import copy
import itertools
import unittest

import obiettivi as ob

STATI = ("ATTIVO", "RAGGIUNTO", "SCOMPONI", "RIPROVA", "ATTESA", "BLOCCATO", "OBSOLETO", "SOSPESO", "REVISIONE", "FERMATO")
FINALI = ("RAGGIUNTO", "OBSOLETO", "FERMATO")
NON_FINALI = tuple(s for s in STATI if s not in FINALI)
LIVELLI = ("G0", "G1", "G2", "G3", "G4")
EVENTI = ("STOP", "OBSOLETO", "NEGATO", "VERIFICATO", "FALLITO", "INCERTO", "ATTENDI", "EVENTO", "IMPEDIMENTO",
          "SBLOCCO", "SOSPENDI", "RIPRENDI", "SCOMPOSTO")
ORDINARI = tuple(e for e in EVENTI if e not in ("STOP", "OBSOLETO", "NEGATO"))
CHIAVI = {"id", "livello", "stato", "profondita", "tentativi", "passi", "negato", "motivo"}
LIM = {"max_profondita": 3, "max_tentativi": 2, "max_passi": 50}

# la tabella della regola h: (stato, evento) -> nuovo stato
TABELLA = {("ATTIVO", "VERIFICATO"): "RAGGIUNTO", ("RIPROVA", "VERIFICATO"): "RAGGIUNTO",
           ("ATTIVO", "INCERTO"): "REVISIONE", ("RIPROVA", "INCERTO"): "REVISIONE",
           ("ATTIVO", "ATTENDI"): "ATTESA", ("RIPROVA", "ATTENDI"): "ATTESA",
           ("ATTESA", "EVENTO"): "ATTIVO",
           ("ATTIVO", "IMPEDIMENTO"): "BLOCCATO", ("RIPROVA", "IMPEDIMENTO"): "BLOCCATO", ("ATTESA", "IMPEDIMENTO"): "BLOCCATO",
           ("BLOCCATO", "SBLOCCO"): "ATTIVO",
           ("ATTIVO", "SOSPENDI"): "SOSPESO", ("RIPROVA", "SOSPENDI"): "SOSPESO", ("ATTESA", "SOSPENDI"): "SOSPESO",
           ("SCOMPONI", "SOSPENDI"): "SOSPESO",
           ("SOSPESO", "RIPRENDI"): "ATTIVO", ("REVISIONE", "RIPRENDI"): "ATTIVO",
           ("SCOMPONI", "SCOMPOSTO"): "ATTESA"}


def obiettivo(stato="ATTIVO", **kw):
    o = {"id": "o1", "livello": "G2", "stato": stato, "profondita": 0, "tentativi": 0, "passi": 0, "negato": False,
         "motivo": ""}
    o.update(kw)
    return o


def limiti(**kw):
    return dict(LIM, **kw)


def segui(o, eventi, lim=LIM):
    for e in eventi:
        o = ob.transizione(o, e, lim)
    return o


class TestCostantiENuovo(unittest.TestCase):
    def test_costanti(self):
        self.assertEqual(tuple(ob.STATI), STATI)
        self.assertEqual(tuple(ob.LIVELLI), LIVELLI)
        self.assertEqual(tuple(ob.EVENTI), EVENTI)

    def test_nuovo(self):
        self.assertEqual(ob.nuovo("o1", "G2"), obiettivo())
        self.assertEqual(ob.nuovo("radice", "G0", 0), obiettivo(id="radice", livello="G0"))
        self.assertEqual(ob.nuovo("foglia", "G4", 3), obiettivo(id="foglia", livello="G4", profondita=3))

    def test_nuovo_rifiuta_argomenti_sbagliati(self):
        for args in (("", "G2"), ("   ", "G2"), (None, "G2"), (3, "G2"), ("o1", "G5"), ("o1", "g1"), ("o1", None),
                     ("o1", 2), ("o1", "G2", -1), ("o1", "G2", True), ("o1", "G2", "0"), ("o1", "G2", 1.0)):
            with self.assertRaises(ValueError, msg=repr(args)):
                ob.nuovo(*args)


class TestForma(unittest.TestCase):
    def test_obiettivo_malformato(self):
        sbagliati = [None, [], "ATTIVO", 3]
        for chiave in CHIAVI:
            o = obiettivo()
            del o[chiave]
            sbagliati.append(o)
        sbagliati += [obiettivo(id=""), obiettivo(id="  "), obiettivo(id=7), obiettivo(livello="G9"),
                      obiettivo(livello=None), obiettivo(stato="PRONTO"), obiettivo(stato="attivo"), obiettivo(stato=None),
                      obiettivo(profondita=-1), obiettivo(profondita="0"), obiettivo(tentativi=True),
                      obiettivo(tentativi=1.5), obiettivo(passi="3"), obiettivo(passi=-2), obiettivo(negato=0),
                      obiettivo(negato=None), obiettivo(negato="no"), obiettivo(motivo=None), obiettivo(motivo=3)]
        for o in sbagliati:
            with self.assertRaises(ValueError, msg=repr(o)):
                ob.transizione(o, "VERIFICATO", LIM)
            with self.assertRaises(ValueError, msg=repr(o)):
                ob.figlio(o, "o2", LIM)

    def test_evento_sconosciuto(self):
        for e in ("stop", "PRONTO", "", None, 3, ["STOP"]):
            with self.assertRaises(ValueError, msg=repr(e)):
                ob.transizione(obiettivo(), e, LIM)
            with self.assertRaises(ValueError, msg=repr(e)):
                ob.transizione(obiettivo("FERMATO"), e, LIM)          # anche se lo stato e' finale

    def test_limiti_malformati(self):
        sbagliati = [None, [], "limiti", {}]
        for chiave in LIM:
            l = limiti()
            del l[chiave]
            sbagliati.append(l)
            sbagliati += [limiti(**{chiave: v}) for v in (0, -1, True, "3", 2.5, None)]
        for l in sbagliati:
            with self.assertRaises(ValueError, msg=repr(l)):
                ob.transizione(obiettivo(), "VERIFICATO", l)
            with self.assertRaises(ValueError, msg=repr(l)):
                ob.figlio(obiettivo("SCOMPONI"), "o2", l)


class TestPurezza(unittest.TestCase):
    def test_l_obiettivo_ricevuto_non_cambia_mai(self):
        for stato, evento, negato, passi in itertools.product(STATI, EVENTI, (False, True), (0, 50)):
            o = obiettivo(stato, negato=negato, passi=passi, tentativi=1)
            prima = copy.deepcopy(o)
            r = ob.transizione(o, evento, LIM)
            caso = f"{stato} + {evento}, negato={negato}, passi={passi}"
            self.assertEqual(o, prima, caso)
            self.assertIsNot(r, o, caso)                              # sempre un nuovo dizionario
            self.assertEqual(set(r), CHIAVI, caso)
            self.assertIn(r["stato"], STATI, caso)
            self.assertEqual((r["id"], r["livello"], r["profondita"]), ("o1", "G2", 0), caso)
            if evento != "NEGATO":
                self.assertEqual(r["negato"], negato, caso)

    def test_i_limiti_ricevuti_non_cambiano(self):
        lim = limiti()
        segui(obiettivo(), ("FALLITO", "FALLITO", "SCOMPOSTO"), lim)
        self.assertEqual(lim, LIM)


class TestPrecedenze(unittest.TestCase):
    def test_stato_finale_copia_identica(self):
        for stato, evento, negato, passi in itertools.product(FINALI, EVENTI, (False, True), (0, 50)):
            o = obiettivo(stato, negato=negato, passi=passi, motivo="com'era")
            self.assertEqual(ob.transizione(o, evento, LIM), o, f"{stato} + {evento}")

    def test_lo_stop_ha_la_precedenza_su_tutto(self):
        for stato, negato, passi in itertools.product(NON_FINALI, (False, True), (0, 50, 99)):
            o = obiettivo(stato, negato=negato, passi=passi, tentativi=2)
            r = ob.transizione(o, "STOP", LIM)
            self.assertEqual(r, dict(o, stato="FERMATO", motivo="stop"), f"{stato}, negato={negato}, passi={passi}")

    def test_obsoleto(self):
        for stato, negato, passi in itertools.product(NON_FINALI, (False, True), (0, 50)):
            o = obiettivo(stato, negato=negato, passi=passi, tentativi=1)
            r = ob.transizione(o, "OBSOLETO", LIM)
            self.assertEqual(r, dict(o, stato="OBSOLETO", motivo="obsoleto"), f"{stato}, negato={negato}, passi={passi}")

    def test_negato_blocca_anche_oltre_il_limite_di_passi(self):
        for stato, passi in itertools.product(NON_FINALI, (0, 50)):
            o = obiettivo(stato, passi=passi, tentativi=1)
            r = ob.transizione(o, "NEGATO", LIM)
            self.assertEqual(r, dict(o, stato="BLOCCATO", negato=True, motivo="negato"), f"{stato}, passi={passi}")

    def test_un_diniego_e_definitivo(self):
        # dopo NEGATO nessuna sequenza di eventi riporta l'obiettivo al lavoro: si puo' solo fermare o dichiarare obsoleto
        for stato in NON_FINALI:
            negato = ob.transizione(obiettivo(stato), "NEGATO", LIM)
            for e1, e2, e3 in itertools.product(EVENTI, repeat=3):
                r = segui(negato, (e1, e2, e3))
                caso = f"{stato}: NEGATO, {e1}, {e2}, {e3}"
                self.assertIn(r["stato"], ("BLOCCATO", "FERMATO", "OBSOLETO"), caso)
                self.assertTrue(r["negato"], caso)
                if not {e1, e2, e3} & {"STOP", "OBSOLETO"}:
                    self.assertEqual(r, negato, caso)                 # copia identica

    def test_limite_di_passi(self):
        for stato, evento, passi in itertools.product(NON_FINALI, ORDINARI, (50, 51, 200)):
            o = obiettivo(stato, passi=passi, tentativi=1, motivo="prima")
            r = ob.transizione(o, evento, LIM)
            self.assertEqual(r, dict(o, stato="REVISIONE", motivo="limite di passi"), f"{stato} + {evento}, passi={passi}")
        r = ob.transizione(obiettivo(passi=49), "ATTENDI", LIM)       # sotto il limite la regola non scatta
        self.assertEqual((r["stato"], r["passi"]), ("ATTESA", 50))

    def test_un_ciclo_a_vuoto_viene_fermato(self):
        lim = limiti(max_passi=4)
        o = segui(ob.nuovo("o1", "G3"), ("ATTENDI", "EVENTO", "ATTENDI", "EVENTO"), lim)
        self.assertEqual((o["stato"], o["passi"]), ("ATTIVO", 4))
        o = ob.transizione(o, "ATTENDI", lim)
        self.assertEqual((o["stato"], o["passi"], o["motivo"]), ("REVISIONE", 4, "limite di passi"))
        self.assertEqual(ob.transizione(o, "RIPRENDI", lim), o)       # bilancio finito: riprendere non basta
        r = ob.transizione(o, "RIPRENDI", limiti(max_passi=10))       # con un limite piu' alto dato dal Moderatore si'
        self.assertEqual((r["stato"], r["passi"], r["motivo"]), ("ATTIVO", 5, "riprendi"))


class TestTabella(unittest.TestCase):
    def test_tutte_le_coppie_stato_evento(self):
        for stato, evento in itertools.product(NON_FINALI, ORDINARI):
            if evento == "FALLITO" and stato in ("ATTIVO", "RIPROVA"):
                continue                                              # regola g, provata a parte
            o = obiettivo(stato, tentativi=1, passi=7, motivo="prima")
            r = ob.transizione(o, evento, LIM)
            caso = f"{stato} + {evento}"
            if (stato, evento) in TABELLA:
                tentativi = 0 if (stato, evento) == ("REVISIONE", "RIPRENDI") else 1
                self.assertEqual(r, dict(o, stato=TABELLA[(stato, evento)], passi=8, motivo=evento.lower(),
                                         tentativi=tentativi), caso)
            else:
                self.assertEqual(r, o, caso)                          # coppia non prevista: copia identica

    def test_fallito_riprova_poi_scompone(self):
        lim = limiti(max_tentativi=3)
        o = ob.transizione(ob.nuovo("o1", "G2"), "FALLITO", lim)
        self.assertEqual(o, obiettivo("RIPROVA", tentativi=1, passi=1, motivo="fallito"))
        o = ob.transizione(o, "FALLITO", lim)
        self.assertEqual(o, obiettivo("RIPROVA", tentativi=2, passi=2, motivo="fallito"))
        o = ob.transizione(o, "FALLITO", lim)                         # 3 non e' minore di 3: tentativi finiti
        self.assertEqual(o, obiettivo("SCOMPONI", tentativi=3, passi=3, motivo="fallito"))
        self.assertEqual(ob.transizione(o, "FALLITO", lim), o)        # in SCOMPONI un fallimento non e' previsto

    def test_un_solo_tentativo(self):
        o = ob.transizione(ob.nuovo("o1", "G2"), "FALLITO", limiti(max_tentativi=1))
        self.assertEqual((o["stato"], o["tentativi"]), ("SCOMPONI", 1))

    def test_tentativi_esauriti_senza_poter_scomporre(self):
        g4 = segui(ob.nuovo("o1", "G4"), ("FALLITO", "FALLITO"))      # un G4 non si scompone
        self.assertEqual(g4, obiettivo("REVISIONE", livello="G4", tentativi=2, passi=2, motivo="tentativi esauriti"))
        fondo = ob.transizione(obiettivo("RIPROVA", profondita=3, tentativi=1), "FALLITO", LIM)   # profondita' al limite
        self.assertEqual((fondo["stato"], fondo["motivo"], fondo["tentativi"]), ("REVISIONE", "tentativi esauriti", 2))
        quasi = ob.transizione(obiettivo("RIPROVA", profondita=2, tentativi=1), "FALLITO", LIM)
        self.assertEqual((quasi["stato"], quasi["motivo"]), ("SCOMPONI", "fallito"))

    def test_solo_la_revisione_azzera_i_tentativi(self):
        r = ob.transizione(obiettivo("REVISIONE", tentativi=2, passi=3), "RIPRENDI", LIM)
        self.assertEqual((r["stato"], r["tentativi"], r["passi"]), ("ATTIVO", 0, 4))
        r = ob.transizione(obiettivo("SOSPESO", tentativi=1, passi=3), "RIPRENDI", LIM)
        self.assertEqual((r["stato"], r["tentativi"], r["passi"]), ("ATTIVO", 1, 4))

    def test_un_percorso_intero(self):
        o = segui(ob.nuovo("o1", "G2"), ("FALLITO", "FALLITO", "SCOMPOSTO", "EVENTO", "VERIFICATO"))
        self.assertEqual(o, obiettivo("RAGGIUNTO", tentativi=2, passi=5, motivo="verificato"))
        for evento in EVENTI:
            self.assertEqual(ob.transizione(o, evento, LIM), o)       # raggiunto: non si muove piu'


class TestFiglio(unittest.TestCase):
    def test_figlio(self):
        padre = obiettivo("SCOMPONI", profondita=1, tentativi=2, passi=9, motivo="fallito")
        prima = copy.deepcopy(padre)
        f = ob.figlio(padre, "o1.a", LIM)
        self.assertEqual(f, obiettivo(id="o1.a", livello="G3", profondita=2))
        self.assertEqual(padre, prima)
        self.assertEqual(ob.figlio(obiettivo("SCOMPONI", livello="G0"), "x", LIM)["livello"], "G1")
        self.assertEqual(ob.figlio(obiettivo("SCOMPONI", livello="G3", profondita=2), "x", LIM)["profondita"], 3)

    def test_figlio_rifiutato(self):
        for stato in STATI:
            if stato != "SCOMPONI":
                with self.assertRaises(ValueError, msg=stato):
                    ob.figlio(obiettivo(stato), "o1.a", LIM)
        with self.assertRaises(ValueError):
            ob.figlio(obiettivo("SCOMPONI", livello="G4"), "o1.a", LIM)             # un G4 non si scompone
        with self.assertRaises(ValueError):
            ob.figlio(obiettivo("SCOMPONI", profondita=3), "o1.a", LIM)             # 3 + 1 supera max_profondita
        for ident in ("", "  ", None, 5):
            with self.assertRaises(ValueError, msg=repr(ident)):
                ob.figlio(obiettivo("SCOMPONI"), ident, LIM)


if __name__ == "__main__":
    unittest.main()

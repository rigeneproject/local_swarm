"""Controllo indipendente del lotto L1: verifica le consegne dei sei progetti scritti da zero dallo swarm
con casi miei (non i test scritti dallo swarm) e riesegue i test di tutti e dieci i progetti.
Uso: python -I accetta_l1.py <workspace>"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

WS = Path(sys.argv[1]).resolve()
PY = sys.executable


def carica(nome):
    p = WS / nome / f"{nome}.py"
    spec = importlib.util.spec_from_file_location(f"l1_{nome}", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def solleva(exc, f, *a, **k):
    try:
        f(*a, **k)
    except exc:
        return True
    except Exception:
        return False
    return False


def cli(nome, *args, cwd=None):
    r = subprocess.run([PY, str(WS / nome / f"{nome}.py"), *args], capture_output=True, text=True,
                       timeout=20, cwd=cwd or str(WS / nome), encoding="utf-8", errors="replace")
    return r.stdout.strip(), r.returncode


def quasi(a, b, eps=1e-6):
    return abs(a - b) <= eps


def conv_temp():
    m = carica("conv_temp")
    out, code = cli("conv_temp", "100", "C", "F")
    return [
        ("c_to_f(100) == 212", lambda: quasi(m.c_to_f(100), 212.0)),
        ("f_to_c(32) == 0", lambda: quasi(m.f_to_c(32), 0.0)),
        ("c_to_k(0) == 273.15", lambda: quasi(m.c_to_k(0), 273.15)),
        ("k_to_c(273.15) == 0", lambda: quasi(m.k_to_c(273.15), 0.0)),
        ("converti C->F", lambda: quasi(m.converti(100, "C", "F"), 212.0)),
        ("converti con unita' minuscole", lambda: quasi(m.converti(100, "c", "f"), 212.0)),
        ("converti K->F", lambda: quasi(m.converti(300, "K", "F"), 80.33, 0.01)),
        ("converti F->K", lambda: quasi(m.converti(32, "F", "K"), 273.15)),
        ("converti stessa unita'", lambda: quasi(m.converti(5, "C", "C"), 5.0)),
        ("sotto zero assoluto in C: ValueError", lambda: solleva(ValueError, m.converti, -300, "C", "F")),
        ("sotto zero assoluto in K: ValueError", lambda: solleva(ValueError, m.converti, -1, "K", "C")),
        ("sotto zero assoluto in F: ValueError", lambda: solleva(ValueError, m.converti, -500, "F", "C")),
        ("zero assoluto esatto ammesso", lambda: quasi(m.converti(0, "K", "C"), -273.15)),
        ("unita' sconosciuta: ValueError", lambda: solleva(ValueError, m.converti, 1, "X", "C")),
        ("riga di comando stampa 212.0", lambda: out == "212.0" and code == 0),
    ]


def nome_di(x):
    if isinstance(x, dict):
        return x.get("nome")
    if isinstance(x, (list, tuple)):
        return x[0]
    return getattr(x, "nome", x)


def rubrica():
    m = carica("rubrica")
    tmp = Path(tempfile.mkdtemp(prefix="l1_rubrica_"))
    f = tmp / "r.json"
    r = m.Rubrica(str(f))
    r.aggiungi("Mario Rossi", "111")
    r.aggiungi("Anna Bianchi", "222")
    r.aggiungi("Luca Verdi", "333")
    nomi = lambda xs: [nome_di(x) for x in xs]
    # Nomi tutti con l'iniziale maiuscola: la consegna non dice se l'ordine alfabetico ignora le maiuscole.
    checks = [
        ("tutti() in ordine alfabetico (3 contatti)", lambda: nomi(r.tutti())
         == ["Anna Bianchi", "Luca Verdi", "Mario Rossi"]),
        ("nome gia' presente: ValueError", lambda: solleva(ValueError, r.aggiungi, "Mario Rossi", "999")),
        ("cerca senza distinguere maiuscole", lambda: nomi(r.cerca("ROSSI")) == ["Mario Rossi"]),
        ("cerca: piu' risultati in ordine", lambda: nomi(r.cerca("a"))
         == ["Anna Bianchi", "Luca Verdi", "Mario Rossi"]),
        ("cerca senza risultati: lista vuota", lambda: list(r.cerca("zzz")) == []),
        ("il file su disco e' JSON valido", lambda: json.loads(f.read_text(encoding="utf-8")) is not None),
        ("una nuova Rubrica ritrova i contatti", lambda: len(m.Rubrica(str(f)).tutti()) == 3),
        ("rimuovi presente: True", lambda: r.rimuovi("Luca Verdi") is True),
        ("rimuovi assente: False", lambda: r.rimuovi("Nessuno") is False),
        ("la rimozione resta su disco", lambda: len(m.Rubrica(str(f)).tutti()) == 2),
        ("file inesistente: rubrica vuota", lambda: list(m.Rubrica(str(tmp / "nuovo.json")).tutti()) == []),
    ]
    return checks


def csv_stat():
    m = carica("csv_stat")
    tmp = Path(tempfile.mkdtemp(prefix="l1_csv_"))
    a = tmp / "a.csv"
    a.write_text("nome,eta,punti,misto,citta\nAda,30,7.5,1,Roma\nBob,,8.25,x,Bari\nCid,41,-2,3,\nDan,20,,4,Pisa\n",
                 encoding="utf-8")
    solo = tmp / "solo.csv"
    solo.write_text("a,b,c\n", encoding="utf-8")
    res = m.statistiche(str(a))
    out, code = cli("csv_stat", str(a))
    return [
        ("solo le colonne tutte numeriche", lambda: set(res) == {"eta", "punti"}),
        ("n non conta i vuoti", lambda: res["eta"]["n"] == 3 and res["punti"]["n"] == 3),
        ("min e max", lambda: quasi(res["eta"]["min"], 20) and quasi(res["eta"]["max"], 41)
         and quasi(res["punti"]["min"], -2) and quasi(res["punti"]["max"], 8.25)),
        ("media a 2 decimali", lambda: res["eta"]["media"] == 30.33 and res["punti"]["media"] == 4.58),
        ("chiavi min, max, media, n", lambda: set(res["eta"]) == {"min", "max", "media", "n"}),
        ("sola intestazione: dizionario vuoto", lambda: m.statistiche(str(solo)) == {}),
        ("riga di comando: una riga per colonna", lambda: code == 0 and len([x for x in out.splitlines() if x.strip()]) == 2
         and "eta" in out and "punti" in out),
        ("dati.csv di esempio: 5+ righe, 1 testo e 2 numeriche", lambda: (lambda rows, st: len(rows) >= 6
         and len(st) >= 2 and len(rows[0].split(",")) > len(st))(
            (WS / "csv_stat" / "dati.csv").read_text(encoding="utf-8").strip().splitlines(),
            m.statistiche(str(WS / "csv_stat" / "dati.csv")))),
    ]


def romani():
    m = carica("romani")
    noti = {4: "IV", 9: "IX", 14: "XIV", 40: "XL", 90: "XC", 400: "CD", 1994: "MCMXCIV", 3999: "MMMCMXCIX"}
    return [
        ("casi noti in_romano", lambda: all(m.in_romano(n) == s for n, s in noti.items())),
        ("casi noti da_romano", lambda: all(m.da_romano(s) == n for n, s in noti.items())),
        ("giro completo 1..3999", lambda: all(m.da_romano(m.in_romano(n)) == n for n in range(1, 4000))),
        ("in_romano(0): ValueError", lambda: solleva(ValueError, m.in_romano, 0)),
        ("in_romano(4000): ValueError", lambda: solleva(ValueError, m.in_romano, 4000)),
        ("in_romano(-1): ValueError", lambda: solleva(ValueError, m.in_romano, -1)),
        ("in_romano(3.5): ValueError", lambda: solleva(ValueError, m.in_romano, 3.5)),
        ("in_romano('5'): ValueError", lambda: solleva(ValueError, m.in_romano, "5")),
        ("da_romano accetta le minuscole", lambda: m.da_romano("mcmxciv") == 1994),
        ("da_romano('IIII'): ValueError", lambda: solleva(ValueError, m.da_romano, "IIII")),
        ("da_romano('VX'): ValueError", lambda: solleva(ValueError, m.da_romano, "VX")),
        ("da_romano('IC'): ValueError", lambda: solleva(ValueError, m.da_romano, "IC")),
        ("da_romano(''): ValueError", lambda: solleva(ValueError, m.da_romano, "")),
        ("altre forme non canoniche (IIV, VV, MMMM, ABC): ValueError",
         lambda: all(solleva(ValueError, m.da_romano, s) for s in ("IIV", "VV", "MMMM", "ABC"))),
    ]


def cifrario():
    m = carica("cifrario")
    t = "Hello, World! xyz"
    return [
        ("cesare base", lambda: m.cesare("abc", 1) == "bcd" and m.cesare("xyz", 3) == "abc"),
        ("cesare mantiene maiuscole e punteggiatura", lambda: m.cesare("Hello, World!", 3) == "Khoor, Zruog!"),
        ("cesare chiave negativa: andata e ritorno", lambda: m.cesare(m.cesare(t, 7), -7) == t),
        ("cesare chiave > 26", lambda: m.cesare(t, 29) == m.cesare(t, 3)),
        ("cesare chiave molto negativa", lambda: m.cesare(t, -55) == m.cesare(t, 23)),
        ("cesare: lettere accentate invariate", lambda: m.cesare("perché", 1) == "qfsdié"),
        ("vigenere esempio noto", lambda: m.vigenere("ATTACKATDAWN", "LEMON") == "LXFOPVEFRNHR"),
        ("vigenere decifra", lambda: m.vigenere("LXFOPVEFRNHR", "LEMON", decifra=True) == "ATTACKATDAWN"),
        ("vigenere: i non-lettere non consumano la chiave",
         lambda: m.vigenere("attack at dawn!", "lemon") == "lxfopv ef rnhr!"),
        ("vigenere mantiene le maiuscole del testo", lambda: m.vigenere("Attack At Dawn", "LeMoN") == "Lxfopv Ef Rnhr"),
        ("vigenere andata e ritorno con punteggiatura",
         lambda: m.vigenere(m.vigenere(t, "Chiave"), "Chiave", decifra=True) == t),
        ("parola vuota: ValueError", lambda: solleva(ValueError, m.vigenere, "abc", "")),
        ("parola con cifre: ValueError", lambda: solleva(ValueError, m.vigenere, "abc", "ab1")),
        ("parola con spazio: ValueError", lambda: solleva(ValueError, m.vigenere, "abc", "a b")),
    ]


def anagrammi():
    m = carica("anagrammi")
    tmp = Path(tempfile.mkdtemp(prefix="l1_ana_"))
    f = tmp / "p.txt"
    f.write_text("Roma\namor\ncane\nacne\nsole\nmora\n", encoding="utf-8")
    out, code = cli("anagrammi", str(f))
    righe = [x for x in out.splitlines() if x.strip()]
    lista = lambda g: [list(x) for x in g]
    return [
        ("gruppi, minuscolo, ordine interno e fra gruppi",
         lambda: lista(m.gruppi(["Roma", "amor", "mora", "ramo", "cane", "acne", "sole", "Roma", "x"]))
         == [["amor", "mora", "ramo", "roma"], ["acne", "cane"]]),
        ("a parita' di numero, per prima parola", lambda: lista(m.gruppi(["tre", "ter", "ba", "ab"]))
         == [["ab", "ba"], ["ter", "tre"]]),
        ("parola ripetuta (anche con altre maiuscole) conta una volta", lambda: lista(m.gruppi(["casa", "CASA"])) == []),
        ("nessun gruppo: lista vuota", lambda: lista(m.gruppi(["uno", "due"])) == [] and lista(m.gruppi([])) == []),
        ("riga di comando: un gruppo per riga", lambda: code == 0 and len(righe) == 2
         and all(w in righe[0] for w in ("amor", "mora", "roma")) and all(w in righe[1] for w in ("acne", "cane"))),
        ("parole.txt di prova presente", lambda: (WS / "anagrammi" / "parole.txt").is_file()),
    ]


def test_del_progetto(nome):
    r = subprocess.run([PY, "-m", "unittest", "discover", "-s", ".", "-t", "."], capture_output=True, text=True,
                       timeout=120, cwd=str(WS / nome), encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    m = re.search(r"Ran (\d+) tests?", out)
    f = re.search(r"failures=(\d+)", out)
    e = re.search(r"errors=(\d+)", out)
    return {"eseguiti": int(m.group(1)) if m else 0, "falliti": int(f.group(1)) if f else 0,
            "errori": int(e.group(1)) if e else 0, "codice": r.returncode}


def main():
    esiti = {}
    for fn in (anagrammi, cifrario, conv_temp, csv_stat, romani, rubrica):
        nome = fn.__name__
        try:
            checks = fn()
        except Exception as ex:  # il modulo non si carica o la preparazione fallisce
            esiti[nome] = {"ok": 0, "tot": None, "falliti": [f"preparazione: {type(ex).__name__}: {ex}"]}
            continue
        falliti = []
        for titolo, c in checks:
            try:
                if not c():
                    falliti.append(titolo)
            except Exception as ex:
                falliti.append(f"{titolo} [{type(ex).__name__}: {str(ex)[:80]}]")
        esiti[nome] = {"ok": len(checks) - len(falliti), "tot": len(checks), "falliti": falliti}
    print("Consegne dei progetti da zero, casi miei:")
    for n, e in esiti.items():
        print(f"  {n:10s} {e['ok']}/{e['tot']}" + ("" if not e["falliti"] else "  NON superati: " + "; ".join(e["falliti"])))
    print("\nTest presenti nella cartella di ogni progetto (unittest discover):")
    tests = {}
    for d in sorted(p.name for p in WS.iterdir() if p.is_dir() and (p / "COMPITO.md").is_file()):
        tests[d] = test_del_progetto(d)
        t = tests[d]
        print(f"  {d:10s} eseguiti {t['eseguiti']:2d}, falliti {t['falliti']}, errori {t['errori']}, exit {t['codice']}")
    out = Path(__file__).resolve().parent / "results" / "lotto_l1_accettazione.json"
    out.write_text(json.dumps({"consegne": esiti, "test": tests}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

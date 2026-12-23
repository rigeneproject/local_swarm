"""Compiti verificabili: 16 famiglie di piccole funzioni Python, ognuna con 9 varianti.

Ogni variante ha un testo, 4 casi visibili (l'agente li usa per correggersi) e 24 casi nascosti (il giudizio).
I casi nascono dalla soluzione di riferimento, quindi il voto non dipende da un modello.
Insiemi separati per variante: 0-3 esperienza, 4-5 sentinelle, 6-8 prova finale."""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, replace

INSIEMI = {"esperienza": range(0, 4), "sentinelle": range(4, 6), "prova": range(6, 9)}
VISIBILI, NASCOSTI = 4, 24


@dataclass(frozen=True)
class Compito:
    id: str
    famiglia: str
    insieme: str
    testo: str
    visibili: tuple
    nascosti: tuple

    @property
    def impronta(self) -> str:
        return hashlib.sha256((self.testo + repr(self.visibili)).encode()).hexdigest()[:16]


def _parola(r, a=1, b=8, alf="abcde"):
    return "".join(r.choice(alf) for _ in range(r.randint(a, b)))


def corse(v):
    k, prima, sep = 2 + v % 3, v % 2 == 0, ["", "*", ":", "", "x", "-", ".", "+", "="][v]

    def f(s):
        out, i = "", 0
        while i < len(s):
            j = i
            while j < len(s) and s[j] == s[i]:
                j += 1
            n = j - i
            out += s[i] * n if n < k else (f"{n}{sep}{s[i]}" if prima else f"{s[i]}{sep}{n}")
            i = j
        return out
    forma = f"numero, poi '{sep}', poi carattere" if prima else f"carattere, poi '{sep}', poi numero"
    if not sep:
        forma = "numero seguito dal carattere" if prima else "carattere seguito dal numero"
    return (f"f(s): comprime le sequenze di caratteri uguali consecutivi della stringa s. Una sequenza lunga almeno {k} "
            f"diventa: {forma}. Le sequenze piu' corte di {k} restano scritte per intero."), f, \
        lambda r: ("".join(r.choice("abc") * r.randint(1, 6) for _ in range(r.randint(0, 5))),)


def multiplo(v):
    m, modo = [5, 10, 4, 6, 8, 3, 12, 7, 20][v], v % 3

    def f(n):
        q, r = divmod(n, m)
        if 2 * r > m or (2 * r == m and (modo == 0 or (modo == 1 and q % 2 == 1) or (modo == 2 and n < 0))):
            q += 1
        return q * m
    pari = ["verso l'alto (verso piu' infinito)", "verso il multiplo q*m con q pari", "verso lo zero"][modo]
    return (f"f(n): arrotonda l'intero n (anche negativo) al multiplo di {m} piu' vicino. Se n e' esattamente a meta' tra "
            f"due multipli, arrotonda {pari}. Restituisce un intero."), f, \
        lambda r: (r.choice([r.randint(-60, 60), m * r.randint(-6, 6) + m // 2]),)


def intervalli(v):
    g, tot = v, v % 2 == 1

    def f(xs):
        out = []
        for a, b in sorted((min(p), max(p)) for p in xs):
            if out and a - out[-1][1] <= g:
                out[-1][1] = max(out[-1][1], b)
            else:
                out.append([a, b])
        return sum(b - a for a, b in out) if tot else out
    fine = "Restituisce la somma delle lunghezze (b - a) degli intervalli uniti." if tot else \
        "Restituisce la lista di liste [a, b] uniti, in ordine crescente."
    return (f"f(xs): xs e' una lista di coppie di interi; gli estremi di una coppia possono essere in ordine inverso e vanno "
            f"prima ordinati. Unisce gli intervalli che si toccano, si sovrappongono o distano al massimo {g}. {fine}"), f, \
        lambda r: ([[r.randint(0, 30), r.randint(0, 30)] for _ in range(r.randint(0, 5))],)


def cesare(v):
    p, passo, giu = 1 + v, 1 + v % 3, v % 2 == 1

    def f(s):
        out, k = "", p
        for c in s:
            if "a" <= c <= "z":
                out += chr((ord(c) - 97 + (-k if giu else k)) % 26 + 97)
                k += passo
            else:
                out += c
        return out
    return (f"f(s): cifra la stringa s. La prima lettera minuscola a-z si sposta di {p} posti {'indietro' if giu else 'avanti'} "
            f"nell'alfabeto (circolare); a ogni lettera cifrata lo spostamento aumenta di {passo}. Gli altri caratteri restano "
            f"uguali e non fanno aumentare lo spostamento."), f, \
        lambda r: (_parola(r, 0, 12, "abcxyz mn-Q"),)


def controllo(v):
    pesi, m = [[3, 1], [2, 1], [1, 2, 3], [7, 3, 1], [5, 2], [4, 3, 2], [9, 1], [2, 3, 5], [6, 1, 2]][v], [10, 11, 7, 10, 9, 11, 13, 8, 10][v]
    destra = v % 2 == 1

    def f(s):
        d = [int(c) for c in s if c.isdigit()]
        if destra:
            d.reverse()
        r = sum(x * pesi[i % len(pesi)] for i, x in enumerate(d)) % m
        return "X" if (m - r) % m == 10 else str((m - r) % m)
    return (f"f(s): calcola la cifra di controllo di s. Considera solo le cifre, da {'destra a sinistra' if destra else 'sinistra a destra'}, "
            f"e moltiplicale per i pesi {pesi} ripetuti in ciclo. Sia r la somma modulo {m}: il risultato e' ({m} - r) modulo {m}, "
            f"come stringa; se vale 10 restituisce 'X'."), f, \
        lambda r: (_parola(r, 1, 9, "0123456789-"),)


def orario(v):
    dodici, passo = v % 2 == 1, [15, 7, 90, 45, 100, 25, 50, 35, 75][v]

    def f(o, n):
        h, m = map(int, o.split(":"))
        t = h * 60 + m + n * passo
        g, t = divmod(t, 1440)
        h, m = divmod(t, 60)
        s = f"{(h % 12) or 12}:{m:02d}{'pm' if h >= 12 else 'am'}" if dodici else f"{h:02d}:{m:02d}"
        return s if g == 0 else f"{s} ({g:+d}g)"
    forma = "nel formato a 12 ore senza zero iniziale, come '1:05pm' o '12:00am'" if dodici else "nel formato 'HH:MM'"
    return (f"f(o, n): o e' un orario 'HH:MM' a 24 ore, n un intero anche negativo. Aggiunge n periodi di {passo} minuti e "
            f"restituisce l'orario {forma}. Se il giorno cambia aggiunge uno spazio e lo scarto di giorni con segno, "
            f"come ' (+1g)' o ' (-2g)'."), f, \
        lambda r: (f"{r.randint(0, 23):02d}:{r.randint(0, 59):02d}", r.randint(-30, 30))


def parentesi(v):
    coppie = [("()", "[]"), ("()", "{}"), ("[]", "<>"), ("()", "[]", "{}"), ("{}", "<>"), ("()", "<>"), ("[]", "{}"),
              ("()", "[]", "<>"), ("()", "{}", "<>")][v]
    prof = v % 2 == 0

    def f(s):
        ap, ch, pila, mx = {c[0]: c[1] for c in coppie}, {c[1] for c in coppie}, [], 0
        for i, c in enumerate(s):
            if c in ap:
                pila.append((ap[c], i))
                mx = max(mx, len(pila))
            elif c in ch:
                if not pila or pila[-1][0] != c:
                    return -1 - i
                pila.pop()
        if pila:
            return -1 - pila[0][1]
        return mx if prof else sum(1 for c in s if c in ap)
    ok = "la profondita' massima di annidamento" if prof else "il numero di coppie"
    alf = "".join(coppie) + "a"
    return (f"f(s): controlla le parentesi {' '.join(coppie)} in s; ogni altro carattere si ignora. Se sono bilanciate e annidate "
            f"bene restituisce {ok} (0 se non ce ne sono). Alla prima chiusura sbagliata in posizione i (da 0) restituisce -1 - i. "
            f"Se alla fine resta qualcosa di aperto restituisce -1 - p, con p posizione della prima parentesi rimasta aperta."), f, \
        lambda r: (_annida(r, coppie, 3) if r.random() < 0.6 else _parola(r, 0, 7, alf),)


def _annida(r, coppie, n):
    if n == 0 or r.random() < 0.15:
        return r.choice(["", "a"])
    c = r.choice(coppie)
    return c[0] + _annida(r, coppie, n - 1) + c[1] + (_annida(r, coppie, n - 1) if r.random() < 0.5 else "")


def matrice(v):
    modo = v % 3
    inv = v // 3

    def f(m):
        if not m or not m[0]:
            return []
        R, C = len(m), len(m[0])
        if modo == 0:
            out = [x for j in range(C) for x in ([m[i][j] for i in range(R)][::-1 if j % 2 else 1])]
        elif modo == 1:
            out = [m[i][d - i] for d in range(R + C - 1) for i in range(R) if 0 <= d - i < C]
        else:
            out, a = [], [list(x) for x in m]
            while a:
                out += a.pop(0)
                a = [list(x) for x in zip(*a)][::-1]
        return out if inv == 0 else out[::-1] if inv == 1 else out[::2]
    t = ["percorre la matrice per colonne da sinistra: colonne di indice pari dall'alto in basso, dispari dal basso in alto",
         "percorre le antidiagonali (celle con i + j costante) da i + j = 0 in su, ognuna con la riga i crescente",
         "percorre la matrice a spirale in senso orario partendo dall'angolo in alto a sinistra"][modo]
    u = ["Restituisce la lista dei valori.", "Restituisce la lista dei valori in ordine inverso rispetto al percorso.",
         "Restituisce solo i valori in posizione pari del percorso (0, 2, 4...)."][inv]
    return f"f(m): m e' una lista di righe di uguale lunghezza (puo' essere vuota); {t}. {u}", f, \
        lambda r: (lambda R, C: ([[r.randint(0, 9) for _ in range(C)] for _ in range(R)],))(r.randint(0, 4), r.randint(1, 4))


def parole(v):
    k, mn, z = 1 + v % 3, 1 + v % 4, v % 2 == 1

    def f(t):
        c = {}
        for p in "".join(x if x.isalpha() else " " for x in t.lower()).split():
            if len(p) >= mn:
                c[p] = c.get(p, 0) + 1
        o = sorted(c.items(), key=lambda q: q[0], reverse=z)
        o.sort(key=lambda q: (-q[1], -len(q[0])))
        return [f"{p}={n}" for p, n in o[:k]]
    return (f"f(t): conta le parole di t senza distinguere maiuscole e minuscole; ogni carattere non alfabetico separa le parole. "
            f"Ignora le parole con meno di {mn} lettere. Restituisce le prime {k} come lista di stringhe 'parola=conteggio' (parola in minuscolo), "
            f"ordinate per conteggio decrescente, poi lunghezza decrescente, poi ordine alfabetico {'inverso' if z else 'normale'}."), f, \
        lambda r: ("".join(r.choice(["ab", "Ab", "cde", "CDE", "b", "abcd", "dcba", "xy"]) + r.choice([" ", ", ", "-", "1"]) for _ in range(r.randint(0, 12))),)


def base(v):
    alf, gr = ["01", "abc", "0123", "ZYXWV", "012345", "abcdefg", "01234567", "ABCDEFGHI", "xyz"][v], 2 + v % 3

    def f(n):
        a, s = abs(n), ""
        while a or not s:
            a, r = divmod(a, len(alf))
            s = alf[r] + s
        p = []
        while s:
            p.insert(0, s[-gr:])
            s = s[:-gr]
        return ("~" if n < 0 else "") + "_".join(p)
    return (f"f(n): scrive l'intero n in base {len(alf)} usando come cifre, da 0 in su, i caratteri di '{alf}'. Raggruppa le cifre a "
            f"{gr} a {gr} da destra separandole con '_'. Se n e' negativo mette '~' davanti. Lo zero e' una sola cifra."), f, \
        lambda r: (r.choice([0, r.randint(-9, 9), r.randint(-5000, 5000)]),)


def versioni(v):
    fasi = [["alfa", "beta", "rc"], ["dev", "pre"], ["a", "b", "c"], ["bozza", "prova"], ["rc", "beta"], ["m", "rc"], ["beta", "alfa"],
            ["snap", "rc", "gold"], ["x", "y"]][v]
    mn = v % 2 == 1

    def chiave(s):
        n, _, f_ = s.partition("-")
        num = [int(x) for x in n.split(".")]
        while num and num[-1] == 0:
            num.pop()
        return num, fasi.index(f_) if f_ else len(fasi)

    def f(xs):
        if not xs:
            return ""
        best = xs[0]
        for x in xs[1:]:
            if (chiave(x) < chiave(best)) if mn else (chiave(x) > chiave(best)):
                best = x
        return best
    return (f"f(xs): xs e' una lista di versioni come '1.10.2' o '1.2-{fasi[0]}'. I numeri si confrontano come interi, gli zeri finali non "
            f"contano (1.0 = 1). A parita' di numeri le fasi crescono in quest'ordine: {' < '.join(fasi)} < nessuna fase. Restituisce la versione "
            f"piu' {'vecchia' if mn else 'recente'}, scritta come nella lista; a parita' la prima; '' se la lista e' vuota."), f, \
        lambda r: ([".".join(str(r.choice([0, 1, 2, 10])) for _ in range(r.randint(1, 3))) + r.choice(["", "-" + r.choice(fasi)]) for _ in range(r.randint(0, 5))],)


def espressione(v):
    prec = [{"+": 1, "*": 1, "-": 1}, {"+": 2, "*": 1, "-": 2}, {"+": 1, "*": 2, "-": 3}][v % 3]
    destra = v // 3 == 1
    mod = [0, 0, 97][v // 3]

    def f(e):
        t = e.split()
        val, op = [int(x) for x in t[::2]], t[1::2]
        for liv in (3, 2, 1):
            while True:
                idx = [i for i, o in enumerate(op) if prec[o] == liv]
                if not idx:
                    break
                i = idx[-1] if destra else idx[0]
                a, b, o = val[i], val[i + 1], op[i]
                val[i:i + 2] = [a + b if o == "+" else a - b if o == "-" else a * b]
                del op[i]
        return val[0] % mod if mod else val[0]
    p = ["tutti gli operatori hanno la stessa precedenza", "+ e - hanno la stessa precedenza e si calcolano PRIMA di *",
         "- si calcola per primo, poi *, poi +"][v % 3]
    return (f"f(e): calcola un'espressione con interi non negativi e operatori + - * separati da spazi, con regole insolite: {p}. "
            f"A parita' di precedenza si procede da {'destra a sinistra' if destra else 'sinistra a destra'}."
            + (f" Il risultato finale va ridotto modulo {mod} (0-{mod - 1})." if mod else " Restituisce un intero.")), f, \
        lambda r: (" ".join(str(r.randint(0, 9)) if i % 2 == 0 else r.choice("+-*") for i in range(2 * r.randint(0, 4) + 1)),)


def automa(v):
    err = [-1, 0, -99, -5, 999, 0, -7, -1, 404][v]
    extra = v % 3

    def f(prog):
        p = []
        for c in prog.split():
            if c.lstrip("-").isdigit():
                p.append(int(c))
            elif c == "DUP" and p:
                p.append(p[-1])
            elif c == "POP" and p:
                p.pop()
            elif c in ("ADD", "SUB", "EXT") and len(p) >= 2:
                b, a = p.pop(), p.pop()
                p += [a + b] if c == "ADD" else [a - b] if c == "SUB" else [[b, a], [max(a, b)], [a, b, a]][extra]
            else:
                return err
        return p[-1] if p else err
    ex = ["scambia i due valori in cima", "toglie i due valori in cima e mette il maggiore",
          "copia in cima il secondo valore dall'alto"][extra]
    return (f"f(prog): esegue un programma per una macchina a pila; le istruzioni sono separate da spazi. Un intero si mette sulla pila; DUP "
            f"duplica la cima; POP toglie la cima; ADD e SUB tolgono b (cima) e a (sotto) e mettono a+b o a-b; EXT {ex}. Se mancano valori "
            f"per un'istruzione, o la pila e' vuota alla fine, restituisce {err}. Altrimenti restituisce la cima."), f, \
        lambda r: (" ".join(r.choice(["DUP", "POP", "ADD", "SUB", "EXT"]) if r.random() < 0.45 and i > 1 else str(r.randint(-9, 9)) for i in range(r.randint(0, 9))),)


def calendario(v):
    gm, ma, sett = [30, 28, 25, 36, 20, 40, 31, 27, 33][v], [12, 13, 10, 10, 8, 9, 11, 14, 6][v], 5 + v % 4

    def f(n):
        a, g = divmod(n, gm * ma)
        m, g = divmod(g, gm)
        return f"{g + 1}/{m + 1}/{a + 1} {n % sett + 1}"
    return (f"f(n): in un calendario immaginario ogni anno ha {ma} mesi di {gm} giorni e la settimana ha {sett} giorni. Il giorno numero 0 e' "
            f"l'1/1/1, primo giorno della settimana. Per n >= 0 restituisce 'giorno/mese/anno s', con s giorno della settimana da 1 a {sett}, "
            f"senza zeri iniziali."), f, lambda r: (r.choice([r.randint(0, 40), r.randint(0, 3000)]),)


def finestra(v):
    w, modo, bordo = 2 + v % 3, v % 3, v // 3

    def f(xs):
        out = []
        for i in range(len(xs)):
            if bordo == 0 and i + 1 < w:
                continue
            q = xs[max(0, i + 1 - w):i + 1]
            if bordo == 2 and len(q) < w:
                q = [0] * (w - len(q)) + q
            out.append(max(q) - min(q) if modo == 0 else sum(q) // len(q) if modo == 1 else sorted(q)[(len(q) - 1) // 2])
        return out
    c = ["la differenza tra massimo e minimo", "la media con divisione intera // di Python", "la mediana bassa (elemento di indice (k-1)//2 dei k valori ordinati)"][modo]
    b = ["Si parte dalla prima posizione in cui la finestra e' completa.", "All'inizio la finestra contiene solo gli elementi disponibili.",
         "All'inizio gli elementi mancanti valgono 0."][bordo]
    return f"f(xs): per ogni posizione della lista di interi xs calcola {c} della finestra formata dall'elemento e dai {w - 1} precedenti. {b} Restituisce la lista.", f, \
        lambda r: ([r.randint(-9, 9) for _ in range(r.randint(0, 7))],)


def campi(v):
    s, q = [";", ",", "|", ";", ",", "|", "/", ":", "#"][v], ["'", '"', "'", '"', "`", "`", "'", '"', "'"][v]
    vuoti = v % 2 == 1

    def f(r_):
        out, cur, dentro, i = [], "", False, 0
        while i < len(r_):
            c = r_[i]
            if dentro and c == q and r_[i + 1:i + 2] == q:
                cur += q
                i += 1
            elif c == q:
                dentro = not dentro
            elif c == s and not dentro:
                out.append(cur)
                cur = ""
            else:
                cur += c
            i += 1
        out.append(cur)
        return [x for x in out if x] if vuoti else out
    return (f"f(r): divide la riga r in campi separati da {s!r}. Il carattere {q!r} apre e chiude un tratto protetto e non compare nel risultato; "
            f"dentro il tratto il separatore e' testo normale e due {q!r} di fila valgono un solo {q!r} letterale. Un tratto non chiuso arriva a fine riga. "
            + ("I campi vuoti si scartano." if vuoti else "I campi vuoti si conservano (la riga vuota da' ['']).")), f, \
        lambda r: (_parola(r, 0, 10, "ab " + s + q + s),)


FAMIGLIE = {f.__name__: f for f in (corse, multiplo, intervalli, cesare, controllo, orario, parentesi, matrice, parole, base,
                                    versioni, espressione, automa, calendario, finestra, campi)}


def crea(famiglia: str, v: int) -> Compito:
    testo, rif, gen = FAMIGLIE[famiglia](v)
    r = random.Random(f"{famiglia}/{v}")
    casi, visti = [], set()
    for _ in range(4000):
        a = gen(r)
        if repr(a) not in visti:
            visti.add(repr(a))
            casi.append((a, rif(*a)))
        if len(casi) == VISIBILI + NASCOSTI:
            break
    if len(casi) < VISIBILI + 8:
        raise ValueError(f"pochi casi per {famiglia}/{v}")
    casi_vis = sorted(casi[:12], key=lambda c: -len(repr(c)))[:VISIBILI]     # visibili: i piu' ricchi fra i primi 12
    nasc = [c for c in casi if c not in casi_vis]
    ins = next(n for n, vs in INSIEMI.items() if v in vs)
    return Compito(f"{famiglia}-{v}", famiglia, ins, testo, tuple(casi_vis), tuple(nasc))


def insieme(nome: str, volte: int = 1) -> list[Compito]:
    """I compiti di un insieme, alternando le famiglie (ordine fisso). Con volte > 1 ogni compito si ripete
    (id 'x', 'x#2', 'x#3'): anche a temperatura 0 il lavoro in parallelo cambia le risposte da una corsa all'altra."""
    uno = [crea(f, v) for v in INSIEMI[nome] for f in FAMIGLIE]
    return [c if k == 0 else replace(c, id=f"{c.id}#{k + 1}") for k in range(volte) for c in uno]

#!/usr/bin/env python3
"""Controllo di pubblicazione (FA-13).

Il repository e' pubblico. Questo controllo guarda cio' che sta per entrarci e si ferma, prima che esca dal PC,
quando trova:

  credenziale   forme di token e di chiavi, o una password dentro un indirizzo web
  posta         indirizzi di posta elettronica che non sono di esempio
  percorso      cartelle dell'utente di un PC che stanno fuori dal progetto
  lettura       chiamate degli agenti a file fuori dal progetto, nei registri degli eventi
  account       identificativi di account lasciati dai quaderni Colab
  autore        indirizzo dell'autore di un commit diverso da quelli ammessi

Guarda solo cio' che e' nuovo: un valore che c'era gia' nella versione precedente dello stesso file non ferma
nulla. I dati finti o voluti si dichiarano, con il motivo, in pubblicazione/eccezioni.json.

Uso:
  python pubblicazione/controllo.py --stage           cio' che e' pronto per il commit (.githooks/pre-commit)
  python pubblicazione/controllo.py --push            i commit che stanno per essere inviati (.githooks/pre-push)
  python pubblicazione/controllo.py --commit <rev>    un commit rispetto al precedente
  python pubblicazione/controllo.py --tutto           tutti i file dell'ultimo commit, per un controllo periodico

  --chiaro    mostra i valori per intero. L'uscita allora contiene i dati trovati: non va pubblicata.
  --radice    cartella del repository (predefinita: quella corrente)

Esce con 0 se non c'e' nulla da fermare, 1 se ha trovato qualcosa, 2 se non e' riuscito a controllare.
Sola lettura: non modifica file, indice ne' configurazione. Usa solo la libreria standard.

Limiti: cerca per forma. Non riconosce un fatto personale scritto a parole, ne' il contenuto di immagini, PDF e
altri file binari, che segnala soltanto. Chi fa il commit puo' saltare il controllo con un'opzione di git: per
questo lo stesso controllo gira di nuovo al momento dell'invio.
"""
from __future__ import annotations

import argparse
import ast
import bisect
import fnmatch
import io
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict, namedtuple

BLOCCA = ("credenziale", "posta", "percorso", "lettura", "account", "autore", "errore")
AVVISA = ("rete", "assegnazione", "binario")
FILE_ECCEZIONI = "pubblicazione/eccezioni.json"
DEL_CONTROLLO = ("pubblicazione/", ".githooks/")
AUTORI_AMMESSI = ("*@users.noreply.github.com",)
MESSAGGIO = "messaggio del commit"
AUTORE = "autore del commit"

Riscontro = namedtuple("Riscontro", "regola valore file riga commit", defaults=("",))


class Errore(Exception):
    """Il controllo non e' riuscito a controllare: il commit resta fermo."""


# ----------------------------------------------------------------------------------------------- forme cercate

CREDENZIALI = [(nome, re.compile(forma)) for nome, forma in (
    ("token GitHub", r"(?<![A-Za-z0-9_])(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    ("chiave sk-", r"(?<![A-Za-z0-9_-])sk-[A-Za-z0-9_-]{20,}"),
    ("chiave AWS", r"(?<![A-Z0-9])A[KS]IA[0-9A-Z]{16}(?![0-9A-Z])"),
    ("chiave Google", r"(?<![A-Za-z0-9_-])AIza[0-9A-Za-z_-]{35}(?![0-9A-Za-z_-])"),
    ("token Slack", r"(?<![A-Za-z0-9])xox[abeoprs]-[A-Za-z0-9-]{10,}"),
    ("token Hugging Face", r"(?<![A-Za-z0-9_])hf_[A-Za-z0-9]{30,}"),
    ("token JWT", r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    ("chiave privata", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY"),
    ("password in un indirizzo web",
     r"(?<![A-Za-z0-9])[a-z][a-z0-9+.-]{1,15}://[^\s/:@'\"<>]{1,64}:[^\s/@'\"<>]{1,128}@[A-Za-z0-9.-]+"),
)]
POSTA = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@((?:[A-Za-z0-9-]{1,63}\.){1,8}"
                   r"[A-Za-z]{2,24})(?![A-Za-z0-9-])")
# Un indirizzo vero finisce con un dominio di primo livello esistente: cosi' «matrice@vettore.T» resta codice.
DOMINI = frozenset(
    "com org net edu gov mil int info biz name pro it eu de fr es uk us ch at be nl se no dk fi pl pt gr ie ru cn jp "
    "kr in br ca au nz mx ar io ai dev app me co tv cc ly sh xyz online site tech cloud email".split())
RISERVATI = ("example.com", "example.org", "example.net")      # RFC 2606: non appartengono a nessuno
FINALI_RISERVATI = (".example", ".test", ".invalid", ".localhost", ".users.noreply.github.com")
UTENTE = re.compile(r"""(?ix)
    (?<![a-z0-9])
    (?: ([a-z]):[\\/]+ | /(?:mnt/)?([a-z])/+ )           # C:\ , oppure /c/ e /mnt/c/
    users [\\/]+ ([^\\/\s"'<>|:*?`]{1,64})               # nome dell'account
    ( (?: [\\/]+ [^\\/\s"'<>|:*?`,;)\]}]+ )* )           # il resto del percorso
""")
ACCOUNT = re.compile(r"\"userId\"\s*:\s*\"?(\d{12,})")
RETE = re.compile(r"(?<![0-9.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?![0-9.])")
ASSEGNAZIONE = re.compile(r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token)\b"
                          r"\s*[:=]\s*['\"][^'\"\s]{8,}['\"]")
COPPIA = re.compile(r"\s*(\w+)\s*=\s*('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")\s*,?")
REGISTRO_EVENTI = re.compile(r"(?:^|/)events_[^/]*\.jsonl$")
CON_BARRE_DOPPIE = (".json", ".jsonl", ".ipynb")
BINARI = (b"%PDF-", b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"\x1f\x8b", b"7z\xbc\xaf", b"Rar!")


def normale(percorso: str) -> str:
    """Un percorso in minuscolo, con le barre dritte e senza barra finale."""
    n = re.sub(r"[\\/]+", "/", percorso.strip()).lower()
    m = re.match(r"^/(?:mnt/)?([a-z])(/.*)?$", n)          # forma di Git Bash e di WSL
    if m:
        n = f"{m.group(1)}:{m.group(2) or '/'}"
    return n.rstrip("/") if len(n) > 3 else n


class Contesto:
    """Cio' che serve per giudicare un percorso: dove sta il progetto e quali file ne fanno parte."""

    def __init__(self, radici=(), tracciati=None):
        self.radici = tuple(dict.fromkeys(normale(r) for r in radici if r))
        self._tracciati = tracciati
        self._insieme = None

    def tracciato(self, relativo: str) -> bool:
        """Vero se il percorso, relativo al progetto, e' un file pubblicato o una cartella che ne contiene."""
        if self._insieme is None:
            nomi = self._tracciati() if callable(self._tracciati) else self._tracciati
            if nomi is None:
                return True
            insieme = set()
            for nome in nomi:
                parti = nome.lower().split("/")
                insieme.update("/".join(parti[:i]) for i in range(1, len(parti) + 1))
            self._insieme = insieme
        return relativo in self._insieme

    def nel_progetto(self, pieno: str) -> bool:
        return any(pieno == r or pieno.startswith(r + "/") for r in self.radici)


def _credenziali(testo):
    for nome, forma in CREDENZIALI:
        for m in forma.finditer(testo):
            valore = m.group(0)
            if nome == "chiave sk-" and not (re.search(r"\d", valore) and re.search(r"[A-Z]", valore)
                                             and re.search(r"[a-z]", valore[3:])):
                continue                                   # «sk-qualcosa-di-leggibile» e' un nome, non una chiave
            yield "credenziale", valore, m.start()


def _posta(testo):
    if "@" not in testo:
        return
    for m in POSTA.finditer(testo):
        etichette = m.group(1).lower().split(".")
        fine = next((i for i in range(len(etichette), 1, -1) if etichette[i - 1] in DOMINI), 0)
        if not fine:
            continue
        dominio = ".".join(etichette[:fine])
        if dominio in RISERVATI or any(("." + dominio).endswith(f) for f in FINALI_RISERVATI + tuple(
                "." + r for r in RISERVATI)):
            continue
        yield "posta", m.group(0)[:m.start(1) - m.start()].lower() + dominio, m.start()


def _percorsi(testo, ctx):
    for m in UTENTE.finditer(testo):
        resto = "/".join(p for p in re.split(r"[\\/]+", m.group(4)) if p).lower().rstrip(".")
        if not resto or resto.startswith(".."):
            continue                # la sola cartella dell'utente, o un percorso che PowerShell ha accorciato
                                    # con i puntini in un messaggio di errore: il percorso intero sta li' accanto
        pieno = f"{(m.group(1) or m.group(2)).lower()}:/users/{m.group(3).lower()}/{resto}"
        if ctx.nel_progetto(pieno) or any(r.startswith(pieno) for r in ctx.radici):
            continue                                       # dentro il progetto, o un suo antenato o pezzo
        yield "percorso", resto[:200], m.start()


def _argomenti(args):
    """I valori di «path» e «cwd» di una chiamata a strumento, comunque sia scritta."""
    if isinstance(args, dict):
        return [str(args[k]) for k in ("path", "cwd") if isinstance(args.get(k), str)]
    if not isinstance(args, str):
        return []
    valori, pos = [], 0
    while True:
        m = COPPIA.match(args, pos)
        if not m:
            return valori
        pos = m.end()
        if m.group(1) in ("path", "cwd"):
            try:
                valori.append(str(ast.literal_eval(m.group(2))))
            except (ValueError, SyntaxError):
                valori.append(m.group(2)[1:-1])


def fuori_dal_progetto(valore: str, ctx) -> str | None:
    """Il percorso intero, se una chiamata con questo valore esce dal progetto pubblicato; altrimenti None."""
    if not ctx.radici:
        return None
    grezzo = re.sub(r"[\\/]+", "/", valore.strip())
    if not grezzo:
        return None
    if grezzo.startswith("~"):
        return grezzo.lower()
    if re.match(r"^[A-Za-z]:", grezzo) or grezzo.startswith("/"):
        pieno = normale(grezzo)
    else:
        pieno = posixpath.normpath(f"{ctx.radici[0]}/workspace/{grezzo.lower()}")
    for radice in ctx.radici:
        if pieno == radice:
            return None
        if pieno.startswith(radice + "/"):
            relativo = pieno[len(radice) + 1:]
            if relativo == "workspace" or relativo.startswith("workspace/") or ctx.tracciato(relativo):
                return None
            return pieno                                   # nel progetto ma non pubblicato: riservato, .git, .venv
    return pieno


def _letture(testo, ctx):
    pos = 0
    for riga in testo.splitlines(keepends=True):
        inizio, pos = pos, pos + len(riga)
        if '"tool"' not in riga:
            continue
        try:
            evento = json.loads(riga)
        except ValueError:
            continue
        if not isinstance(evento, dict) or evento.get("ev") != "tool":
            continue
        strumento = str(evento.get("tool") or evento.get("name") or "?")
        for valore in _argomenti(evento.get("args")):
            fuori = fuori_dal_progetto(valore, ctx)
            if fuori:
                yield "lettura", f"{strumento} {fuori}"[:240], inizio


def _righe(testo: str):
    """Una funzione che dice a che riga sta una posizione; l'indice degli a capo si costruisce solo se serve."""
    capi = None

    def riga(posizione: int) -> int:
        nonlocal capi
        if capi is None:
            capi = [m.start() for m in re.finditer("\n", testo)]
        return bisect.bisect_left(capi, posizione) + 1
    return riga


def cerca(testo: str, file: str, ctx: Contesto) -> list[tuple[str, str, int]]:
    """Tutti i riscontri di un testo: (regola, valore, riga)."""
    trovati = []
    if REGISTRO_EVENTI.search(file):
        riga = _righe(testo)
        trovati += [(r, v, riga(p)) for r, v, p in _letture(testo, ctx)]
    piano = testo
    if file.lower().endswith(CON_BARRE_DOPPIE) and "\\" in testo:
        # Nei file JSON la barra dei percorsi e' scritta doppia e gli a capo sono «\n»: senza questo passaggio
        # «cartella\nfile» sembrerebbe una cartella in piu'. Gli a capo veri restano dove sono.
        piano = (testo.replace("\\\\", "/").replace("\\n", " ").replace("\\r", " ").replace("\\t", " ")
                 .replace('\\"', '"'))
    riga = _righe(piano)
    for regola, valore, posizione in (*_credenziali(piano), *_posta(piano), *_percorsi(piano, ctx)):
        trovati.append((regola, valore, riga(posizione)))
    for m in ACCOUNT.finditer(piano):
        trovati.append(("account", m.group(1), riga(m.start())))
    for m in RETE.finditer(piano):
        if all(int(parte) < 256 for parte in m.group(0).split(".")):
            trovati.append(("rete", m.group(0), riga(m.start())))
    for m in ASSEGNAZIONE.finditer(piano):
        trovati.append(("assegnazione", m.group(1).lower(), riga(m.start())))
    return trovati


def trova(dati: bytes, file: str, ctx: Contesto, livello: int = 0) -> list[Riscontro]:
    """I riscontri di un file, guardando anche dentro gli archivi zip (e quindi xlsx, docx e simili)."""
    if dati[:4] == b"PK\x03\x04":
        if livello >= 3:
            return [Riscontro("binario", "archivio dentro archivi: non aperto", file, 0)]
        try:
            archivio = zipfile.ZipFile(io.BytesIO(dati))
        except (zipfile.BadZipFile, ValueError, NotImplementedError):
            return [Riscontro("binario", "archivio non leggibile", file, 0)]
        trovati, letti = [], 0
        for n, voce in enumerate(archivio.infolist()):
            if voce.is_dir():
                continue
            if n >= 5000 or voce.file_size > 40_000_000 or letti + voce.file_size > 250_000_000:
                trovati.append(Riscontro("binario", "archivio controllato solo in parte", file, 0))
                break
            letti += voce.file_size
            try:
                contenuto = archivio.read(voce)
            except Exception:                              # voce cifrata o rovinata
                trovati.append(Riscontro("binario", "voce non leggibile", f"{file}!{voce.filename}", 0))
                continue
            trovati += trova(contenuto, f"{file}!{voce.filename}", ctx, livello + 1)
        return trovati
    if b"\0" in dati[:8192] or dati.startswith(BINARI):
        return [Riscontro("binario", "", file, 0)]
    testo = dati.decode("utf-8", "replace")
    return [Riscontro(regola, valore, file, riga) for regola, valore, riga in cerca(testo, file, ctx)]


def nuovi(dopo: list[Riscontro], prima: list[Riscontro]) -> list[Riscontro]:
    """I riscontri che la nuova versione di un file ha in piu' rispetto alla precedente."""
    gia = Counter((r.regola, r.valore) for r in prima)
    per_chiave = defaultdict(list)
    for r in dopo:
        per_chiave[(r.regola, r.valore)].append(r)
    in_piu = []
    for chiave, lista in per_chiave.items():
        quanti = len(lista) - gia.get(chiave, 0)
        if quanti > 0:
            in_piu += lista[-quanti:]                      # il contenuto nuovo di solito e' in fondo
    return in_piu


# ------------------------------------------------------------------------------------------------- eccezioni

class Eccezioni:
    """I riscontri dichiarati innocui, ognuno con il suo motivo. Un file scritto male ferma il controllo."""

    def __init__(self, voci=(), autori=AUTORI_AMMESSI):
        self.voci = list(voci)
        self.autori = tuple(autori)

    @classmethod
    def da_testo(cls, testo: str | None) -> "Eccezioni":
        if testo is None:
            return cls()
        try:
            dati = json.loads(testo)
        except ValueError as e:
            raise Errore(f"{FILE_ECCEZIONI} non e' un JSON valido: {e}") from None
        if not isinstance(dati, dict) or set(dati) - {"nota", "autori", "eccezioni"}:
            raise Errore(f"{FILE_ECCEZIONI}: ammesse solo le chiavi nota, autori, eccezioni")
        autori = dati.get("autori", list(AUTORI_AMMESSI))
        if not isinstance(autori, list) or not all(isinstance(a, str) and a.strip() for a in autori):
            raise Errore(f"{FILE_ECCEZIONI}: «autori» deve essere un elenco di modelli di indirizzo")
        voci = []
        for n, voce in enumerate(dati.get("eccezioni", []), 1):
            dove = f"{FILE_ECCEZIONI}, eccezione {n}"
            if not isinstance(voce, dict) or set(voce) - {"regola", "file", "valore", "motivo"}:
                raise Errore(f"{dove}: ammesse solo le chiavi regola, file, valore, motivo")
            if voce.get("regola") not in BLOCCA + AVVISA or voce.get("regola") == "errore":
                raise Errore(f"{dove}: regola sconosciuta o non ammessa ({voce.get('regola')!r})")
            if not isinstance(voce.get("motivo"), str) or len(voce["motivo"].strip()) < 10:
                raise Errore(f"{dove}: manca il motivo, scritto per esteso")
            if not isinstance(voce.get("file", "*"), str) or not voce.get("file", "*"):
                raise Errore(f"{dove}: «file» deve essere un modello di percorso")
            if "valore" not in voce and voce.get("file", "*") == "*":
                raise Errore(f"{dove}: un'eccezione senza «valore» e senza «file» spegnerebbe tutta la regola")
            try:
                forma = re.compile(voce["valore"], re.I) if "valore" in voce else None
            except (re.error, TypeError) as e:
                raise Errore(f"{dove}: «valore» non e' un'espressione regolare valida: {e}") from None
            voci.append((voce["regola"], voce.get("file", "*"), forma))
        return cls(voci, autori)

    def ammette(self, r: Riscontro) -> bool:
        file = r.file.split("!", 1)[0]
        return any(regola == r.regola and fnmatch.fnmatchcase(file, modello)
                   and (forma is None or forma.search(r.valore)) for regola, modello, forma in self.voci)

    def autore_ammesso(self, indirizzo: str) -> bool:
        return any(fnmatch.fnmatchcase(indirizzo.lower(), modello.lower()) for modello in self.autori)


# -------------------------------------------------------------------------------------------------------- git

def _trova_git() -> str:
    for candidato in (shutil.which("git"), r"C:\Program Files\Git\cmd\git.exe",
                      r"C:\Program Files (x86)\Git\cmd\git.exe"):
        if candidato and os.path.exists(candidato):
            return candidato
    raise Errore("git non trovato")


class Git:
    def __init__(self, radice: str, eseguibile: str | None = None):
        self.radice = radice
        self.eseguibile = eseguibile or _trova_git()

    def esegui(self, *args, ingresso: bytes | None = None, tollera: bool = False) -> bytes:
        try:
            p = subprocess.run([self.eseguibile, "-C", self.radice, "-c", "core.quotepath=off", *args],
                               input=ingresso, capture_output=True)
        except OSError as e:
            raise Errore(f"git non parte: {e}") from None
        if p.returncode and not tollera:
            raise Errore(f"git {' '.join(args[:3])}: {p.stderr.decode('utf-8', 'replace').strip()[:300]}")
        return p.stdout if not p.returncode else b""

    def testo(self, *args, tollera: bool = False) -> str:
        return self.esegui(*args, tollera=tollera).decode("utf-8", "replace").strip()

    def radici(self) -> list[str]:
        """La cartella di questa copia di lavoro e quella principale, se questa e' un worktree."""
        cima = self.testo("rev-parse", "--show-toplevel")
        comune = self.testo("rev-parse", "--path-format=absolute", "--git-common-dir", tollera=True)
        principale = os.path.dirname(comune) if comune and os.path.basename(comune) == ".git" else ""
        return [cima, principale]

    def tracciati(self) -> list[str]:
        return [n for n in self.esegui("ls-files", "-z").decode("utf-8", "replace").split("\0") if n]

    def contenuti(self, nomi: list[str]) -> dict[str, bytes | None]:
        """Il contenuto di piu' oggetti («:file» nell'indice, «rev:file» in un commit) con un solo processo."""
        esito = {}
        for i in range(0, len(nomi), 100):
            gruppo = nomi[i:i + 100]
            uscita = self.esegui("cat-file", "--batch", ingresso=("\n".join(gruppo) + "\n").encode("utf-8"))
            pos = 0
            for nome in gruppo:
                fine = uscita.find(b"\n", pos)
                if fine < 0:
                    raise Errore("risposta di git cat-file incompleta")
                testa, pos = uscita[pos:fine], fine + 1
                parti = testa.rsplit(b" ", 2)
                if testa.endswith(b" missing") or len(parti) != 3 or not parti[2].isdigit():
                    esito[nome] = None
                    continue
                lungo = int(parti[2])
                esito[nome] = uscita[pos:pos + lungo] if parti[1] == b"blob" else None
                pos += lungo + 1
        return esito

    def cambi(self, base: str | None, arrivo: str | None) -> list[tuple[str, str | None, str]]:
        """I file cambiati tra due stati: (stato, nome di prima, nome di adesso). Senza arrivo: l'indice."""
        args = ["diff", "--name-status", "-z", "-M", "--no-ext-diff", "--no-color"]
        args += ["--cached"] + ([base] if base else []) if arrivo is None else [base, arrivo]
        pezzi = self.esegui(*args).decode("utf-8", "replace").split("\0")
        cambi, i = [], 0
        while i < len(pezzi) and pezzi[i]:
            stato = pezzi[i]
            if stato[0] in "RC":
                cambi.append((stato, pezzi[i + 1], pezzi[i + 2]))
                i += 3
            else:
                cambi.append((stato, None if stato[0] == "A" else pezzi[i + 1], pezzi[i + 1]))
                i += 2
        return [c for c in cambi if c[0][0] != "D" and c[0] not in ("R100", "C100")]


def confronta(git: Git, ctx: Contesto, base: str | None, arrivo: str | None,
              commit: str = "") -> tuple[list[Riscontro], list[str]]:
    """I riscontri nuovi tra due stati del repository, e i file guardati."""
    cambi = git.cambi(base, arrivo)
    dopo = {nuovo: (":" if arrivo is None else arrivo + ":") + nuovo for _, _, nuovo in cambi}
    prima = {nuovo: f"{base}:{vecchio}" for _, vecchio, nuovo in cambi if base and vecchio}
    contenuti = git.contenuti(list(dopo.values()) + list(prima.values()))
    trovati = []
    for _, _, nuovo in cambi:
        try:
            adesso = contenuti.get(dopo[nuovo])
            if adesso is None:
                continue                                   # sottomodulo o voce che non e' un file
            precedente = contenuti.get(prima.get(nuovo, ""))
            in_piu = nuovi(trova(adesso, nuovo, ctx), trova(precedente, nuovo, ctx) if precedente else [])
        except Exception as e:                             # un file che non si riesce a controllare ferma tutto
            in_piu = [Riscontro("errore", f"file non controllato ({type(e).__name__})", nuovo, 0)]
        trovati += [r._replace(commit=commit) for r in in_piu]
    return trovati, [nuovo for _, _, nuovo in cambi]


def _eccezioni(git: Git, rev: str | None) -> Eccezioni:
    dati = git.contenuti([(":" if rev is None else rev + ":") + FILE_ECCEZIONI])
    grezzo = next(iter(dati.values()))
    if grezzo is None and rev is None:
        locale = os.path.join(git.radice, *FILE_ECCEZIONI.split("/"))
        if os.path.exists(locale):
            with open(locale, "rb") as f:
                grezzo = f.read()
    return Eccezioni.da_testo(grezzo.decode("utf-8", "replace") if grezzo is not None else None)


def _autori(indirizzi, eccezioni: Eccezioni, commit: str = "") -> list[Riscontro]:
    return [Riscontro("autore", i, AUTORE, 0, commit) for i in dict.fromkeys(indirizzi)
            if i and not eccezioni.autore_ammesso(i)]


def controlla_stage(git: Git, ctx: Contesto) -> tuple[list[Riscontro], Eccezioni, list[str]]:
    eccezioni = _eccezioni(git, None)
    base = "HEAD" if git.testo("rev-parse", "--verify", "-q", "HEAD", tollera=True) else None
    trovati, nomi = confronta(git, ctx, base, None)
    indirizzi = []
    for quale in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        m = re.search(r"<([^<>]*)>", git.testo("var", quale, tollera=True))
        indirizzi.append(m.group(1) if m else "")
    return trovati + _autori(indirizzi, eccezioni), eccezioni, nomi


def controlla_commit(git: Git, ctx: Contesto, rev: str) -> tuple[list[Riscontro], Eccezioni, list[str]]:
    intero = git.testo("rev-parse", "--verify", rev + "^{commit}")
    corto = intero[:7]
    eccezioni = _eccezioni(git, intero)
    genitori = git.testo("rev-list", "--parents", "-n", "1", intero).split()[1:]
    base = genitori[0] if genitori else git.esegui("hash-object", "-t", "tree", "--stdin", ingresso=b"").decode().strip()
    trovati, nomi = confronta(git, ctx, base, intero, corto)
    autore, autore_invio, messaggio = (git.esegui("log", "-1", "--format=%ae%x00%ce%x00%B", intero)
                                       .decode("utf-8", "replace").split("\0", 2))
    trovati += [Riscontro(regola, valore, MESSAGGIO, riga, corto)
                for regola, valore, riga in cerca(messaggio, MESSAGGIO, ctx)]
    trovati += _autori([autore, autore_invio], eccezioni, corto)
    return trovati, eccezioni, nomi


def controlla_push(git: Git, ctx: Contesto, righe: list[str]) -> tuple[list[tuple[Riscontro, Eccezioni]], int]:
    """Ogni commit che sta per lasciare il PC, uno per uno: conta anche cio' che un commit dopo ha tolto."""
    da_fare = []
    for riga in righe:
        parti = riga.split()
        if len(parti) != 4:
            continue
        _, locale, _, remoto = parti
        if not locale.strip("0"):
            continue                                       # cancellazione di un ramo remoto: non esce nulla
        noto = remoto.strip("0") and git.testo("cat-file", "-t", remoto, tollera=True) == "commit"
        intervallo = [f"{remoto}..{locale}"] if noto else [locale, "--not", "--remotes"]
        da_fare += git.testo("rev-list", "--reverse", *intervallo).split()
    esiti, file = [], 0
    for rev in dict.fromkeys(da_fare):
        trovati, eccezioni, nomi = controlla_commit(git, ctx, rev)
        file += len(nomi)
        esiti += [(r, eccezioni) for r in trovati]
    return esiti, file


def controlla_tutto(git: Git, ctx: Contesto) -> tuple[list[Riscontro], Eccezioni, int]:
    """Tutti i file dell'ultimo commit, senza confronto con una versione precedente."""
    eccezioni = _eccezioni(git, "HEAD")
    voci = []
    for voce in git.esegui("ls-tree", "-r", "-l", "-z", "HEAD").decode("utf-8", "replace").split("\0"):
        if "\t" in voce:
            testa, nome = voce.split("\t", 1)
            campi = testa.split()
            if len(campi) == 4 and campi[1] == "blob" and campi[3].isdigit():
                voci.append((nome, int(campi[3])))
    trovati, gruppo, peso = [], [], 0
    for nome, lungo in voci + [("", 0)]:
        if gruppo and (not nome or peso + lungo > 64_000_000 or len(gruppo) >= 100):
            contenuti = git.contenuti(["HEAD:" + n for n in gruppo])
            for n in gruppo:
                dati = contenuti.get("HEAD:" + n)
                if dati is not None:
                    trovati += trova(dati, n, ctx)
            gruppo, peso = [], 0
        if nome:
            gruppo.append(nome)
            peso += lungo
    return trovati, eccezioni, len(voci)


# -------------------------------------------------------------------------------------------------- rapporto

def maschera(r: Riscontro) -> str:
    """Il valore di un riscontro scritto in modo che il rapporto non lo ripeta per intero."""
    v = r.valore
    if r.regola == "credenziale":
        tipo = next((nome for nome, forma in CREDENZIALI if forma.match(v)), "credenziale")
        return f"{tipo}: {v[:4]}…({len(v)} caratteri)"
    if r.regola in ("posta", "autore"):
        nome, _, dominio = v.rpartition("@")
        return f"{nome[:1]}***@{dominio}" if nome else "(indirizzo mancante)"
    if r.regola == "percorso":
        return f"{v.split('/')[0]}/…({len(v)} caratteri)"
    if r.regola == "lettura":
        strumento, _, percorso = v.partition(" ")
        return f"{strumento}: {'/'.join(percorso.split('/')[:2])}/…({len(percorso)} caratteri)"
    if r.regola == "account":
        return f"{v[:2]}…({len(v)} cifre)"
    if r.regola == "rete":
        return ".".join(v.split(".")[:2]) + ".…"
    if r.regola == "binario":
        return v or "file binario: contenuto non controllato"
    return v


def rapporto(coppie: list[tuple[Riscontro, Eccezioni]], file: int, modo: str, chiaro: bool, cambiati=()) -> tuple[str, int]:
    """Il testo da mostrare e il codice di uscita."""
    vivi = [r for r, eccezioni in coppie if r.regola == "errore" or not eccezioni.ammette(r)]
    visti, unici = set(), []
    for r in sorted(vivi, key=lambda r: (r.regola not in BLOCCA, r.file, r.riga, r.valore)):
        chiave = (r.regola, r.valore, r.file) if modo == "push" else (r.regola, r.valore, r.file, r.riga, r.commit)
        if chiave not in visti:
            visti.add(chiave)
            unici.append(r)
    fermi = [r for r in unici if r.regola in BLOCCA]
    avvisi = [r for r in unici if r.regola in AVVISA]
    che_cosa = {"stage": "commit", "push": "invio", "commit": "commit", "tutto": "repository"}[modo]
    righe = []
    if not fermi:
        righe.append(f"controllo di pubblicazione: {file} file, nessun riscontro"
                     + (f", {len(coppie) - len(vivi)} copert{'o' if len(coppie) - len(vivi) == 1 else 'i'} da eccezioni"
                        if len(coppie) > len(vivi) else ""))
    else:
        quanti = "1 riscontro" if len(fermi) == 1 else f"{len(fermi)} riscontri"
        righe += [f"CONTROLLO DI PUBBLICAZIONE: {che_cosa} fermato. {quanti} in {file} file.",
                  "Il repository e' pubblico: quello che entra resta nella storia anche se poi lo togli.", ""]
        larga = min(60, max(len(_dove(r)) for r in fermi[:40]))
        for r in fermi[:40]:
            righe.append(f"  {r.regola:<12} {_dove(r):<{larga}}  {r.valore if chiaro else maschera(r)}")
        if len(fermi) > 40:
            per_regola = Counter(r.regola for r in fermi[40:])
            righe.append(f"  ... e altri {len(fermi) - 40}: " + ", ".join(f"{n} {k}" for k, n in per_regola.items()))
        if modo == "tutto":
            righe.append("")
            for (regola, cartella), n in sorted(Counter((r.regola, r.file.split("/")[0]) for r in fermi).items()):
                righe.append(f"  {n:6d}  {regola:<12} {cartella}")
        righe += ["", "Che cosa fare:",
                  "  - togli il dato dal file e rimettilo in stage; oppure",
                  f"  - se e' un dato finto o voluto, dichiaralo con il motivo in {FILE_ECCEZIONI}.",
                  f"Per vedere i valori per intero, solo sul PC: python pubblicazione/controllo.py --{modo} --chiaro",
                  "Il controllo non si salta. Se non sai che cosa fare, lascia tutto fermo e chiedi al Moderatore."]
    if avvisi:
        per_regola = defaultdict(list)
        for r in avvisi:
            per_regola[r.regola].append(r)
        nomi = {"binario": "file binari non controllati", "rete": "indirizzi di rete privata",
                "assegnazione": "assegnazioni che sembrano segreti"}
        for regola, lista in per_regola.items():
            esempi = ", ".join(dict.fromkeys(_dove(r) for r in lista[:3]))
            righe.append(f"avviso: {len(lista)} {nomi[regola]} (non fermano nulla): {esempi}"
                         + (" ..." if len(lista) > 3 else ""))
    toccati = sorted({n for n in cambiati if n.startswith(DEL_CONTROLLO)})
    if toccati:
        righe.append("nota: questo commit cambia il controllo o le sue eccezioni: " + ", ".join(toccati[:6]))
    return "\n".join(righe), 1 if fermi else 0


def _dove(r: Riscontro) -> str:
    posto = f"{r.file}:{r.riga}" if r.riga else r.file
    return f"{r.commit} {posto}" if r.commit else posto


def main(argv=None, ingresso=None, uscita=None) -> int:
    uscita = uscita or sys.stderr
    p = argparse.ArgumentParser(description="Controllo di pubblicazione del repository (FA-13).", add_help=True)
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--stage", action="store_true", help="cio' che e' pronto per il commit")
    modo.add_argument("--push", action="store_true", help="i commit in invio; legge l'elenco dall'ingresso")
    modo.add_argument("--commit", metavar="REV", help="un commit rispetto al precedente")
    modo.add_argument("--tutto", action="store_true", help="tutti i file dell'ultimo commit")
    p.add_argument("--chiaro", action="store_true", help="mostra i valori per intero (uscita da non pubblicare)")
    p.add_argument("--radice", default=".", help="cartella del repository")
    p.add_argument("resto", nargs="*", help=argparse.SUPPRESS)        # nome e indirizzo del remoto, da pre-push
    a = p.parse_args(argv)
    try:
        git = Git(os.path.abspath(a.radice))
        ctx = Contesto(git.radici(), git.tracciati)
        if a.stage:
            trovati, eccezioni, cambiati = controlla_stage(git, ctx)
            coppie, modo_nome, file = [(r, eccezioni) for r in trovati], "stage", len(cambiati)
        elif a.push:
            righe = (ingresso if ingresso is not None else sys.stdin).read().splitlines()
            coppie, file = controlla_push(git, ctx, righe)
            modo_nome, cambiati = "push", []
        elif a.commit:
            trovati, eccezioni, cambiati = controlla_commit(git, ctx, a.commit)
            coppie, modo_nome, file = [(r, eccezioni) for r in trovati], "commit", len(cambiati)
        else:
            trovati, eccezioni, file = controlla_tutto(git, ctx)
            coppie, modo_nome, cambiati = [(r, eccezioni) for r in trovati], "tutto", []
        testo, codice = rapporto(coppie, file, modo_nome, a.chiaro, cambiati)
    except Errore as e:
        print(f"CONTROLLO DI PUBBLICAZIONE: non sono riuscito a controllare, quindi mi fermo.\n  {e}", file=uscita)
        return 2
    except Exception as e:                                             # un difetto del controllo non lascia passare
        print(f"CONTROLLO DI PUBBLICAZIONE: errore interno ({type(e).__name__}: {e}), quindi mi fermo.", file=uscita)
        return 2
    print(testo, file=uscita)
    return codice


if __name__ == "__main__":
    sys.exit(main())

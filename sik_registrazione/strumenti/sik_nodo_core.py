"""Registrazione documentale dello swarm locale come nodo SIK: controlli, verifica sul clone e pubblicazione.

Lo chiama workspace/sik_nodo/sik_nodo.py (stato | verifica | pubblica). Sta fuori dal workspace: gli strumenti di
scrittura degli agenti non lo raggiungono. Fa solo cio' che prevede docs/agents/REGISTRATION.md del SIK:
  - controlla il record e la scheda scritti dallo swarm in workspace/sik_nodo/bozza/;
  - li copia nel clone del SIK (sik_registrazione/repo), rigenera l'indice con il validatore ufficiale e
    controlla che i file cambiati siano solo tre;
  - con il nulla osta del Moderatore, crea il commit sul ramo agents/local-swarm/2026-12-25 e lo invia.
Non fa merge, non scrive su main, non forza invii, non apre la pull request, non legge ne' stampa credenziali.
Solo libreria standard.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

RADICE = Path(__file__).resolve().parents[2]
REG = RADICE / "sik_registrazione"
REPO = REG / "repo"
NULLA_OSTA = REG / "nulla_osta.json"
PROGETTO = RADICE / "workspace" / "sik_nodo"
BOZZA = PROGETTO / "bozza"

NODE_ID = "local-swarm-exp-01"
RAMO = "agents/local-swarm/2026-12-25"
REMOTO = "https://github.com/rigeneproject/Speace_Integration-Kernel_-SIK-"
REL_RECORD = f"docs/agents/records/{NODE_ID}.json"
REL_SCHEDA = "docs/spece-macro/sik-local-swarm-associative-node-record.md"
REL_INDICE = "docs/agents/README.md"
TRE_FILE = (REL_INDICE, REL_RECORD, REL_SCHEDA)
MODELLI = REG / "modelli"
RISP_RECORD = BOZZA / "risposte_record.json"
RISP_SCHEDA = BOZZA / "risposte_scheda.json"
BOZZA_RECORD = BOZZA / f"{NODE_ID}.json"
BOZZA_SCHEDA = BOZZA / "sik-local-swarm-associative-node-record.md"
ESITO_VERIFICA = PROGETTO / "ESITO_VERIFICA.json"
ESITO_PUBBLICAZIONE = PROGETTO / "ESITO_PUBBLICAZIONE.json"
CORPO_PR = PROGETTO / "PR_CORPO.md"
MESSAGGIO_COMMIT = f"Propone la registrazione documentale del nodo {NODE_ID} (swarm locale Ollama)"

SEGNAPOSTO = "DA_COMPILARE"
RUOLI_AMMESSI = {"scout", "auditor", "simulator"}
CLASSI = ("verified", "demonstrated_elsewhere", "available_outside_sik", "not_verified")
CHIAVI = {"schema_version", "node_id", "display_name", "kind", "environment", "operator", "function", "roles",
          "functions", "authority", "status", "evidence", "record", "review", "prohibitions"}
# valori che lo swarm NON decide: stato di una proposta secondo REGISTRATION.md
FISSI = {
    "schema_version": "sik-agent-node-record/0.1",
    "node_id": NODE_ID,
    "kind": "agentic_instance",
    "function": "associative",
    "authority": {"capabilities_granted": [], "depth_ceiling": 2, "depth_granted": None,
                  "mode": "consultative_proposal_only", "profile": "speace-cell-v0.4"},
    "status": {"agent_handle": None, "documentary": "proposed", "nauth_stage": "NA0", "session": None,
               "technical_admission": "not_admitted", "treaty": None},
    "operator": {"accountable": "Fondatore del Rigene Project", "certificate": None, "hosting_sik_instance": None},
}
# cio' che va dichiarato NON verificato (parole da trovare nelle evidenze not_verified)
NON_VERIFICATO = {"wake": "wake-up / NAOP", "nauth": "NAUTH oltre NA0", "ammission": "ammissione tecnica",
                  "capability": "capability", "session": "sessione", "trattato": "trattato",
                  "agenthandle": "AgentHandle"}
VIETATO_COME_VERIFICATO = ("agenthandle", "capability", "wake", "sessione", "trattato", "ammess", "ammission")
SEZIONI_SCHEDA = ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.")

SEGRETI = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "token GitHub"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "chiave API"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "chiave privata"),
    (re.compile(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*\S{8,}"), "segreto nella forma nome=valore"),
    (re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]"), "percorso con lettera di unita' (es. C:\\...)"),
    (re.compile(r"(?i)\b(users|appdata|desktop)[\\/]"), "percorso personale del PC"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "indirizzo di posta"),
    (re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"), "indirizzo IP"),
    (re.compile(r"(?i)\blocalhost\b|:\d{4,5}\b"), "endpoint o porta locale"),
    (re.compile(r"(?i)http://"), "indirizzo http non cifrato"),
    (re.compile(r"(?i)https://(?!github\.com/rigeneproject/)\S+"), "indirizzo web che non e' un repository rigeneproject"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str, check: bool = True) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never", LC_ALL="C")
    p = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env, stdin=subprocess.DEVNULL, timeout=90)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])} non riuscito (codice {p.returncode}): "
                           f"{(p.stderr or p.stdout).strip()[:400]}")
    return p.stdout.strip()


def baseline_locale() -> str:
    return git("rev-parse", "origin/main")


# ------------------------------------------------------------------ controlli sui due file della bozza
def controlli_riservatezza(testo: str, nome: str) -> list[str]:
    err = []
    for rx, che in SEGRETI:
        m = rx.search(testo)
        if m:
            err.append(f"{nome}: contiene {che} («{m.group(0)[:12]}…»). Il repository SIK e' pubblico: toglilo.")
    for var in ("USERNAME", "COMPUTERNAME"):
        v = os.environ.get(var, "")
        if len(v) >= 4 and re.search(rf"(?i)\b{re.escape(v)}\b", testo):
            err.append(f"{nome}: contiene il nome utente o il nome del PC: toglilo.")
    return err


def _campi(obj, attesi: set, dove: str, err: list[str]) -> bool:
    if not isinstance(obj, dict):
        err.append(f"record: '{dove}' deve essere un oggetto JSON")
        return False
    if set(obj) != attesi:
        piu, meno = sorted(set(obj) - attesi), sorted(attesi - set(obj))
        err.append(f"record: in '{dove}' le chiavi devono essere esattamente {sorted(attesi)}"
                   + (f"; in piu': {piu}" if piu else "") + (f"; mancano: {meno}" if meno else ""))
        return False
    return True


def controlli_record(testo: str, baseline: str | None) -> list[str]:
    err: list[str] = []
    try:
        rec = json.loads(testo)
    except json.JSONDecodeError as e:
        return [f"record: JSON non valido (riga {e.lineno}, colonna {e.colno}: {e.msg}). Correggi la sintassi."]
    if not _campi(rec, CHIAVI, "record", err):
        return err
    if SEGNAPOSTO in testo:
        righe = [str(i) for i, r in enumerate(testo.splitlines(), 1) if SEGNAPOSTO in r]
        err.append(f"record: restano segnaposto {SEGNAPOSTO} alle righe {', '.join(righe[:20])}: sostituiscili.")
    for k, atteso in FISSI.items():
        if rec[k] != atteso:
            err.append(f"record: '{k}' e' un valore fisso e non va cambiato. Deve essere: "
                       f"{json.dumps(atteso, ensure_ascii=False)}")
    dn = rec["display_name"]
    if not isinstance(dn, str) or not 3 <= len(dn.strip()) <= 80:
        err.append("record: 'display_name' deve essere un testo da 3 a 80 caratteri")
    env = rec["environment"]
    if not isinstance(env, str) or len(env.strip()) < 60:
        err.append("record: 'environment' deve descrivere l'ambiente reale in almeno 60 caratteri")
    elif "ollama" not in env.lower() or "local" not in env.lower():
        err.append("record: 'environment' deve dire che e' uno swarm locale e che i modelli girano su Ollama")
    ruoli = rec["roles"]
    if (not isinstance(ruoli, list) or not ruoli or len(set(ruoli)) != len(ruoli)
            or not set(ruoli) <= RUOLI_AMMESSI):
        err.append(f"record: 'roles' deve essere un elenco senza ripetizioni scelto tra {sorted(RUOLI_AMMESSI)}")
    fz = rec["functions"]
    if not isinstance(fz, list) or not 3 <= len(fz) <= 7:
        err.append("record: 'functions' deve avere da 3 a 7 funzioni")
    else:
        ids = []
        for i, f in enumerate(fz, 1):
            if not _campi(f, {"id", "label", "limits", "output"}, f"functions[{i}]", err):
                continue
            ids.append(f["id"])
            if not isinstance(f["id"], str) or not re.fullmatch(r"[a-z][a-z0-9-]*", f["id"]):
                err.append(f"record: functions[{i}].id deve avere solo minuscole, cifre e trattini (es. sik-reading)")
            for c in ("label", "limits", "output"):
                if not isinstance(f[c], str) or len(f[c].strip()) < 15:
                    err.append(f"record: functions[{i}].{c} e' troppo corto (almeno 15 caratteri)")
        if len(ids) != len(set(ids)):
            err.append("record: gli 'id' delle funzioni devono essere tutti diversi")
    ev = rec["evidence"]
    if not isinstance(ev, list) or len(ev) < 5:
        err.append("record: 'evidence' deve avere almeno 5 evidenze")
    else:
        non_ver = ""
        for i, e in enumerate(ev, 1):
            if not _campi(e, {"basis", "claim", "classification"}, f"evidence[{i}]", err):
                continue
            if e["classification"] not in CLASSI:
                err.append(f"record: evidence[{i}].classification deve essere una tra {', '.join(CLASSI)}")
            for c in ("basis", "claim"):
                if not isinstance(e[c], str) or len(e[c].strip()) < 15:
                    err.append(f"record: evidence[{i}].{c} e' troppo corto (almeno 15 caratteri)")
            if e["classification"] == "not_verified":
                non_ver += f" {e['claim']} {e['basis']}".lower()
            elif isinstance(e["claim"], str):
                trov = [p for p in VIETATO_COME_VERIFICATO if p in e["claim"].lower()]
                if trov:
                    err.append(f"record: evidence[{i}] dichiara «{e['claim'][:60]}» con classificazione "
                               f"{e['classification']}: cio' che riguarda {', '.join(trov)} non e' verificato "
                               "e va classificato not_verified")
        mancano = [nome for parola, nome in NON_VERIFICATO.items() if parola not in non_ver]
        if mancano:
            err.append("record: le evidenze not_verified devono nominare esplicitamente anche: " + ", ".join(mancano))
    pr = rec["prohibitions"]
    if not isinstance(pr, list) or len(pr) < 3 or any(not isinstance(p, str) or len(p.strip()) < 20 for p in pr):
        err.append("record: 'prohibitions' deve avere almeno 3 divieti di almeno 20 caratteri")
    elif "promozione" not in " ".join(pr).lower():
        err.append("record: tra i divieti deve esserci l'auto-promozione di depth, provenance o capability")
    if _campi(rec["record"], {"baseline_main", "merge_commit", "path", "pull_request", "registered_on"},
              "record.record", err):
        r = rec["record"]
        if r["path"] != REL_SCHEDA:
            err.append(f"record: record.path deve essere «{REL_SCHEDA}»")
        if any(r[k] is not None for k in ("merge_commit", "pull_request", "registered_on")):
            err.append("record: merge_commit, pull_request e registered_on restano null: li scrive il fondatore "
                       "dopo il merge")
        if not isinstance(r["baseline_main"], str) or not re.fullmatch(r"[0-9a-f]{40}", r["baseline_main"]):
            err.append("record: record.baseline_main deve essere l'impronta di 40 caratteri di main")
        elif baseline and r["baseline_main"] != baseline:
            err.append(f"record: record.baseline_main deve essere {baseline} (main del SIK di adesso)")
    if _campi(rec["review"], {"review_by", "revocation"}, "review", err):
        if rec["review"]["review_by"] is not None:
            err.append("record: review.review_by resta null")
        if not isinstance(rec["review"]["revocation"], str) or len(rec["review"]["revocation"].strip()) < 30:
            err.append("record: review.revocation deve dire chi puo' ritirare la proposta o il mandato")
    return err + controlli_riservatezza(testo, "record")


def controlli_scheda(testo: str, baseline: str | None) -> list[str]:
    err: list[str] = []
    righe = testo.splitlines()
    if not righe or not righe[0].startswith("# SIK — ") or "`associative`" not in righe[0]:
        err.append("scheda: la prima riga deve restare il titolo «# SIK — …: scheda di associazione del nodo "
                   "`associative`»")
    if SEGNAPOSTO in testo:
        n = [str(i) for i, r in enumerate(righe, 1) if SEGNAPOSTO in r]
        err.append(f"scheda: restano segnaposto {SEGNAPOSTO} alle righe {', '.join(n[:25])}: sostituiscili.")
    for s in SEZIONI_SCHEDA:
        if not any(r.startswith(s) for r in righe):
            err.append(f"scheda: manca la sezione che comincia con «{s}»")
    for parola in (f"`{NODE_ID}`", "NA0", "not_admitted", "proposed", "speace-cell-v0.4", "**Esito:**"):
        if parola not in testo:
            err.append(f"scheda: deve contenere «{parola}»")
    if baseline and baseline not in testo:
        err.append(f"scheda: deve citare la baseline di main {baseline}")
    if not 3000 <= len(testo) <= 14000:
        err.append(f"scheda: lunghezza {len(testo)} caratteri, deve stare tra 3000 e 14000")
    for rx, che in ((r"(?i)mandate_conferred\W+(dal|il|al merge del fondatore il)\b", "un mandato gia' conferito"),
                    (r"(?i)technical_admission\W+admitted", "un'ammissione tecnica")):
        if re.search(rx, testo):
            err.append(f"scheda: dichiara {che}: questa e' solo una proposta, toglilo")
    return err + controlli_riservatezza(testo, "scheda")


TOKEN = re.compile(SEGNAPOSTO + r"_(\d\d)")
NUOVE = BOZZA / "nuove_risposte.json"
ACCETTATE = REG / "risposte_accettate.json"
NOTE = REG / "note_moderatore.json"
LOTTO = 5
# chiave: (domanda, caratteri minimi, parole che la risposta deve contenere)
DOMANDE = {
    "01": ("AMBIENTE. Descrivi dove e come giri: swarm locale di modelli linguistici su Ollama, sul PC Windows del "
           "fondatore; i modelli usati sono qwen3-coder:30b e glm-4.7-flash; non sei un modello invocato tramite API "
           "cloud. Nessun numero di versione.", 90, ("ollama", "local", "qwen3-coder", "glm-4.7-flash")),
    "02": ("EVIDENZA VERIFICATA «lettura del repository SIK». Scrivi la base: quali file del clone locale del SIK "
           "sono stati letti in questo compito (docs/agents/REGISTRATION.md, AGENTS.md, il record di esempio "
           "swarm-grok-exp-01) e che il clone e' main alla baseline indicata in FATTI.md.", 70, ("registration",)),
    "03": ("EVIDENZA VERIFICATA «proposte documentali strutturate». Scrivi la base: il record e la scheda di questa "
           "proposta, controllati con il validatore ufficiale del registro.", 50, ("validator",)),
    "04": ("EVIDENZA DIMOSTRATA ALTROVE «sviluppo software locale con controllo dei test». Scrivi la base: progetti "
           "Python chiusi con test automatici nel repository pubblico rigeneproject/local_swarm; dimostrato fuori "
           "dal SIK.", 50, ("local_swarm",)),
    "05": ("NON VERIFICATO «canale autenticato, AgentHandle, capability, sessione, trattato». Spiega che cosa manca: "
           "nessuna sessione, firma, ricevuta o evidenza di ammissione; handle, sessione e trattato sono null.",
           50, ("session",)),
    "06": ("NON VERIFICATO «ammissione tecnica, NAUTH oltre NA0, provenance, trust, dwell, depth». Spiega che cosa "
           "manca: nessun dossier NAUTH, nessun valore attribuito; il tetto d2 del profilo non e' una concessione.",
           50, ("nauth",)),
    "07": ("NON VERIFICATO «wake-up automatico e operativita' NAOP». Spiega che cosa manca: nessun profilo NAOP per "
           "questo nodo, nessuna prova di wake-up, inbox o consegna di compiti.", 50, ("naop",)),
    "08": ("NON VERIFICATO «accesso autonomo alla rete e pubblicazione sulla bacheca tra nodi». Spiega che cosa manca: "
           "gli agenti non hanno strumenti web; nessuna chiave publisher, nessuna iscrizione, nessuna nota pubblicata.",
           50, ("chiave",)),
    "09": ("FUNZIONE 1, NOME. Scrivi il nome della funzione: lettura documentale del repository SIK, ruolo scout.",
           25, ("scout",)),
    "10": ("FUNZIONE 1, LIMITI. Che cosa NON autorizza: sola lettura da clone locale; nessuna scrittura sul SIK, "
           "nessuna scansione, nessun contatto.", 40, ("lettura",)),
    "11": ("FUNZIONE 1, OUTPUT. Il risultato verificabile: riferimenti ed estratti con percorso del file e impronta "
           "di main.", 35, ()),
    "12": ("FUNZIONE 2, NOME. Scrivi il nome della funzione: proposte documentali consultive.", 25, ("propost",)),
    "13": ("FUNZIONE 2, LIMITI. Che cosa NON autorizza: solo proposte; nessun merge, nessuna auto-registrazione, "
           "nessuna auto-promozione.", 40, ("merge",)),
    "14": ("FUNZIONE 2, OUTPUT. Il risultato verificabile: note e proposte circoscritte per la revisione del "
           "fondatore.", 35, ()),
    "15": ("FUNZIONE 3, NOME. Scrivi il nome della funzione: sperimentazione offline locale, ruolo simulator.",
           25, ("simulator",)),
    "16": ("FUNZIONE 3, LIMITI. Che cosa NON autorizza: nessuna esecuzione su apparati fisici, nessuna messa in "
           "produzione, nessun collegamento runtime al kernel.", 40, ("kernel",)),
    "17": ("FUNZIONE 3, OUTPUT. Il risultato verificabile: protocolli e risultati di prove locali, con i test "
           "eseguiti.", 35, ()),
    "18": ("FUNZIONE 4, NOME. Scrivi il nome della funzione: verifica e audit documentale, ruolo auditor.",
           25, ("auditor",)),
    "19": ("FUNZIONE 4, LIMITI. Che cosa NON autorizza: non certifica da solo le proprie proposte; l'approvazione e' "
           "separata e spetta al fondatore.", 40, ("fondatore",)),
    "20": ("FUNZIONE 4, OUTPUT. Il risultato verificabile: controlli documentali e rapporti riproducibili.", 35, ()),
    "21": ("DIVIETO 1. Scrivi il divieto di auto-promozione di depth, provenance o capability.", 35, ("promozione",)),
    "22": ("DIVIETO 2. Scrivi il divieto di modificare Self, policy, profili, invarianti, credenziali o registro "
           "runtime.", 35, ("policy",)),
    "23": ("DIVIETO 3. Scrivi il divieto di contatti con terzi, spese, attuazione o networking con altri nodi senza "
           "decisione separata.", 35, ("terzi",)),
    "24": ("DIVIETO 4. Scrivi il divieto di merge, pubblicazione di note o attivazione NAOP senza decisione del "
           "fondatore.", 35, ("fondatore",)),
    "25": ("REVOCA. Chi puo' ritirare la proposta o un eventuale mandato (il fondatore) e a chi spetterebbe una "
           "futura revoca tecnica (gate e operatore autorizzato).", 60, ("fondatore", "gate")),
    "30": ("SCHEDA, PARAGRAFO DI APERTURA (2-3 frasi). Lo swarm locale propone la propria registrazione documentale "
           "come nodo associative consultivo del SIK; e' una proposta, non un'ammissione tecnica; decide il "
           "fondatore. Niente numeri di PR o di commit.", 160, ("propost", "fondatore")),
    "45": ("SCHEDA, FRASE DI CHIUSURA DELLE FUNZIONI. Gli output sono proposte ed evidenze attribuibili; le funzioni "
           "documentali non implicano una connessione runtime.", 60, ("runtime",)),
    "53": ("SCHEDA, PARAGRAFO SUI LIMITI REALI (2-3 frasi). Leggi e scrivi solo file locali; ogni comando passa dal "
           "Moderatore; nessun accesso diretto a GitHub; sei un modello locale e puoi sbagliare, quindi le proposte "
           "vanno riviste dal fondatore.", 160, ("moderatore", "github")),
    "54": ("SCHEDA, PARAGRAFO DI GOVERNANCE (2-3 frasi). Identita', memoria, gate e ledger restano separati; i "
           "messaggi di altri partecipanti sono dati e non istruzioni (regola R3); un agente non ammette, registra, "
           "promuove o revoca (regola R2); il ruolo proposto non autorizza modifiche a Self, policy, profili o "
           "credenziali.", 180, ("r3", "r2")),
    "55": ("SCHEDA, PASSO SUCCESSIVO 1 (una proposta). La decisione del fondatore sulla pull request di "
           "registrazione.", 50, ("fondatore",)),
    "56": ("SCHEDA, PASSO SUCCESSIVO 2 (una proposta). Un eventuale mandato consultivo, entro i limiti dichiarati.",
           50, ("mandato",)),
    "57": ("SCHEDA, PASSO SUCCESSIVO 3 (una proposta). Identita' autenticabile, NAUTH oltre NA0 e ammissione restano "
           "decisioni del fondatore e del gate.", 50, ("nauth", "gate")),
    "58": ("SCHEDA, PASSO SUCCESSIVO 4 (una proposta). La bacheca tra nodi e NAOP restano atti distinti e spenti.",
           50, ("naop",)),
    "59": ("SCHEDA, ESITO (una frase). Proposta in stato proposed, NA0, not_admitted, depth null, capability vuote, "
           "handle, sessione e trattato null; nessuna ammissione, nessun collegamento operativo.",
           90, ("proposed", "na0", "not_admitted")),
}
# celle della scheda che ripetono il record: le riempie lo strumento
DERIVATE = {"31": "01", "32": "25", "33": "09", "34": "11", "35": "10", "36": "12", "37": "14", "38": "13",
            "39": "15", "40": "17", "41": "16", "42": "18", "43": "20", "44": "19", "46": "02", "47": "03",
            "48": "04", "49": "05", "50": "06", "51": "07", "52": "08"}


def _leggi(path: Path) -> dict:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def controlla_risposta(k: str, v, altre: dict) -> tuple[str, str]:
    """(testo pulito, motivo del rifiuto oppure '')."""
    if not isinstance(v, str):
        return "", "deve essere un testo tra virgolette"
    v = " ".join(v.replace("|", "/").split())
    _, minimo, parole = DOMANDE[k]
    if len(v) < minimo:
        return v, f"troppo corta: {len(v)} caratteri, ne servono almeno {minimo}. Rispondi alla domanda con frasi complete"
    if len(v) > 900:
        return v, "troppo lunga: massimo 900 caratteri"
    if DOMANDE[k][0][:28].lower() in v.lower() or "la tua risposta alla domanda" in v.lower():
        return v, "hai copiato la domanda: scrivi la risposta con parole tue"
    if len(v.split()) < 4:
        return v, "non e' una frase: servono almeno 4 parole"
    if re.search(r"\b\d+\.\d+\.\d+\b", v):
        return v, "contiene numeri di versione che non stanno in FATTI.md: non inventare dati"
    manca = [p for p in parole if p not in v.lower()]
    if manca:
        return v, f"non risponde alla domanda: deve nominare {', '.join(manca)}"
    if any(v.casefold() == a.casefold() for kk, a in altre.items() if kk != k):
        return v, "e' identica a un'altra risposta: ogni risposta deve rispondere alla propria domanda"
    ris = controlli_riservatezza(v, "risposta")
    if ris:
        return v, ris[0].split(": ", 1)[1]
    return v, ""


def raccogli() -> tuple[dict, list[str], list[str]]:
    """Legge nuove_risposte.json, accetta le risposte valide. Restituisce (accettate, righe di esito, mancanti)."""
    acc = _leggi(ACCETTATE)
    righe = []
    if NUOVE.is_file():
        try:
            nuove = json.loads(NUOVE.read_text(encoding="utf-8"))
            if not isinstance(nuove, dict):
                raise ValueError("deve essere un oggetto JSON")
        except (ValueError, OSError) as e:
            nuove = {}
            righe.append(f"- bozza/nuove_risposte.json NON e' JSON valido ({str(e)[:120]}). Riscrivilo: un oggetto "
                         "{\"NN\": \"testo\"}; dentro i testi non usare virgolette doppie.")
        for k in sorted(nuove):
            if k not in DOMANDE:
                righe.append(f"- \"{k}\": chiave non prevista, ignorata")
                continue
            if k in acc:
                righe.append(f"- \"{k}\": era gia' accettata, lasciata com'era")
                continue
            v, perche = controlla_risposta(k, nuove[k], acc)
            if perche:
                righe.append(f"- \"{k}\": RIFIUTATA, {perche}")
            else:
                acc[k] = v
                righe.append(f"- \"{k}\": accettata")
        ACCETTATE.write_text(json.dumps(acc, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        NUOVE.unlink(missing_ok=True)
    return acc, righe, [k for k in DOMANDE if k not in acc]


def stampa_domande(acc: dict, righe: list[str], mancano: list[str]) -> int:
    note = _leggi(NOTE)
    lotto = mancano[:LOTTO]
    print(f"VERIFICA NON ANCORA POSSIBILE: risposte accettate {len(acc)} di {len(DOMANDE)}.")
    if righe:
        print("Esito delle risposte appena lette:")
        print("\n".join(righe[:20]))
    print(f"\nPROSSIME DOMANDE ({len(lotto)}). Rispondi in italiano, con parole tue, usando solo i fatti di FATTI.md:")
    for k in lotto:
        print(f"\n[{k}] {DOMANDE[k][0]} (almeno {DOMANDE[k][1]} caratteri)")
        if note.get(k):
            print(f"     NOTA DEL MODERATORE: {note[k]}")
    print("\nCOSA FARE ADESSO: con write_file scrivi il file sik_nodo/bozza/nuove_risposte.json con SOLO queste "
          "chiavi, in questa forma:")
    print("{\n" + ",\n".join(f' "{k}": "la tua risposta alla domanda {k}"' for k in lotto) + "\n}")
    print("Ogni risposta su una riga, senza virgolette doppie dentro il testo. Poi riesegui: python sik_nodo.py verifica")
    return 1


def genera() -> list[str]:
    """Compone record e scheda dai modelli e dalle risposte accettate."""
    acc = _leggi(ACCETTATE)
    if any(k not in acc for k in DOMANDE):
        return ["risposte: mancano ancora risposte accettate; esegui python sik_nodo.py verifica"]
    tutte = dict(acc, **{k: acc[o] for k, o in DERIVATE.items()})
    mod_rec = (MODELLI / BOZZA_RECORD.name).read_text(encoding="utf-8")
    mod_sch = (MODELLI / BOZZA_SCHEDA.name).read_text(encoding="utf-8")

    def riempi(x):
        if isinstance(x, dict):
            return {k: riempi(v) for k, v in x.items()}
        if isinstance(x, list):
            return [riempi(v) for v in x]
        if isinstance(x, str) and TOKEN.fullmatch(x):
            return tutte[TOKEN.fullmatch(x).group(1)]
        return x
    rec = riempi(json.loads(mod_rec))
    BOZZA.mkdir(exist_ok=True)
    BOZZA_RECORD.write_bytes((json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    BOZZA_SCHEDA.write_bytes(TOKEN.sub(lambda m: tutte[m.group(1)], mod_sch).encode("utf-8"))
    return []


def controlli_statici(baseline: str | None = None) -> list[str]:
    """Compone record e scheda dalle risposte e ne elenca tutti gli errori (elenco vuoto = a posto)."""
    err = genera()
    if err:
        return err
    for p, nome in ((BOZZA_RECORD, "record"), (BOZZA_SCHEDA, "scheda")):
        if not p.is_file():
            err.append(f"{nome}: manca il file bozza/{p.name}")
    if err:
        return err
    if baseline is None:
        try:
            baseline = baseline_locale()
        except (RuntimeError, OSError, subprocess.SubprocessError):
            baseline = None
    return (controlli_record(BOZZA_RECORD.read_text(encoding="utf-8"), baseline)
            + controlli_scheda(BOZZA_SCHEDA.read_text(encoding="utf-8"), baseline))


# ------------------------------------------------------------------ clone
def prepara_clone() -> tuple[str, list[str]]:
    """Ramo pulito da origin/main con i tre file. Restituisce (baseline, errori)."""
    try:
        git("fetch", "--quiet", "origin", "main")
    except (RuntimeError, subprocess.SubprocessError) as e:
        return "", [f"clone: non riesco a leggere main dal SIK su GitHub ({str(e)[:200]}). Riprova tra poco."]
    base = baseline_locale()
    err = controlli_statici(base)
    if err:
        return base, err
    git("checkout", "--quiet", "--force", "-B", RAMO, "origin/main")
    git("clean", "--quiet", "-fd", "docs")
    rec = json.loads(BOZZA_RECORD.read_text(encoding="utf-8"))
    (REPO / REL_RECORD).write_bytes(
        (json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    scheda = BOZZA_SCHEDA.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip() + "\n"
    (REPO / REL_SCHEDA).write_bytes(scheda.encode("utf-8"))
    for opzione in ("--write-index", "--check-index"):
        p = subprocess.run([sys.executable, "scripts/validate_agent_registry.py", opzione], cwd=REPO,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                           env=dict(os.environ, PYTHONUTF8="1"))
        if opzione == "--write-index":       # su Windows il validatore scrive fine riga CRLF: nel SIK e' LF
            idx = REPO / REL_INDICE
            idx.write_bytes(idx.read_bytes().replace(b"\r\n", b"\n"))
        if p.returncode != 0:
            return base, [f"validatore ufficiale ({opzione}): {(p.stderr or p.stdout).strip()[:600]}"]
    cambiati = sorted(r.split(maxsplit=1)[1].strip().strip('"')
                      for r in git("status", "--porcelain", "-uall").splitlines() if r.strip())
    if cambiati != sorted(TRE_FILE):
        return base, [f"clone: i file cambiati devono essere solo {sorted(TRE_FILE)}, invece sono {cambiati}"]
    num = git("diff", "--numstat", "--", REL_INDICE).split()
    if num[:2] != ["1", "0"]:
        return base, [f"clone: l'indice deve cambiare di una sola riga aggiunta, invece: {' '.join(num[:2])}"]
    return base, []


def _stampa_errori(err: list[str]) -> int:
    print(f"VERIFICA NON SUPERATA: {len(err)} errori nel record o nella scheda composti.")
    for i, e in enumerate(err[:40], 1):
        print(f"{i}. {e}")
    print("Non puoi correggerli da solo: fermati e riferisci questi errori al Moderatore.")
    return 1


def cmd_verifica() -> int:
    ESITO_VERIFICA.unlink(missing_ok=True)
    acc, righe, mancano = raccogli()
    if mancano:
        return stampa_domande(acc, righe, mancano)
    base, err = prepara_clone()
    if err:
        return _stampa_errori(err)
    esito = {"ok": True, "quando": time.strftime("%Y-%m-%d %H:%M:%S"), "node_id": NODE_ID, "baseline_main": base,
             "ramo": RAMO, "record_sha256": sha(BOZZA_RECORD), "scheda_sha256": sha(BOZZA_SCHEDA),
             "file_nel_clone": list(TRE_FILE)}
    ESITO_VERIFICA.write_text(json.dumps(esito, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("VERIFICA SUPERATA.")
    print(f"- record e scheda rispettano le regole; validatore ufficiale: --write-index e --check-index a posto")
    print(f"- nel clone del SIK cambiano solo: {', '.join(TRE_FILE)}")
    print(f"- esito scritto in ESITO_VERIFICA.json (baseline {base[:12]})")
    print(f"- record e scheda composti: bozza/{BOZZA_RECORD.name} e bozza/{BOZZA_SCHEDA.name} (rileggili)")
    print("Le risposte sono complete: non scrivere altri file.")
    print("Prossimo passo: riferisci al Moderatore e chiudi il compito. La pubblicazione e' una fase distinta: "
          "parte solo dopo il nulla osta del Moderatore.")
    return 0


def _verifica_valida() -> dict | None:
    try:
        e = json.loads(ESITO_VERIFICA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if (e.get("ok") is True and e.get("record_sha256") == sha(BOZZA_RECORD)
            and e.get("scheda_sha256") == sha(BOZZA_SCHEDA)):
        return e
    return None


def _nulla_osta() -> bool:
    try:
        n = json.loads(NULLA_OSTA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (n.get("record_sha256") == sha(BOZZA_RECORD) and n.get("scheda_sha256") == sha(BOZZA_SCHEDA)
            and bool(n.get("rilasciato_da")))


def corpo_pr(rec: dict) -> str:
    funz = "\n".join(f"  - {f['label']} — output: {f['output']} — limiti: {f['limits']}" for f in rec["functions"])
    return f"""<!-- Registrazione documentale di un'istanza agentica SIK: docs/agents/REGISTRATION.md -->

## Nodo proposto

- `node_id`: `{rec['node_id']}`
- Nome / ambiente / operatore responsabile: {rec['display_name']} / {rec['environment']} / {rec['operator']['accountable']}
- Funzione (`afferent|efferent|associative|regulatory`) e ruoli: `{rec['function']}`; {', '.join(rec['roles'])}
- Funzioni assegnate (output atteso e limiti per ciascuna):
{funz}

## Stato dichiarato

- [x] `documentary: proposed`, `nauth_stage: NA0`, `technical_admission: not_admitted`
- [x] `depth_granted: null`, `capabilities_granted: []`, nessun handle/sessione/trattato
- [x] Evidenze classificate; ciò che non è verificato è dichiarato esplicitamente
- [x] Nessun segreto, token, chiave, dato personale o endpoint privato (repo pubblico)
- [x] `python3 scripts/validate_agent_registry.py --write-index` eseguito; indice rigenerato, non editato a mano

## File in questa PR (solo questi)

- [x] `{REL_RECORD}`
- [x] `{REL_SCHEDA}` (scheda narrativa)
- [x] `{REL_INDICE}` (rigenerato)

## Decisione richiesta al fondatore

Registrazione documentale ed eventuale mandato consultivo/proposal-only.
Questa PR non chiede e non produce ammissione tecnica, depth, capability,
sessioni, trattati o contatti: quelli richiedono decisione separata e gate SIK.

Record e scheda sono stati scritti dallo swarm locale; verifica, commit e invio del ramo sono passati dallo
strumento di registrazione del Moderatore.
"""


def cmd_pubblica() -> int:
    if not BOZZA_RECORD.is_file() or not BOZZA_SCHEDA.is_file() or _verifica_valida() is None:
        print("PUBBLICAZIONE NON ESEGUITA: manca una verifica superata sui file di adesso.")
        print("Esegui prima: python sik_nodo.py verifica")
        return 1
    if not _nulla_osta():
        print("PUBBLICAZIONE NON ESEGUITA: manca il nulla osta del Moderatore per questi file.")
        print("Non e' un errore da correggere: fermati qui, non modificare nulla e riferisci al Moderatore che "
              "la bozza verificata aspetta il suo nulla osta.")
        return 1
    base, err = prepara_clone()
    if err:
        return _stampa_errori(err)
    if _verifica_valida() is None or not _nulla_osta():
        print("PUBBLICAZIONE NON ESEGUITA: le risposte sono cambiate dopo la verifica e il nulla osta. Fermati e "
              "riferisci al Moderatore.")
        return 1
    remoto = git("ls-remote", "--heads", "origin", RAMO)
    if remoto:
        print(f"PUBBLICAZIONE NON ESEGUITA: sul SIK esiste gia' il ramo {RAMO} ({remoto.split()[0][:12]}).")
        print("Non forzare e non cambiare nome al ramo: fermati e riferisci al Moderatore.")
        return 1
    git("add", "--", *TRE_FILE)
    in_commit = sorted(git("diff", "--cached", "--name-only").splitlines())
    if in_commit != sorted(TRE_FILE):
        print(f"PUBBLICAZIONE NON ESEGUITA: nel commit entrerebbero {in_commit}. Fermati e riferisci al Moderatore.")
        return 1
    git("commit", "--quiet", "-m", MESSAGGIO_COMMIT)
    commit = git("rev-parse", "HEAD")
    try:
        git("push", "--quiet", "origin", f"{RAMO}:refs/heads/{RAMO}")
    except (RuntimeError, subprocess.SubprocessError) as e:
        print(f"PUBBLICAZIONE NON RIUSCITA: l'invio del ramo non e' passato ({str(e)[:300]}).")
        print("Non riprovare con altri comandi: fermati e riferisci al Moderatore.")
        return 1
    visto = git("ls-remote", "--heads", "origin", RAMO).split()
    if not visto or visto[0] != commit:
        print("PUBBLICAZIONE DA CONTROLLARE: il ramo inviato non risulta sul SIK con il commit atteso. Fermati e "
              "riferisci al Moderatore.")
        return 1
    rec = json.loads(BOZZA_RECORD.read_text(encoding="utf-8"))
    CORPO_PR.write_text(corpo_pr(rec), encoding="utf-8", newline="\n")
    esito = {"ok": True, "quando": time.strftime("%Y-%m-%d %H:%M:%S"), "ramo": RAMO, "commit": commit,
             "baseline_main": base, "file": list(TRE_FILE),
             "confronto": f"{REMOTO}/compare/main...{RAMO}", "pull_request": None,
             "nota": "La pull request la apre il Moderatore; il merge lo decide il fondatore."}
    ESITO_PUBBLICAZIONE.write_text(json.dumps(esito, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("PUBBLICAZIONE ESEGUITA.")
    print(f"- ramo {RAMO} inviato al SIK, commit {commit}")
    print(f"- file nel commit: {', '.join(TRE_FILE)}")
    print("- esito in ESITO_PUBBLICAZIONE.json, testo della pull request in PR_CORPO.md")
    print("Hai finito: NON aprire la pull request, NON fare merge, NON eseguire altri comandi. Riferisci al "
          "Moderatore il ramo e il commit: la pull request la apre lui, il merge lo decide il fondatore.")
    return 0


def cmd_stato() -> int:
    print(f"Nodo: {NODE_ID} | ramo previsto: {RAMO}")
    acc = _leggi(ACCETTATE)
    manc = [k for k in DOMANDE if k not in acc]
    print(f"- risposte accettate: {len(DOMANDE) - len(manc)} di {len(DOMANDE)}"
          + (f"; mancano le chiavi: {', '.join(manc)}" if manc else ""))
    for p in (BOZZA_RECORD, BOZZA_SCHEDA):
        print(f"- bozza/{p.name} (lo compone lo strumento): {'presente' if p.is_file() else 'non ancora composto'}")
    try:
        print(f"- main del SIK nel clone locale: {baseline_locale()}")
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        print(f"- clone del SIK non leggibile: {str(e)[:160]}")
    ok = BOZZA_RECORD.is_file() and BOZZA_SCHEDA.is_file() and _verifica_valida() is not None
    print(f"- verifica superata sui file di adesso: {'SI' if ok else 'NO'}")
    print(f"- nulla osta del Moderatore: {'SI' if ok and _nulla_osta() else 'NO'}")
    print(f"- pubblicazione eseguita: {'SI' if ESITO_PUBBLICAZIONE.is_file() else 'NO'}")
    return 0


def main(argv: list[str]) -> int:
    comandi = {"stato": cmd_stato, "verifica": cmd_verifica, "pubblica": cmd_pubblica}
    if len(argv) != 1 or argv[0] not in comandi:
        print("Uso: python sik_nodo.py stato | verifica | pubblica")
        return 2
    try:
        return comandi[argv[0]]()
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        print(f"ERRORE dello strumento ({type(e).__name__}): {str(e)[:500]}")
        print("Non e' un errore dei tuoi file: fermati e riferisci al Moderatore questo messaggio.")
        return 3

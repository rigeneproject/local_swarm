"""FA-02: figura proattiva in sola proposta (area «Rete di default»).

A swarm fermo l'area rilegge cio' che e' successo (esiti dei progetti, compiti in memoria, fatti contati nel registro
eventi, proposte gia' decise) e scrive PROPOSTE per il Moderatore, di due tipi:
  swarm     un miglioramento di struttura o funzioni dello swarm, con il modo di misurarne l'effetto;
  progetto  un nuovo progetto scientifico o tecnologico per la cartella condivisa, con la consegna gia' scritta.

Cosa NON fa: non avvia compiti, non scrive nel workspace, non tocca codice o configurazione. Una proposta diventa
qualcosa solo quando il Moderatore la approva dall'interfaccia (regola di plasticita' del documento).

Il modello vede solo il riassunto costruito qui (digest), dove ogni fatto ha un identificativo: P:<progetto>,
C:<n> compito, E:<n> fatto dal registro eventi, R:<id> proposta gia' fatta. Una proposta che non cita almeno un
identificativo esistente viene scartata da validate(): il controllo e' nel codice, non nel prompt.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from pathlib import Path

from . import projects

AREA = "Rete di default"
TYPES = ("swarm", "progetto")

# nome: (default, minimo, massimo)
LIMITS = {
    "max_proposte": (3, 1, 6),            # proposte accettate per ciclo
    "budget_s": (240, 30, 1800),          # tempo massimo della chiamata al modello
    "budget_j": (40000, 1000, 1000000),   # energia GPU massima del ciclo (lorda, caricamento compreso)
    "num_predict": (2200, 200, 8000),
    "temperature": (0.7, 0.0, 1.5),
    "intervallo_h": (6.0, 0.05, 720.0),   # tempo minimo tra due cicli
    "max_in_attesa": (6, 1, 50),          # con cosi' tante proposte non decise non se ne scrivono altre
    "digest_chars": (7000, 1000, 20000),
    "sessioni": (4, 1, 30),               # registri eventi recenti da rileggere
}


class ProposalError(ValueError):
    pass


def settings(params: dict | None) -> dict:
    raw = params if isinstance(params, dict) else {}
    out = {"profile": raw.get("profile") if isinstance(raw.get("profile"), str) else "Coder"}
    for k, (dflt, lo, hi) in LIMITS.items():
        v = raw.get(k, dflt)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            v = dflt
        out[k] = type(dflt)(v)
    return out


# ------------------------------------------------------------------ riassunto dei fatti
def recent_events(sess_dir: Path, n_files: int, max_lines: int = 30000) -> list[dict]:
    files = sorted(Path(sess_dir).glob("events_*.jsonl"), key=lambda p: p.stat().st_mtime)[-n_files:]
    out: list[dict] = []
    for p in files:
        try:
            lines = p.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for line in lines[-max_lines:]:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                out.append(rec)
    return out


def event_facts(events: list[dict]) -> list[str]:
    """Fatti contati dal registro eventi, uno per riga. Solo conteggi: nessun testo libero dei modelli."""
    facts: list[str] = []
    by = Counter(e.get("ev") for e in events)
    turns = [e for e in events if e.get("ev") == "turn"]
    if turns:
        per: dict[str, list[float]] = {}
        for t in turns:
            per.setdefault(str(t.get("agent", "?")).split("/")[-1], []).append(t.get("seconds") or 0)
        facts.append("Turni: " + ", ".join(f"{a} {len(v)} (media {sum(v) / len(v):.0f} s)" for a, v in sorted(per.items())))
        if by.get("model"):
            facts.append(f"Scambi di modello: {by['model']} in {len(turns)} turni "
                         f"({len(turns) / by['model']:.1f} turni per scambio; ogni scambio costa circa 20 s)")
    every = [e for e in events if e.get("ev") == "gate"]
    gates = [e for e in every if (e.get("motivo") or "fatto") == "fatto"]     # I-49: gli altri non rispondono a un [FATTO]
    late = [e for e in every if e.get("motivo") == "fine compito" and e.get("projects")]
    if late:
        facts.append(f"Compiti fermati senza [FATTO] e controllati lo stesso: {len(late)}, di cui "
                     f"{sum(1 for e in late if e.get('ok'))} con tutti i test superati")
    if gates:
        ko = [e for e in gates if not e.get("ok")]
        where = sorted({p for e in ko for p in (e.get("projects") or [])})
        facts.append(f"Controllo automatico dei test: {len(gates) - len(ko)} superati, {len(ko)} respinti"
                     + (f" (respinti: {', '.join(where)})" if where else ""))
        short = [e for e in ko if e.get("runs") and all(r.get("failed") == 0 and r.get("errors") == 0
                                                         for r in e["runs"]) and not e.get("missing")
                 and not e.get("shrunk") and not e.get("refused")]
        if short:
            facts.append(f"In {len(short)} controlli respinti tutti i test eseguiti passavano: il controllo ha trovato "
                         "piu' funzioni test_ nei file di quante unittest ne abbia eseguite, e il messaggio agli agenti "
                         "non dice in quale file")
    ends = Counter(e.get("esito") for e in events if e.get("ev") == "note" and e.get("text") == "fine compito")
    if ends:
        facts.append("Esiti dei compiti: " + ", ".join(f"{k} {v}" for k, v in ends.most_common()))
    stops = Counter((e.get("stop") or e.get("tool_loop")) for e in events
                    if e.get("ev") == "selection" and (e.get("stop") or e.get("tool_loop")))
    for why, n in stops.most_common(3):
        facts.append(f"Selezione ha fermato {n} volte: {str(why)[:140]}")
    am = [e for e in events if e.get("ev") == "amigdala"]
    if am:
        fin = Counter(e.get("final") for e in am)
        over = [e for e in am if e.get("rule") == "ALLOW" and e.get("llm") == "BLOCK"]
        line = "Amigdala: " + ", ".join(f"{k} {v}" for k, v in fin.most_common()) + f" su {len(am)} comandi"
        if over:
            ex = "; ".join(sorted({str(e.get("command"))[:60] for e in over})[:2])
            line += f". In {len(over)} casi la regola dava ALLOW e il parere del modello BLOCK (es. {ex})"
        facts.append(line)
    if by.get("dropped"):
        facts.append(f"Messaggi scartati dal connettoma: {by['dropped']}")
    en = [e.get("net_j") for e in events if e.get("ev") == "energia" and e.get("net_j") is not None]
    if en:
        facts.append(f"Energia GPU netta per compito: media {sum(en) / len(en) / 1000:.1f} kJ su {len(en)} compiti")
    cpm = [e for e in events if e.get("ev") == "cpm" and e.get("agree") is not None]
    if cpm:
        no = sum(1 for e in cpm if e.get("agree") is False)
        facts.append(f"CPM01 (in osservazione): {no} pareri diversi dalla scelta reale su {len(cpm)}")
    demand = [e for e in events if e.get("ev") == "turn_demand" and e.get("D") is not None]
    if demand:
        d = demand[-1]
        facts.append(f"Domanda di turni stimata per i compiti {d.get('label')}: {d['D']:.1f} (limite attuale nei compiti: "
                     "vedi 'limite turni' negli esiti)")
    return facts


def _one(text: str, n: int) -> str:
    return " ".join(str(text or "").split())[:n]


def digest(outcomes: dict, episodes: list[dict], events: list[dict], proposals: list[dict],
           project_names: list[str], limit: int = 7000) -> tuple[str, dict[str, str]]:
    """(testo per il modello, fonti). Le fonti sono {identificativo: riga}: servono a validate() e all'interfaccia."""
    src: dict[str, str] = {}
    parts: list[tuple[str, list[str]]] = []

    rows = []
    for name, o in sorted(outcomes.items(), key=lambda kv: kv[1].get("ts") or 0, reverse=True)[:14]:
        v = o.get("verified")
        test = "test superati" if v is True else "test NON superati" if v is False else "chiuso senza verdetto dei test"
        sid = f"P:{name}"
        src[sid] = f"progetto {name}: {o.get('esito')}, {test}, {o.get('turni')} turni, {o.get('secondi')} s"
        rows.append(f"[{sid}] {src[sid]}")
    parts.append(("ESITI DEI PROGETTI (cartella condivisa)", rows))

    rows = []
    for i, f in enumerate(event_facts(events), 1):
        sid = f"E:{i}"
        src[sid] = f
        rows.append(f"[{sid}] {f}")
    parts.append(("FATTI CONTATI NEL REGISTRO EVENTI (sessioni recenti)", rows))

    rows = []
    for i, ep in enumerate(reversed(episodes[-8:]), 1):
        sid = f"C:{i}"
        task = _one(ep.get("task"), 600)
        m = re.search(r"Progetto «([^»]+)»", task)
        what = f"progetto {m.group(1)}" if m else _one(task, 150)
        src[sid] = (f"compito del {ep.get('date', '?')}: {what}; esito {ep.get('outcome')}; "
                    f"{ep.get('seconds')} s; file toccati {len(ep.get('files') or [])}")
        rows.append(f"[{sid}] {src[sid]}")
    parts.append(("ULTIMI COMPITI IN MEMORIA", rows))

    rows = []
    for p in proposals[-20:]:
        sid = f"R:{p.get('id')}"
        nota = f" (nota del Moderatore: {_one(p.get('nota'), 120)})" if p.get("nota") else ""
        stato = {"nuova": "in attesa di decisione"}.get(p.get("stato"), p.get("stato"))
        src[sid] = f"proposta {stato}, tipo {p.get('tipo')}: {_one(p.get('titolo'), 110)}{nota}"
        rows.append(f"[{sid}] {src[sid]}")
    parts.append(("PROPOSTE GIA' FATTE (non ripeterle)", rows))

    head = ("Progetti gia' presenti nella cartella condivisa (non riproporli): "
            + (", ".join(sorted(project_names)) or "nessuno"))
    out = [head]
    budget = max(400, limit - len(head))
    share = budget // max(1, sum(1 for _, r in parts if r))
    for title, rows in parts:
        if not rows:
            continue
        block, used = [], 0
        for r in rows:
            if used + len(r) + 1 > share and block:
                break
            block.append(r)
            used += len(r) + 1
        for r in rows[len(block):]:          # una fonte tagliata dal testo non e' citabile
            src.pop(r[1:r.index("]")], None)
        out.append(f"\n{title}:\n" + "\n".join(block))
    return "\n".join(out), src


SYSTEM = (
    "Sei la RETE DI DEFAULT dello swarm: l'area che, quando lo swarm e' fermo, rilegge cio' che e' successo e "
    "propone al Moderatore che cosa fare dopo. Non esegui nulla e non usi strumenti: scrivi solo proposte, che il "
    "Moderatore approva, modifica o rifiuta.\n"
    "Due tipi di proposta:\n"
    "- \"swarm\": un miglioramento della struttura o delle funzioni dello swarm (regole, controlli, limiti, prompt "
    "delle aree, interfaccia), che risolve un problema visibile nei fatti. Deve dire come si misura se ha funzionato.\n"
    "- \"progetto\": un nuovo progetto di ambito scientifico o tecnologico che lo swarm puo' svolgere nella cartella "
    "condivisa: solo Python con la libreria standard, senza rete e senza dati esterni, verificabile con test "
    "unittest. La difficolta' va scelta guardando gli esiti: cita l'esito o il compito che mostra che lo swarm e' "
    "pronto per quel livello, oppure la lacuna che il progetto esercita.\n"
    "Regole:\n"
    "1. Ogni proposta cita in \"fonti\" almeno un identificativo tra parentesi quadre dei fatti (es. P:saldo, E:3, "
    "C:2, R:p004): e' il fatto da cui nasce. Senza una fonte esistente la proposta viene scartata.\n"
    "2. Non ripetere proposte gia' fatte e non riproporre quelle rifiutate. Non proporre progetti gia' presenti.\n"
    "3. Niente proposte generiche: scrivi che cosa cambiare o costruire in modo che si possa fare domani.\n"
    "4. Scrivi in italiano. Rispondi SOLO con un oggetto JSON di questa forma:\n"
    "{\"proposte\": [\n"
    " {\"tipo\": \"swarm\", \"titolo\": \"...\", \"motivo\": \"...\", \"fonti\": [\"E:2\"], "
    "\"modifica\": \"che cosa cambiare e dove\", \"misura\": \"come si verifica che ha funzionato\"},\n"
    " {\"tipo\": \"progetto\", \"titolo\": \"...\", \"motivo\": \"...\", \"fonti\": [\"P:saldo\"], "
    "\"cartella\": \"nome_in_minuscolo\", \"consegna\": \"testo completo della consegna: che cosa costruire, quali "
    "file e funzioni, casi limite, e che i test unittest in test_*.py devono passare con python -m unittest\"}\n"
    "]}"
)


def build_messages(digest_text: str, n: int) -> list[dict]:
    ask = (f"Fatti a disposizione:\n\n{digest_text}\n\nScrivi {n} proposte"
           + (", almeno una di tipo \"swarm\" e almeno una di tipo \"progetto\"" if n >= 2 else "")
           + ". Solo il JSON.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": ask}]


# ------------------------------------------------------------------ lettura e controllo della risposta
def parse(text: str) -> list[dict]:
    """Proposte dalla risposta del modello; tollera recinti di codice e testo attorno al JSON. Mai eccezioni."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(text or "").strip())
    data = None
    for a, b in (("", ""), ("{", "}"), ("[", "]")):
        chunk = t
        if a:
            i, j = t.find(a), t.rfind(b)
            if i < 0 or j <= i:
                continue
            chunk = t[i:j + 1]
        try:
            data = json.loads(chunk)
            break
        except ValueError:
            continue
    if isinstance(data, dict):
        data = data.get("proposte", data.get("proposals", [data] if "titolo" in data else []))
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


def _norm(title: str) -> str:
    return " ".join(re.findall(r"[a-z0-9àèéìòù]+", str(title).lower()))


_STOP = {"del", "dei", "della", "delle", "dello", "degli", "per", "con", "una", "nel", "nella", "nei", "nelle", "che",
         "sul", "sulla", "tra", "fra", "gli", "dal", "dalla", "alla", "allo", "agli", "alle", "the", "and"}


def _same(a: str, b: str) -> bool:
    """Stesso titolo, o quasi: stesse parole di contenuto (indice di Jaccard >= 0.8). Il confronto e' sulle parole,
    non sui caratteri: "area del cerchio" e "area del triangolo" sono proposte diverse anche se si somigliano."""
    if not a or not b:
        return False
    if a == b:
        return True
    wa, wb = ({w for w in t.split() if len(w) >= 3 and w not in _STOP} for t in (a, b))
    return min(len(wa), len(wb)) >= 2 and len(wa & wb) / len(wa | wb) >= 0.8


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", str(text or "").lower().strip())
    s = re.sub(r"_+", "_", s).strip("_")[:40].rstrip("_")
    return s if projects.NAME.match(s) else ""


def _canon(sid, known: dict[str, str]) -> str | None:
    s = re.sub(r"\s+", "", str(sid)).strip("[]")
    m = re.match(r"^([PECRpecr]):?(.+)$", s)
    if not m:
        return None
    return known.get(f"{m.group(1).upper()}:{m.group(2).lower()}")


def validate(items: list[dict], sources: dict[str, str], existing: list[dict], project_names: list[str],
             limit: int = 3) -> tuple[list[dict], list[dict]]:
    """(accettate, scartate con il motivo). Regole nel codice: tipo, fonte esistente, niente doppioni, campi
    completi; per un progetto anche nome di cartella valido e libero."""
    known = {k.split(":", 1)[0].upper() + ":" + k.split(":", 1)[1].lower(): k for k in sources}
    titles = [_norm(p.get("titolo", "")) for p in existing]
    taken = {n.lower() for n in project_names} | {str(p.get("cartella", "")).lower() for p in existing
                                                   if p.get("tipo") == "progetto" and p.get("stato") != "rifiutata"}
    ok: list[dict] = []
    bad: list[dict] = []

    def text(d, key, n):
        v = d.get(key)
        return " ".join(v.split())[:n] if isinstance(v, str) else ""

    for it in items:
        titolo = text(it, "titolo", 120)

        def no(why):
            bad.append({"titolo": titolo or "(senza titolo)", "perche": why})

        tipo = str(it.get("tipo", "")).strip().lower()
        if tipo not in TYPES:
            no(f"tipo non valido: {str(it.get('tipo'))[:30]}")
            continue
        if len(titolo) < 8:
            no("titolo mancante")
            continue
        motivo = text(it, "motivo", 600)
        if len(motivo) < 20:
            no("motivo mancante")
            continue
        raw = it.get("fonti") if isinstance(it.get("fonti"), list) else [it.get("fonti")]
        fonti = []
        for f in raw:
            c = _canon(f, known) if isinstance(f, (str, int)) else None
            if c and c not in fonti:
                fonti.append(c)
        if not fonti:
            no("nessuna fonte esistente tra i fatti dati")
            continue
        nt = _norm(titolo)
        if any(_same(nt, t) for t in titles):
            no("gia' proposta (titolo quasi uguale a una proposta esistente o di questo ciclo)")
            continue
        rec = {"tipo": tipo, "titolo": titolo, "motivo": motivo, "fonti": fonti[:6]}
        if tipo == "progetto":
            consegna = it.get("consegna") if isinstance(it.get("consegna"), str) else ""
            consegna = consegna.strip()[:3000]
            if len(consegna) < 120:
                no("consegna del progetto mancante o troppo corta per lavorarci")
                continue
            cartella = _slug(it.get("cartella")) or _slug(titolo)
            if not cartella:
                no("nome di cartella non valido")
                continue
            if cartella in taken:
                no(f"la cartella '{cartella}' esiste gia' o e' gia' proposta")
                continue
            taken.add(cartella)
            rec.update(cartella=cartella, consegna=consegna)
        else:
            modifica, misura = text(it, "modifica", 900), text(it, "misura", 500)
            if len(modifica) < 20:
                no("manca che cosa cambiare")
                continue
            if len(misura) < 15:
                no("manca come misurare l'effetto (regola di plasticita')")
                continue
            rec.update(modifica=modifica, misura=misura)
        if len(ok) >= limit:
            no("oltre il massimo di proposte per ciclo")
            continue
        titles.append(nt)
        ok.append(rec)
    return ok, bad


# ------------------------------------------------------------------ registro delle proposte
EDITABLE = {"progetto": {"titolo": 120, "cartella": 40, "consegna": 3000},
            "swarm": {"titolo": 120, "modifica": 900, "misura": 500}}


class ProposalStore:
    """memory/proposte.json: proposte con il loro stato (nuova, approvata, rifiutata) e i cicli che le hanno scritte."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = {"version": 1, "seq": 0, "items": [], "cycles": []}
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("items"), list) and isinstance(d.get("cycles", []), list):
                self.data.update(seq=int(d.get("seq", 0)), items=d["items"], cycles=d.get("cycles", []))
        except (OSError, ValueError, TypeError):
            pass

    def save(self) -> bool:
        tmp = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.path)
            return True
        except OSError:
            return False

    def items(self) -> list[dict]:
        return self.data["items"]

    def get(self, pid: str) -> dict | None:
        return next((p for p in self.data["items"] if p.get("id") == pid), None)

    def pending(self) -> list[dict]:
        return [p for p in self.data["items"] if p.get("stato") == "nuova"]

    def add_cycle(self, rec: dict) -> str:
        cid = f"c{len(self.data['cycles']) + 1:03d}"
        self.data["cycles"].append(dict(rec, id=cid))
        self.data["cycles"] = self.data["cycles"][-300:]
        self.save()
        return cid

    def add(self, items: list[dict], cycle: str | None, sources: dict[str, str] | None = None) -> list[dict]:
        out = []
        for it in items:
            self.data["seq"] += 1
            rec = dict(it, id=f"p{self.data['seq']:03d}", stato="nuova", ts=round(time.time(), 1), ciclo=cycle)
            if sources:   # il testo della fonte com'era al momento della proposta
                rec["fonti_testo"] = {f: sources[f] for f in it.get("fonti", []) if f in sources}
            self.data["items"].append(rec)
            out.append(rec)
        self.save()
        return out

    def decide(self, pid: str, stato: str, note: str = "", edit: dict | None = None) -> dict:
        p = self.get(pid)
        if p is None:
            raise ProposalError(f"proposta {str(pid)[:20]} non trovata")
        if p.get("stato") != "nuova":
            raise ProposalError(f"la proposta {pid} e' gia' {p.get('stato')}")
        if stato not in ("approvata", "rifiutata"):
            raise ProposalError("decisione non valida")
        changed = False
        for k, n in EDITABLE[p["tipo"]].items():
            v = (edit or {}).get(k)
            if isinstance(v, str) and v.strip() and v.strip()[:n] != p.get(k):
                if k == "cartella" and not projects.NAME.match(v.strip()):
                    raise ProposalError("nome di cartella non valido: solo minuscole, cifre e _, da 2 a 40 caratteri")
                p[k] = v.strip()[:n]
                changed = True
        if changed:
            p["modificata"] = True
        p.update(stato=stato, nota=" ".join(str(note or "").split())[:300], deciso_ts=round(time.time(), 1))
        self.save()
        return p

    def last_cycle_ts(self) -> float | None:
        """Ultimo ciclo che conta per l'intervallo: uno interrotto (Stop, chiusura del server) non conta."""
        return max((c.get("ts") or 0 for c in self.data["cycles"] if c.get("esito") != "interrotto"), default=None)

    def stats(self) -> dict:
        st = Counter(p.get("stato") for p in self.data["items"])
        a, r = st.get("approvata", 0), st.get("rifiutata", 0)
        return {"nuove": st.get("nuova", 0), "approvate": a, "rifiutate": r,
                "utili_pct": round(100 * a / (a + r)) if a + r else None, "cicli": len(self.data["cycles"])}


def due(store: ProposalStore, s: dict, now: float) -> tuple[bool, str]:
    """E' ora di un ciclo autonomo? No se il Moderatore ha gia' abbastanza proposte da decidere, o se e' presto."""
    n = len(store.pending())
    if n >= s["max_in_attesa"]:
        return False, f"{n} proposte aspettano una decisione: nessun nuovo ciclo finche' restano {s['max_in_attesa']} o piu'"
    last = store.last_cycle_ts()
    if last is not None:
        wait = s["intervallo_h"] * 3600 - (now - last)
        if wait > 0:
            return False, f"prossimo ciclo di proposte tra {int(wait // 3600)} h {int(wait % 3600 // 60)} min"
    return True, ""

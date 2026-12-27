"""Contratto di nodo (FH-01): che cosa un componente puo' ricevere, mandare e fare, e con quale bilancio.

Ogni area di brain.json dichiara un "contract"; i contratti fanno parte del genoma (F2-13) e ne cambiano l'impronta.
Un'area senza contratto, o con un contratto malformato o incoerente con il resto del file, non parte: check() da'
l'elenco degli errori e Brain si rifiuta di nascere.

Campi (tutti obbligatori):
  tipo        llm | regole | sfondo | interfaccia | inattiva  (formule | connettore | organo | ambiente sono
              previsti dalla specifica ma non hanno ancora un motore: arrivano con FO-01..FO-04 e FA-04)
  ingressi    tipi di messaggio che il nodo accetta
  uscite      {destinatario: [tipi di messaggio]} che il nodo puo' mandare
  operazioni  cio' che il nodo puo' fare: strumenti per le aree con un modello, servizi del server per quelle a regole
  limiti      bilancio di un turno: secondi, token generati, joule netti della GPU
  prova       "test" = l'esito dichiarato vale solo con il controllo dei test; "nessuna" = il nodo non dichiara esiti
  violazione  "segnala" = avviso al Moderatore; "ferma" = in piu' il compito si ferma

Che cosa succede a un nodo che esce dal contratto:
- un messaggio fuori contratto (destinatario o tipo non previsti, tipo non accettato da chi riceve) viene scartato
  dal bus e registrato;
- un'operazione fuori contratto non viene eseguita ed e' registrata;
- un turno oltre il bilancio e' registrato a turno finito (non si puo' disfare).
In tutti e tre i casi l'evento e' `contract_violation` e la reazione e' quella del campo "violazione".
Verso il Moderatore `signal` ed `error` passano sempre: un nodo puo' sempre chiedere aiuto o segnalare un errore.
Un messaggio dentro la stessa area e' sempre ammesso, come nel connettoma.
"""
from __future__ import annotations

from . import envelope
from .connectome import MODERATORE, Connectome

STRUMENTI = ("list_dir", "read_file", "write_file", "edit_file", "search_files", "run_command", "istruzione")
COLLAUDO = ("bozza", "correggi", "rileggi", "prova")      # FA-16: strumenti del Collaudatore, su bozze in memoria
SERVIZI = ("llm", "memory", "amigdala", "stats", "unload", "ws_signature", "loaded_model", "test_gate", "tell",
           "advisor")
PROVE = ("test", "nessuna")
REAZIONI = ("segnala", "ferma")
BILANCI = ("secondi", "token", "joule")
SEMPRE_AL_MODERATORE = ("signal", "error")
CAMPI = ("tipo", "ingressi", "uscite", "operazioni", "limiti", "prova", "violazione")
# tipo -> kind dell'area in brain.json, operazioni tra cui scegliere (None = nomi liberi), bilanci obbligatori
TIPI = {
    "llm":         {"kind": "llm", "operazioni": STRUMENTI, "bilanci": ("secondi", "token", "joule")},
    "regole":      {"kind": "deterministic", "operazioni": SERVIZI, "bilanci": ()},
    "sfondo":      {"kind": "background", "operazioni": STRUMENTI, "bilanci": ("secondi", "joule")},
    "interfaccia": {"kind": "interface", "operazioni": STRUMENTI, "bilanci": ("secondi", "token", "joule")},
    "collaudo":    {"kind": "acceptance", "operazioni": COLLAUDO, "bilanci": ("secondi", "token", "joule")},
    "inattiva":    {"kind": "inactive", "operazioni": (), "bilanci": ()},
    "formule":     {"kind": None, "operazioni": None, "bilanci": ("secondi",)},
    "connettore":  {"kind": None, "operazioni": None, "bilanci": ("secondi",)},
    "organo":      {"kind": None, "operazioni": None, "bilanci": ("secondi",)},
    "ambiente":    {"kind": None, "operazioni": None, "bilanci": ("secondi",)},
}
# che cosa mandano i gestori a regole di areas.py: il contratto lo deve prevedere, altrimenti il bus lo scarterebbe
USCITE_GESTORE = {"memoria": [(MODERATORE, "result")], "amigdala": [(MODERATORE, "result")],
                  "omeostasi": [(MODERATORE, "result")]}


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _names(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v) and len(v) == len(set(v))


def shape_errors(c, areas: list[str] | None = None) -> list[str]:
    """Errori di forma di un contratto, da solo. `areas` = nomi delle aree, per controllare i destinatari."""
    if not isinstance(c, dict):
        return ["il contratto non e' un oggetto"]
    errs = [f"campo sconosciuto '{k}'" for k in c if k not in CAMPI and not k.startswith("_")]
    errs += [f"manca il campo '{k}'" for k in CAMPI if k not in c]
    if errs:
        return errs
    tipo = c["tipo"]
    if tipo not in TIPI:
        return [f"tipo '{tipo}' non tra {tuple(TIPI)}"]
    spec = TIPI[tipo]
    if not _names(c["ingressi"]) or set(c["ingressi"]) - set(envelope.TYPES):
        errs.append(f"ingressi: serve un elenco senza ripetizioni di tipi di messaggio tra {envelope.TYPES}")
    if not isinstance(c["uscite"], dict):
        errs.append("uscite: serve un oggetto {destinatario: [tipi di messaggio]}")
    else:
        for dest, types in c["uscite"].items():
            if areas is not None and dest not in list(areas) + [MODERATORE]:
                errs.append(f"uscite: destinatario '{dest}' non dichiarato")
            if not _names(types) or not types or set(types) - set(envelope.TYPES):
                errs.append(f"uscite verso {dest}: serve un elenco non vuoto di tipi di messaggio")
    if not _names(c["operazioni"]):
        errs.append("operazioni: serve un elenco di nomi senza ripetizioni")
    elif spec["operazioni"] is not None:
        bad = sorted(set(c["operazioni"]) - set(spec["operazioni"]))
        if bad:
            errs.append(f"operazioni sconosciute per il tipo '{tipo}': {bad} (ammesse: {list(spec['operazioni'])})")
    if not isinstance(c["limiti"], dict):
        errs.append("limiti: serve un oggetto con i bilanci del turno")
    else:
        for k, v in c["limiti"].items():
            if k not in BILANCI:
                errs.append(f"limiti: bilancio sconosciuto '{k}' (ammessi: {BILANCI})")
            elif not _num(v) or v <= 0:
                errs.append(f"limiti.{k}: serve un numero maggiore di zero, non {v!r}")
        errs += [f"limiti: manca '{k}', obbligatorio per il tipo '{tipo}'" for k in spec["bilanci"]
                 if k not in c["limiti"]]
    if c["prova"] not in PROVE:
        errs.append(f"prova '{c['prova']}' non tra {PROVE}")
    if c["violazione"] not in REAZIONI:
        errs.append(f"violazione '{c['violazione']}' non tra {REAZIONI}")
    if tipo == "inattiva" and (c["ingressi"] or c["uscite"] or c["operazioni"] or c["limiti"]):
        errs.append("un'area inattiva non riceve, non manda, non fa operazioni e non ha bilancio")
    return errs


def _sends(area: dict) -> list[tuple[str, str, str]]:
    """(destinatario, tipo, perche') di tutto cio' che la configurazione dice che l'area manda."""
    out = [(r["to"], r["type"], f"route {r.get('when')}") for r in area.get("routes") or []]
    out += [(r["to"], r["type"], f"passthrough {t}") for t, r in (area.get("passthrough") or {}).items()]
    p = area.get("params") or {}
    if area.get("handler") == "talamo":
        dests = [p.get("fallback", "Esecutivo")] + [m.get("to") for m in (p.get("map") or {}).values()]
        out += [(d, "intent", "smistamento del Talamo") for d in dict.fromkeys(dests) if d]
    elif area.get("handler") == "inoltro":
        out.append((p.get("to"), p.get("type", "intent"), "inoltro"))
    out += [(d, t, f"gestore {area.get('handler')}") for d, t in USCITE_GESTORE.get(area.get("handler"), [])]
    return out


def check(cfg: dict, conn: Connectome | None = None) -> list[str]:
    """Errori dei contratti di un brain.json gia' valido nella struttura (aree, routes, connettoma)."""
    areas = {a["name"]: a for a in cfg.get("areas", [])}
    conn = conn or Connectome(list(areas), cfg.get("connectome", []))
    errs: list[str] = []
    ok: dict[str, dict] = {}
    for name, a in areas.items():
        c = a.get("contract")
        if c is None:
            errs.append(f"area {name}: manca il contratto (un componente senza contratto non parte)")
            continue
        bad = shape_errors(c, list(areas))
        if not bad and TIPI[c["tipo"]]["kind"] is None:
            bad = [f"il tipo '{c['tipo']}' e' previsto dalla specifica ma non ha ancora un motore"]
        elif not bad and TIPI[c["tipo"]]["kind"] != a.get("kind"):
            bad = [f"il tipo '{c['tipo']}' non e' quello di un'area di kind '{a.get('kind')}'"]
        errs += [f"area {name}: contratto: {e}" for e in bad]
        if not bad:
            ok[name] = c
    for name, c in ok.items():
        a = areas[name]
        for dest, types in c["uscite"].items():
            for t in types:
                admitted, why = conn.check({"from": name, "to": dest, "type": t})
                if not admitted:
                    errs.append(f"area {name}: il contratto prevede {t} verso {dest}, ma il connettoma no ({why})")
        for dest, t, why in _sends(a):
            if dest == MODERATORE and t in SEMPRE_AL_MODERATORE:
                continue
            if t not in c["uscite"].get(dest, ()):
                errs.append(f"area {name}: {why} manda {t} a {dest}, ma il contratto non lo prevede")
            elif dest in ok and dest != name and areas[dest].get("kind") != "inactive" and t not in ok[dest]["ingressi"]:
                errs.append(f"area {name}: {why} manda {t} a {dest}, che per contratto non lo accetta")
        if a.get("kind") == "llm":
            for g in (g for s in a.get("swarms", []) for g in s.get("agents", [])):
                if g.get("tools") is not None and set(g["tools"]) != set(c["operazioni"]):
                    errs.append(f"area {name}: gli strumenti dell'agente {g.get('name')} {sorted(g['tools'])} non "
                                f"sono le operazioni del contratto {sorted(c['operazioni'])}")
            done = any(r.get("when") == "done" for r in a.get("routes") or [])
            if done != (c["prova"] == "test"):
                errs.append(f"area {name}: chi puo' chiudere un compito (route 'done') deve avere prova 'test', "
                            "e solo lui")
        elif c["prova"] != "nessuna":
            errs.append(f"area {name}: solo un'area con un modello e la route 'done' dichiara esiti (prova 'test')")
        p = a.get("params") or {}
        for key, lim in (("budget_s", "secondi"), ("budget_j", "joule")):
            if key in p and c["limiti"].get(lim) != p[key]:
                errs.append(f"area {name}: limiti.{lim} del contratto ({c['limiti'].get(lim)}) diverso da "
                            f"params.{key} ({p[key]})")
    return errs


class Contracts:
    """I contratti di un cervello gia' controllato, per le domande che si fanno mentre lavora."""

    def __init__(self, cfg: dict):
        self.by = {a["name"]: a["contract"] for a in cfg["areas"]}

    def check_message(self, env: dict) -> tuple[bool, str, str | None]:
        """(ammesso, motivo, area che ha violato il contratto) per una busta gia' ammessa dal connettoma."""
        s, d, t = envelope.area_of(env["from"]), envelope.area_of(env["to"]), env["type"]
        if s == d or (d == MODERATORE and t in SEMPRE_AL_MODERATORE):
            return True, "", None
        if s != MODERATORE:
            c = self.by.get(s)
            if c is None:
                return False, f"{s} non ha un contratto", s
            if t not in c["uscite"].get(d, ()):
                return False, f"il contratto di {s} non prevede messaggi {t} verso {d}", s
        if d != MODERATORE:
            c = self.by.get(d)
            if c is None:
                return False, f"{d} non ha un contratto", d
            if t not in c["ingressi"]:
                return False, f"il contratto di {d} non accetta messaggi {t}", d
        return True, "", None

    def operations(self, area: str) -> list[str]:
        return list((self.by.get(area) or {}).get("operazioni", []))

    def allows(self, area: str, op: str) -> bool:
        return op in self.operations(area)

    def reaction(self, area: str) -> str:
        return (self.by.get(area) or {}).get("violazione", "segnala")

    def over_budget(self, area: str, seconds=None, tokens=None, joules=None) -> list[dict]:
        """Bilanci superati in un turno: [{"bilancio", "limite", "misura"}]. Una misura che manca non si giudica."""
        lim = (self.by.get(area) or {}).get("limiti", {})
        out = []
        for k, v in (("secondi", seconds), ("token", tokens), ("joule", joules)):
            if k in lim and _num(v) and v > lim[k]:
                out.append({"bilancio": k, "limite": lim[k], "misura": round(v, 1)})
        return out

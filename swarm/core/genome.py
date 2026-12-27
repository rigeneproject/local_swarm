"""Genoma tipizzato dello swarm (F2-13): schema, impronta, registro delle versioni, promozione e ripristino.

Il genoma e' cio' che dice come e' fatto e come funziona il cervello: brain.json (aree, agenti, connettoma,
contratti) e la parte di config.json che non riguarda la sicurezza (profili dei modelli, turni, passi, CPM01, prove).

- Schema: ogni chiave ha un tipo e, dove serve, un intervallo; una chiave sconosciuta e' un errore (un refuso non
  passa in silenzio). validate() raccoglie tutti gli errori; una configurazione non valida non viene caricata.
- Fuori dal genoma (FUORI): porta, indirizzo di Ollama, workspace, percorsi di lettura e scrittura, percorsi
  bloccati, approvazione dei comandi, guardie, autonomia. Sono impostazioni di sicurezza del Moderatore: il tipo si
  controlla, ma non entrano nell'impronta e promozione e ripristino non le scrivono mai.
- Impronta: SHA-256 del documento canonico {config senza FUORI, brain}, senza le note (chiavi che iniziano con "_").
- Registro (<archivio>/registro.jsonl) e versioni (<archivio>/versioni/<impronta>.json): una voce per ogni genoma
  diverso visto all'avvio o salvato, con origine (avvio | moderatore | promozione | ripristino), motivo, campagna
  e l'elenco dei cambi. sync() la aggiunge solo se l'impronta e' cambiata.
- Promozione: cambia soltanto parametri regolabili (PARAMS) e soltanto citando una campagna F2-12 registrata che
  ha un'analisi con una decisione. Mai ruoli, routes, connettoma, contratti, controllo dei test o chiavi FUORI.
  Un modello escluso dal Moderatore per un'area (explore.exclude) non si promuove in quell'area.
- Ripristino: riporta brain.json e la parte di genoma di config.json a una versione registrata.
Le modifiche fatte a mano dal Moderatore (Impostazioni, o i file a server spento) non hanno una campagna: restano
nel registro con origine "moderatore" o "avvio" e campagna vuota.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from . import collaudo, contract, envelope, intermediary, persist, proactive
from .brain import ConfigError, check_config
from .connectome import ConnectomeError

FUORI = ("port", "ollama_host", "workspace", "read_roots", "write_roots", "blocked_patterns",
         "auto_approve_commands", "guard", "autonomia")
ORIGINI = ("avvio", "moderatore", "promozione", "ripristino")
ROOT = Path(__file__).resolve().parents[2]


class GenomeError(ValueError):
    pass


# ----------------------------------------------------------------------------------------------- tipi
def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _strs(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) and x for x in v)


def t_int(lo, hi):
    return lambda v: None if _is_int(v) and lo <= v <= hi else f"serve un intero tra {lo} e {hi}"


def t_num(lo, hi):
    return lambda v: None if _is_num(v) and lo <= v <= hi else f"serve un numero tra {lo} e {hi}"


def t_str(v):
    return None if isinstance(v, str) and v.strip() else "serve un testo non vuoto"


def t_bool(v):
    return None if isinstance(v, bool) else "serve vero o falso"


def t_strs(v):
    return None if _strs(v) else "serve un elenco di testi non vuoti"


def t_enum(*vals):
    return lambda v: None if any(v is x or (not isinstance(v, bool) and not isinstance(x, bool) and v == x)
                                 for x in vals) else f"serve uno tra {list(vals)}"


def t_color(v):
    ok = isinstance(v, str) and len(v) in (4, 7) and v[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in v[1:])
    return None if ok else "serve un colore #rgb o #rrggbb"


def t_any(v):
    return None


def _limit(dflt, lo, hi):
    """Dalle tabelle LIMITS dei moduli: (default, minimo, massimo). Il tipo e' quello del default."""
    return t_int(lo, hi) if isinstance(dflt, int) else t_num(lo, hi)


THINK = t_enum(True, False, None, "first")
# parametri di un modello: valgono per i profili di config.json e per gli agenti di brain.json
MODEL = {"model": t_str, "num_ctx": t_int(2048, 262144), "num_predict": t_int(64, 32768),
         "temperature": t_num(0.0, 2.0), "think": THINK}
PROFILE = dict(MODEL, name=t_str, color=t_color, can_finish=t_bool, role=t_str)
PROFILE_REQUIRED = ("name", "model", "num_ctx", "num_predict", "temperature", "role")
AGENT = dict(PROFILE, profile=t_str, tools=t_strs)
GUARD = {"min_free_ram_gb": t_num(0.5, 256), "abort_free_ram_gb": t_num(0.2, 256),
         "min_free_disk_gb": t_num(0.5, 10000), "max_file_write_mb": t_num(0.1, 1000)}
AUTONOMIA = dict({k: _limit(*v) for k, v in persist.LIMITS.items()}, attiva=t_bool)
EXPLORE = {"horizon": t_int(1, 1000), "price": t_num(0.0, 10.0), "min_trials": t_int(1, 50),
           "max_runs": t_int(1, 100), "exclude": t_any}
CPM01 = {"enabled": t_bool, "candidates": t_strs, "swap_s": t_num(0, 600), "prior": t_any, "scale": t_any}
CONFIG = {
    "port": t_int(1024, 65535), "ollama_host": t_str, "workspace": t_str, "read_roots": t_strs,
    "write_roots": t_strs, "blocked_patterns": t_strs, "auto_approve_commands": t_bool, "guard": t_any,
    "autonomia": t_any, "max_auto_turns": t_int(1, 60), "max_tool_steps": t_int(1, 60),
    "command_timeout_s": t_num(5, 3600), "first_speaker": t_str, "agents": t_any,
    "engine": t_enum("bus", "classic"), "explore": t_any, "cpm01": t_any, "amigdala_llm": t_any,
    "test_gate": t_bool, "energy_baseline_s": t_num(0, 60), "verify_reserve_turns": t_int(0, 5),
    "replay_records": t_bool, "area_models": t_any,
}
CONFIG_REQUIRED = ("ollama_host", "workspace", "read_roots", "write_roots", "max_auto_turns", "max_tool_steps",
                   "first_speaker", "guard", "agents")
AREA_KEYS = ("name", "kind", "handler", "params", "swarms", "routes", "passthrough", "contract")
SELEZIONE = {"max_turns": t_int(1, 60), "productive_areas": t_strs, "max_idle": t_int(1, 10),
             "sim_threshold": t_num(0.5, 1.0), "tool_warn": t_int(1, 20), "tool_stop": t_int(2, 50)}
# parametri delle aree a regole, per gestore; e delle aree fuori dal bus, per kind
PARAMS_BY_HANDLER = {"talamo": {"profile": t_str, "fallback": t_str, "map": t_any}, "selezione": SELEZIONE,
                     "inoltro": {"to": t_str, "type": t_enum(*envelope.TYPES)}}
PARAMS_BY_KIND = {
    "background": dict({k: _limit(*v) for k, v in proactive.LIMITS.items()}, profile=t_str),
    "interface": dict({k: _limit(*v) for k, v in intermediary.LIMITS.items()}, profile=t_str, color=t_color),
    "acceptance": dict({k: _limit(*v) for k, v in collaudo.LIMITS.items()}, profile=t_str, color=t_color),
}
EDGE_KEYS = ("from", "to", "kind", "types")


def _fields(obj, spec: dict, where: str, errs: list[str], required=()) -> bool:
    """Controlla un oggetto contro uno schema {chiave: controllo}. Le note ("_...") si saltano."""
    if not isinstance(obj, dict):
        errs.append(f"{where}: serve un oggetto")
        return False
    for k, v in obj.items():
        if k.startswith("_"):
            continue
        if k not in spec:
            errs.append(f"{where}.{k}: chiave sconosciuta")
            continue
        why = spec[k](v)
        if why:
            errs.append(f"{where}.{k}: {why} (trovato {_short(v)})")
    errs += [f"{where}.{k}: manca" for k in required if k not in obj]
    return True


def _short(v, n: int = 80) -> str:
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= n else s[:n] + f"…({len(s)} caratteri)"


def config_errors(cfg) -> list[str]:
    errs: list[str] = []
    if not _fields(cfg, CONFIG, "config", errs, CONFIG_REQUIRED):
        return errs
    if "guard" in cfg:
        _fields(cfg["guard"], GUARD, "config.guard", errs, tuple(GUARD))
    if "autonomia" in cfg:
        _fields(cfg["autonomia"], AUTONOMIA, "config.autonomia", errs)
    names: list = []
    if not isinstance(cfg.get("agents"), list) or not cfg.get("agents"):
        errs.append("config.agents: serve un elenco non vuoto di profili")
    else:
        for i, p in enumerate(cfg["agents"]):
            who = f"config.agents[{p.get('name', i) if isinstance(p, dict) else i}]"
            if _fields(p, PROFILE, who, errs, PROFILE_REQUIRED):
                names.append(p.get("name"))
        if len(names) != len(set(names)):
            errs.append("config.agents: nomi di profilo ripetuti")
        if isinstance(cfg.get("first_speaker"), str) and cfg["first_speaker"] not in names:
            errs.append(f"config.first_speaker: '{cfg['first_speaker']}' non e' un profilo ({names})")
    if "explore" in cfg and _fields(cfg["explore"], EXPLORE, "config.explore", errs):
        ex = cfg["explore"].get("exclude", [])
        if not isinstance(ex, list):
            errs.append("config.explore.exclude: serve un elenco")
        else:
            for i, e in enumerate(ex):
                _fields(e, {"area": t_str, "model": t_str, "reason": t_str}, f"config.explore.exclude[{i}]", errs,
                        ("area", "model"))
    if "cpm01" in cfg and _fields(cfg["cpm01"], CPM01, "config.cpm01", errs):
        sc = cfg["cpm01"].get("scale", "area")
        if not (sc in ("area", "fisso") or isinstance(sc, dict)):
            errs.append("config.cpm01.scale: serve 'area', 'fisso' o un oggetto {area: {seconds, joules}}")
    if "area_models" in cfg:
        am = cfg["area_models"]
        if not isinstance(am, dict) or not all(isinstance(k, str) and t_str(v) is None for k, v in am.items()):
            errs.append("config.area_models: serve un oggetto {area: nome del modello}")
    if "amigdala_llm" in cfg and not (cfg["amigdala_llm"] is None or t_str(cfg["amigdala_llm"]) is None):
        errs.append("config.amigdala_llm: serve 'loaded', il nome di un modello o null")
    return errs


def brain_errors(brain, profiles) -> list[str]:
    errs: list[str] = []
    if not _fields(brain, {"entry": t_str, "areas": t_any, "connectome": t_any}, "brain", errs,
                   ("entry", "areas", "connectome")):
        return errs
    if not isinstance(brain.get("areas"), list) or not isinstance(brain.get("connectome"), list):
        return errs + ["brain: 'areas' e 'connectome' devono essere elenchi"]
    for i, a in enumerate(brain["areas"]):
        who = f"brain.areas[{a.get('name', i) if isinstance(a, dict) else i}]"
        if not isinstance(a, dict):
            errs.append(f"{who}: serve un oggetto")
            continue
        errs += [f"{who}.{k}: chiave sconosciuta" for k in a if k not in AREA_KEYS and not k.startswith("_")]
        if "params" in a:
            spec = PARAMS_BY_HANDLER.get(a.get("handler")) if a.get("kind") == "deterministic" \
                else PARAMS_BY_KIND.get(a.get("kind"))
            if spec is None:
                errs.append(f"{who}.params: quest'area non ha parametri previsti")
            else:
                _fields(a["params"], spec, f"{who}.params", errs)
        for s in a.get("swarms") or []:
            if not isinstance(s, dict) or not isinstance(s.get("agents"), list):
                errs.append(f"{who}.swarms: ogni swarm ha un nome e un elenco di agenti")
                continue
            errs += [f"{who}.swarms[{s.get('name')}].{k}: chiave sconosciuta" for k in s
                     if k not in ("name", "agents") and not k.startswith("_")]
            for g in s["agents"]:
                _fields(g, AGENT, f"{who}.agents[{g.get('name') if isinstance(g, dict) else '?'}]", errs,
                        ("name", "profile"))
    for i, e in enumerate(brain["connectome"]):
        if not isinstance(e, dict):
            errs.append(f"brain.connectome[{i}]: serve un oggetto")
        else:
            errs += [f"brain.connectome[{i}].{k}: chiave sconosciuta" for k in e
                     if k not in EDGE_KEYS and not k.startswith("_")]
    if errs or not isinstance(profiles, list) or not all(isinstance(p, dict) and "name" in p for p in profiles):
        return errs
    try:            # struttura, routes, connettoma e contratti (FH-01): le regole stanno in brain.py e contract.py
        check_config(brain, profiles)
    except (ConfigError, ConnectomeError) as e:
        errs.append(f"brain: {e}")
    except (KeyError, TypeError, AttributeError) as e:
        errs.append(f"brain: struttura non valida ({type(e).__name__}: {e})")
    return errs


def validate(cfg, brain) -> list[str]:
    """Tutti gli errori di config.json e brain.json insieme. Elenco vuoto = genoma valido."""
    errs = config_errors(cfg)
    profiles = cfg.get("agents") if isinstance(cfg, dict) else None
    return errs + brain_errors(brain, profiles if not any(e.startswith("config.agents") for e in errs) else None)


# ------------------------------------------------------------------------------------------- impronta
def _strip(o):
    """Senza le note: le chiavi che iniziano con "_" non cambiano il comportamento."""
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if not k.startswith("_")}
    if isinstance(o, list):
        return [_strip(v) for v in o]
    return o


def genome_part(cfg: dict) -> dict:
    """La parte di config.json che appartiene al genoma (note comprese)."""
    return {k: v for k, v in cfg.items() if k not in FUORI and not k.startswith("_")}


def document(cfg: dict, brain: dict) -> dict:
    return {"config": _strip(genome_part(cfg)), "brain": _strip(brain)}


def fingerprint(cfg: dict, brain: dict) -> str:
    text = json.dumps(document(cfg, brain), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _flat(o, path: str, out: dict):
    if isinstance(o, dict):
        for k, v in o.items():
            _flat(v, f"{path}.{k}" if path else k, out)
    elif isinstance(o, list) and o and all(isinstance(x, dict) and isinstance(x.get("name"), str) for x in o):
        for x in o:
            _flat(x, f"{path}[{x['name']}]", out)
    else:
        out[path] = o


def diff(old: dict, new: dict, limit: int = 60) -> list[dict]:
    """Cambi tra due documenti del genoma: [{"parametro", "da", "a"}] (None = non c'era / non c'e' piu')."""
    a, b = {}, {}
    _flat(old, "", a)
    _flat(new, "", b)
    rows = [{"parametro": k, "da": a.get(k), "a": b.get(k)} for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    for r in rows:
        for side in ("da", "a"):
            if isinstance(r[side], (str, list, dict)) and len(json.dumps(r[side], ensure_ascii=False)) > 160:
                r[side] = _short(r[side], 120)
    if len(rows) > limit:
        rows = rows[:limit] + [{"parametro": f"... e altri {len(rows) - limit} cambi", "da": None, "a": None}]
    return rows


# ------------------------------------------------------------------------------------------- scrittura
def pretty(o, indent: int = 0, width: int = 118) -> str:
    """JSON leggibile: un nodo che sta in una riga resta in una riga (come brain.json scritto a mano)."""
    s = json.dumps(o, ensure_ascii=False)
    if not isinstance(o, (dict, list)) or not o or len(s) + indent <= width:
        return s
    pad = " " * (indent + 2)
    if isinstance(o, dict):
        rows = [f"{pad}{json.dumps(k, ensure_ascii=False)}: {pretty(v, indent + 2, width)}" for k, v in o.items()]
        return "{\n" + ",\n".join(rows) + "\n" + " " * indent + "}"
    return "[\n" + ",\n".join(pad + pretty(v, indent + 2, width) for v in o) + "\n" + " " * indent + "]"


def _write(path: Path, text: str):
    """Scrittura atomica: il file vecchio resta intero finche' quello nuovo non e' completo."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def config_text(cfg: dict) -> str:
    return json.dumps({k: v for k, v in cfg.items() if not k.startswith("_")}, indent=2, ensure_ascii=False)


# -------------------------------------------------------------------------------------------- registro
@dataclass(frozen=True)
class Paths:
    config: Path
    brain: Path
    store: Path

    @classmethod
    def of(cls, root: Path = ROOT) -> "Paths":
        root = Path(root)
        return cls(root / "swarm" / "config.json", root / "swarm" / "brain.json", root / "memory" / "genoma")


class Registry:
    def __init__(self, store: Path):
        self.store = Path(store)
        self.file = self.store / "registro.jsonl"

    def entries(self) -> list[dict]:
        try:
            lines = self.file.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return []
        out = []
        for line in lines:
            try:
                rec = json.loads(line)
            except ValueError:
                continue                      # una riga rovinata non cancella la storia che c'e' intorno
            if isinstance(rec, dict) and isinstance(rec.get("impronta"), str):
                out.append(rec)
        return out

    def last(self) -> dict | None:
        e = self.entries()
        return e[-1] if e else None

    def version_file(self, impronta: str) -> Path:
        return self.store / "versioni" / f"{impronta}.json"

    def version(self, impronta: str) -> dict | None:
        try:
            v = json.loads(self.version_file(impronta).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return v if isinstance(v, dict) and isinstance(v.get("config"), dict) and isinstance(v.get("brain_text"), str) \
            else None

    def find(self, prefix: str) -> str:
        """Impronta intera da un prefisso di almeno 8 caratteri (o intera)."""
        seen = list(dict.fromkeys(e["impronta"] for e in self.entries()))
        hits = [h for h in seen if h.startswith(prefix.lower())] if len(prefix) >= 8 else []
        if len(hits) != 1:
            raise GenomeError(f"impronta '{prefix}': " + ("non trovata nel registro (servono almeno 8 caratteri)"
                                                         if not hits else "prefisso ambiguo"))
        return hits[0]

    def record(self, cfg: dict, brain: dict, brain_text: str, origine: str, motivo: str = "",
               campagna: dict | None = None, now: float | None = None) -> dict:
        """Aggiunge una voce e salva la versione. Chi chiama ha gia' validato cfg e brain."""
        if origine not in ORIGINI:
            raise GenomeError(f"origine '{origine}' non tra {ORIGINI}")
        fp = fingerprint(cfg, brain)
        prev = self.last()
        old = self.version(prev["impronta"]) if prev else None
        cambi = diff(document(old["config"], json.loads(old["brain_text"])), document(cfg, brain)) if old else []
        now = time.time() if now is None else now
        rec = {"n": (prev["n"] + 1) if prev and isinstance(prev.get("n"), int) else 1, "ts": round(now, 1),
               "data": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now)), "impronta": fp,
               "precedente": prev["impronta"] if prev else None, "origine": origine, "motivo": motivo,
               "campagna": campagna, "cambi": cambi}
        if not self.version_file(fp).exists():
            _write(self.version_file(fp), json.dumps({"impronta": fp, "config": genome_part(cfg),
                                                      "brain_text": brain_text}, ensure_ascii=False, indent=1))
        self.store.mkdir(parents=True, exist_ok=True)
        with self.file.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    def sync(self, cfg: dict, brain: dict, brain_text: str, origine: str = "avvio", motivo: str = "") -> dict:
        """La voce del genoma in vigore; ne scrive una nuova solo se l'impronta e' cambiata. "nuova" lo dice."""
        last = self.last()
        if last and last["impronta"] == fingerprint(cfg, brain):
            return dict(last, nuova=False)
        return dict(self.record(cfg, brain, brain_text, origine, motivo), nuova=True)


def brief(rec: dict | None) -> dict | None:
    """Per l'interfaccia e per il registro eventi: numero, impronta, data e origine della versione in vigore."""
    if not rec:
        return None
    return {"n": rec.get("n"), "impronta": rec.get("impronta"), "data": rec.get("data"),
            "origine": rec.get("origine"), "motivo": rec.get("motivo"),
            "campagna": (rec.get("campagna") or {}).get("nome"), "cambi": len(rec.get("cambi") or [])}


def load(paths: Paths) -> tuple[dict, dict, str]:
    """(config, brain, testo di brain.json) dai file; GenomeError se non si leggono o non sono validi."""
    try:
        cfg = json.loads(Path(paths.config).read_text(encoding="utf-8"))
        brain_text = Path(paths.brain).read_text(encoding="utf-8")
        brain = json.loads(brain_text)
    except (OSError, ValueError) as e:
        raise GenomeError(f"file del genoma non leggibili: {e}") from e
    errs = validate(cfg, brain)
    if errs:
        raise GenomeError("genoma non valido: " + "; ".join(errs))
    return cfg, brain, brain_text


# ---------------------------------------------------------------------------------- parametri regolabili
def _area(brain: dict, name: str) -> dict:
    a = next((x for x in brain["areas"] if x["name"] == name), None)
    if a is None:
        raise GenomeError(f"area '{name}' non dichiarata")
    return a


def _area_params(a: dict) -> dict:
    spec = PARAMS_BY_HANDLER.get(a.get("handler")) if a.get("kind") == "deterministic" \
        else PARAMS_BY_KIND.get(a.get("kind"))
    # solo i numeri: profilo, colore, mappe ed elenchi non si promuovono. I tetti della Rete di default sono nel
    # suo contratto (limiti = budget_s, budget_j) e i contratti non si promuovono.
    return {k: v for k, v in (spec or {}).items()
            if k not in ("profile", "color", "fallback", "map", "productive_areas", "to", "type", "budget_s",
                         "budget_j")}


CONFIG_PARAMS = {k: CONFIG[k] for k in ("max_auto_turns", "max_tool_steps", "command_timeout_s",
                                        "verify_reserve_turns", "energy_baseline_s")}
SUB_PARAMS = {"cpm01": {"swap_s": CPM01["swap_s"], "scale": t_enum("area", "fisso")},
              "explore": {k: EXPLORE[k] for k in ("price", "horizon", "min_trials", "max_runs")}}


def resolve(cfg: dict, brain: dict, path: str):
    """Un parametro regolabile: (contenitore, chiave, controllo, aree toccate se e' un modello).
    Forme: config.<chiave> | config.cpm01.<chiave> | config.explore.<chiave> | config.agents.<Profilo>.<chiave> |
    brain.<Area>.agent.<chiave> | brain.<Area>.params.<chiave>."""
    parts = path.split(".")
    no = GenomeError(f"'{path}' non e' un parametro regolabile: si promuovono modello, contesto, uscita, "
                     "temperatura, ragionamento, turni, passi, tempi, CPM01, prove e i parametri numerici delle aree")
    if parts[0] == "config" and len(parts) == 2 and parts[1] in CONFIG_PARAMS:
        return cfg, parts[1], CONFIG_PARAMS[parts[1]], []
    if parts[0] == "config" and len(parts) == 3 and parts[1] in SUB_PARAMS and parts[2] in SUB_PARAMS[parts[1]]:
        return cfg.setdefault(parts[1], {}), parts[2], SUB_PARAMS[parts[1]][parts[2]], []
    if parts[0] == "config" and len(parts) == 4 and parts[1] == "agents" and parts[3] in MODEL:
        prof = next((p for p in cfg["agents"] if p["name"] == parts[2]), None)
        if prof is None:
            raise GenomeError(f"profilo '{parts[2]}' non in config.json")
        areas = []
        for a in brain["areas"]:                      # chi usa davvero il modello di questo profilo
            ags = [g for s in a.get("swarms") or [] for g in s.get("agents", [])]
            if any(g.get("profile") == parts[2] and "model" not in g for g in ags) \
                    or (a.get("params") or {}).get("profile") == parts[2]:
                areas.append(a["name"])
        return prof, parts[3], MODEL[parts[3]], areas if parts[3] == "model" else []
    if parts[0] == "brain" and len(parts) == 4 and parts[2] == "agent" and parts[3] in MODEL:
        a = _area(brain, parts[1])
        ags = [g for s in a.get("swarms") or [] for g in s.get("agents", [])]
        if len(ags) != 1:
            raise GenomeError(f"area '{parts[1]}': non ha un agente")
        return ags[0], parts[3], MODEL[parts[3]], [a["name"]] if parts[3] == "model" else []
    if parts[0] == "brain" and len(parts) == 4 and parts[2] == "params":
        a = _area(brain, parts[1])
        if parts[3] in _area_params(a):
            return a.setdefault("params", {}), parts[3], _area_params(a)[parts[3]], []
    raise no


def adjustable(cfg: dict, brain: dict) -> list[str]:
    """Tutti i percorsi che una promozione puo' toccare in questo genoma."""
    out = [f"config.{k}" for k in CONFIG_PARAMS]
    out += [f"config.{g}.{k}" for g, ks in SUB_PARAMS.items() for k in ks]
    out += [f"config.agents.{p['name']}.{k}" for p in cfg["agents"] for k in MODEL]
    for a in brain["areas"]:
        if a.get("kind") == "llm":
            out += [f"brain.{a['name']}.agent.{k}" for k in MODEL]
        out += [f"brain.{a['name']}.params.{k}" for k in _area_params(a)]
    return out


def campaign_proof(name: str, root: Path = ROOT) -> dict:
    """La campagna F2-12 citata da una promozione: deve essere registrata, il suo protocollo non deve essere
    cambiato dopo la registrazione e deve avere un'analisi con una decisione fatta su quel protocollo.
    Restituisce {"nome", "protocollo_sha256", "decisione", "area", "varianti"}."""
    root = Path(root)
    reg = root / "bench" / "protocols" / "registro.jsonl"
    entry = None
    try:
        for line in reg.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("nome") == name:
                entry = rec
    except OSError:
        pass
    if not name or entry is None:
        raise GenomeError(f"campagna '{name}': non e' nel registro dei protocolli (bench/protocols/registro.jsonl)")
    try:
        raw = (reg.parent / str(entry.get("file") or f"{name}.json")).read_bytes()
        proto = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise GenomeError(f"campagna '{name}': il protocollo registrato non si legge") from e
    if hashlib.sha256(raw).hexdigest() != entry.get("sha256") or not isinstance(proto, dict):
        raise GenomeError(f"campagna '{name}': il protocollo e' cambiato dopo la registrazione")
    try:
        an = json.loads((root / "bench" / "results" / f"campagna_{name}.analisi.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise GenomeError(f"campagna '{name}': manca l'analisi (bench/results/campagna_{name}.analisi.json)") from e
    if not isinstance(an, dict) or an.get("protocollo_sha256") != entry.get("sha256"):
        raise GenomeError(f"campagna '{name}': l'analisi non e' del protocollo registrato (impronta diversa)")
    if not isinstance(an.get("decisione"), str) or not an["decisione"].strip():
        raise GenomeError(f"campagna '{name}': l'analisi non ha una decisione")
    variants = proto.get("varianti") if isinstance(proto.get("varianti"), dict) else {}
    return {"nome": name, "protocollo_sha256": entry["sha256"], "decisione": an["decisione"],
            "area": proto.get("area"), "varianti": dict(variants)}


def candidate(cfg: dict, brain: dict, changes: dict) -> tuple[dict, dict, list[dict]]:
    """Genoma candidato con i cambi applicati (su copie) e l'elenco dei cambi veri. GenomeError se un cambio non
    e' ammesso o se il candidato non e' valido."""
    if not isinstance(changes, dict) or not changes:
        raise GenomeError("nessun cambio indicato")
    c2, b2 = copy.deepcopy(cfg), copy.deepcopy(brain)
    excluded = {(e.get("area"), e.get("model")): e.get("reason") or "decisione del Moderatore"
                for e in (cfg.get("explore") or {}).get("exclude") or []}
    done = []
    for path, value in changes.items():
        holder, key, check, areas = resolve(c2, b2, path)
        why = check(value)
        if why:
            raise GenomeError(f"{path}: {why} (proposto {_short(value)})")
        for area in areas:
            if (area, value) in excluded:
                raise GenomeError(f"{path}: il modello {value} e' escluso dal Moderatore per l'area {area} "
                                  f"({excluded[(area, value)]})")
        old = holder.get(key)
        if old != value or type(old) is not type(value):
            holder[key] = value
            done.append(dict({"parametro": path, "da": old, "a": value}, **({"aree": areas} if areas else {})))
    if not done:
        raise GenomeError("nessun cambio: i valori proposti sono quelli gia' in vigore")
    errs = validate(c2, b2)
    if errs:
        raise GenomeError("il genoma candidato non e' valido: " + "; ".join(errs))
    return c2, b2, done


def prepare(paths: Paths, changes: dict, campaign: str, root: Path = ROOT) -> dict:
    """Tutti i controlli di una promozione, senza scrivere niente: campagna, parametri, valori, modelli esclusi,
    genoma candidato. Restituisce cio' che serve a promote(); la prova a secco del comando si ferma qui.
    Che la campagna riguardi davvero un parametro si puo' controllare da codice solo per i modelli (area e varianti
    del protocollo); per gli altri parametri restano scritti nel registro la campagna, la sua decisione e il motivo."""
    proof = campaign_proof(campaign, root)
    if proof["decisione"].strip().lower().startswith("nessuna differenza"):
        raise GenomeError(f"campagna '{campaign}': la decisione e' «{proof['decisione']}», quindi non c'e' un "
                          "cambio da promuovere")
    cfg, brain, brain_text = load(paths)
    c2, b2, done = candidate(cfg, brain, changes)
    for d in done:
        if "aree" in d and (set(d["aree"]) != {proof["area"]} or d["a"] not in proof["varianti"].values()):
            raise GenomeError(f"{d['parametro']}: la campagna '{campaign}' ha misurato solo l'area {proof['area']} "
                              f"con i modelli {sorted(proof['varianti'].values())}; questo cambio mette {d['a']} "
                              f"in {d['aree']}")
    return {"proof": proof, "cfg": cfg, "brain": brain, "brain_text": brain_text, "c2": c2, "b2": b2, "cambi": done}


def promote(paths: Paths, changes: dict, campaign: str, motivo: str = "", root: Path = ROOT) -> dict:
    """Promuove i cambi nei file e li registra. Tutto controllato prima di scrivere (prepare)."""
    plan = prepare(paths, changes, campaign, root)
    proof, cfg, brain, brain_text = plan["proof"], plan["cfg"], plan["brain"], plan["brain_text"]
    c2, b2, done = plan["c2"], plan["b2"], plan["cambi"]
    reg = Registry(paths.store)
    reg.sync(cfg, brain, brain_text, "avvio", "genoma in vigore prima della promozione")   # per poter tornare indietro
    new_text = brain_text if b2 == brain else pretty(b2) + "\n"
    if c2 != cfg:
        _write(paths.config, config_text(c2))
    if b2 != brain:
        _write(paths.brain, new_text)
    rec = reg.record(c2, b2, new_text, "promozione", motivo, proof)
    return dict(rec, cambi=done)


def restore(paths: Paths, impronta: str | None = None, motivo: str = "") -> dict:
    """Riporta il genoma a una versione registrata (senza impronta: quella prima dell'attuale). Le chiavi fuori
    dal genoma restano quelle di adesso."""
    try:
        cfg = json.loads(Path(paths.config).read_text(encoding="utf-8"))
        cur_text = Path(paths.brain).read_text(encoding="utf-8")
        cur_brain = json.loads(cur_text)
    except (OSError, ValueError) as e:
        raise GenomeError(f"file del genoma non leggibili: {e}") from e
    if not isinstance(cfg, dict):
        raise GenomeError("config.json non e' un oggetto")
    reg = Registry(paths.store)
    valid_now = not validate(cfg, cur_brain)
    if valid_now:                          # quello di adesso entra nel registro, se e' valido: cosi' si puo' riavere
        reg.sync(cfg, cur_brain, cur_text, "avvio", "genoma in vigore prima del ripristino")
    last = reg.last()
    if last is None:
        raise GenomeError("registro del genoma vuoto: nessuna versione a cui tornare")
    target = reg.find(impronta) if impronta else last.get("precedente")
    if not target:
        raise GenomeError("non c'e' una versione precedente a cui tornare")
    ver = reg.version(target)
    if ver is None:
        raise GenomeError(f"versione {target[:12]} non trovata nell'archivio")
    c2 = {k: v for k, v in cfg.items() if k in FUORI or k.startswith("_")}
    c2.update(copy.deepcopy(ver["config"]))
    c2 = {k: c2[k] for k in list(cfg) + [k for k in c2 if k not in cfg] if k in c2}     # ordine delle chiavi di prima
    b2 = json.loads(ver["brain_text"])
    errs = validate(c2, b2)
    if errs:
        raise GenomeError(f"la versione {target[:12]} non e' valida con il codice di adesso: " + "; ".join(errs))
    if valid_now and fingerprint(c2, b2) == last["impronta"]:      # con file non validi si ripristina comunque
        raise GenomeError("quella versione e' gia' in vigore")
    _write(paths.config, config_text(c2))
    _write(paths.brain, ver["brain_text"])
    return reg.record(c2, b2, ver["brain_text"], "ripristino", motivo or f"ritorno alla versione {target[:12]}")

"""F2-12: campagne di misura con protocollo registrato prima, blocchi completi e analisi appaiata.

Protocollo (bench/protocols/<nome>.json): varianti, compiti, numero di blocchi, seme, soglie e regola di
decisione. Si registra prima della campagna: l'impronta SHA-256 va in bench/protocols/registro.jsonl. Se il file
cambia dopo la registrazione, campagna e analisi si rifiutano di partire; ogni risultato porta l'impronta del
protocollo con cui e' stato misurato.

Blocco = ogni compito una volta con ogni variante. L'ordine delle varianti nel blocco (tutta una variante, poi
la successiva: un cambio di modello per variante) e quello dei compiti vengono dal seme: ordine bilanciato e
ripetibile. Ripresa dopo un'interruzione: i blocchi completi restano; le righe di un blocco a meta' si spostano
in <risultati>.incompleti.jsonl (non si cancella niente) e il blocco si ripete da capo. L'analisi usa solo blocchi
completi: nessun dato di blocchi diversi o di protocolli diversi si mescola.

F2-14 (protocolli con "schema": 2), idee da Symbolic Math Lab fase C:
- sorgenti congelati: il protocollo elenca i file di codice ("sorgenti"); la registrazione ne salva lo SHA-256 e
  campagna e analisi si rifiutano di partire se uno e' cambiato. Chi avvia la campagna puo' congelare allo stesso
  modo compiti, modelli e configurazione (sezioni "compiti", "modelli", "config" della voce di registro, verify);
- piu' confronti ("confronti": [["A","B"],["A","C"]]): i p si correggono con Holm;
- controllo casuale a pari costo ("controllo_casuale"): la scelta di una politica (per esempio il parere di
  CPM01), fissata nella voce di registro prima delle misure, si confronta con la scelta a caso fra le varianti
  sulle stesse prove (tabella completa: ogni variante su ogni compito di ogni blocco, stesso numero di prove);
  costo per successo e punto di pareggio del costo di apprendimento.
I protocolli senza "schema" (p01) restano validi e si analizzano come prima.
"""
from __future__ import annotations

import hashlib
import json
import random
import statistics
import time
from pathlib import Path

from core import stats

REQUIRED = ("nome", "scopo", "area", "varianti", "compiti", "blocchi", "seme", "soglie", "regola")
THRESHOLDS = ("alfa", "diff_min_esito", "rapporto_energia_max")
ROOT = Path(__file__).resolve().parents[2]
FROZEN_SECTIONS = ("compiti", "modelli", "config")


class ProtocolError(Exception):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tree_digest(folder: Path) -> str:
    """Impronta di una cartella: percorsi relativi ordinati e contenuto di ogni file."""
    folder = Path(folder)
    h = hashlib.sha256()
    for f in sorted(x for x in folder.rglob("*") if x.is_file()):
        h.update(f.relative_to(folder).as_posix().encode("utf-8") + b"\0")
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def comparisons(p: dict) -> list[list[str]]:
    if p.get("confronti"):
        return [list(c) for c in p["confronti"]]
    labels = sorted(p["varianti"])
    return [["A", "B"]] if {"A", "B"} <= set(labels) else [labels[:2]]


def validate(p: dict) -> None:
    miss = [k for k in REQUIRED if k not in p]
    if miss:
        raise ProtocolError(f"protocollo incompleto, mancano: {', '.join(miss)}")
    v = p["varianti"]
    if not isinstance(v, dict) or len(v) < 2 or len(set(v.values())) != len(v):
        raise ProtocolError("servono almeno due varianti con modelli diversi")
    miss = [k for k in THRESHOLDS if k not in p["soglie"]]
    if miss:
        raise ProtocolError(f"soglie mancanti: {', '.join(miss)}")
    if not p["compiti"] or int(p["blocchi"]) < 1:
        raise ProtocolError("servono almeno un compito e un blocco")
    if not 0 < float(p["soglie"]["alfa"]) < 1:
        raise ProtocolError("alfa deve stare fra 0 e 1")
    for c in comparisons(p):
        if len(c) != 2 or c[0] == c[1] or not set(c) <= set(v):
            raise ProtocolError(f"confronto non valido: {c}")
    if int(p.get("schema", 1)) >= 2 and not p.get("sorgenti"):
        raise ProtocolError("schema 2: il protocollo deve elencare i sorgenti da congelare")
    cc = p.get("controllo_casuale")
    if cc is not None and not (isinstance(cc, dict) and cc.get("politiche")):
        raise ProtocolError("controllo_casuale: serve almeno una politica")


def _registry(proto: Path) -> Path:
    return Path(proto).parent / "registro.jsonl"


def _entries(reg: Path) -> list[dict]:
    if not reg.exists():
        return []
    return [json.loads(x) for x in reg.read_text(encoding="utf-8").splitlines() if x.strip()]


def _check_choices(p: dict, extra: dict) -> None:
    declared = (p.get("controllo_casuale") or {}).get("politiche") or {}
    frozen = extra.get("politiche") or {}
    for name in declared:
        sc = (frozen.get(name) or {}).get("scelta")
        vals = list(sc.values()) if isinstance(sc, dict) else [sc]
        if sc is None or not set(vals) <= set(p["varianti"]):
            raise ProtocolError(f"politica {name}: la scelta va fissata alla registrazione, fra le varianti")
        if isinstance(sc, dict) and not set(p["compiti"]) <= set(sc):
            raise ProtocolError(f"politica {name}: manca la scelta per qualche compito")


def register(proto: Path, now: float | None = None, extra: dict | None = None, root: Path = ROOT) -> dict:
    """Registra il protocollo (una volta sola). Ritorna la voce del registro.
    extra = sezioni congelate da chi avvia la campagna: compiti, modelli, config, politiche, apprendimento."""
    proto = Path(proto)
    p = json.loads(proto.read_text(encoding="utf-8"))
    validate(p)
    extra = dict(extra or {})
    _check_choices(p, extra)
    reg = _registry(proto)
    old = [e for e in _entries(reg) if e["nome"] == p["nome"]]
    if old:
        raise ProtocolError(f"protocollo {p['nome']} gia' registrato il {old[0]['data']}: per cambiarlo "
                            f"serve un protocollo nuovo con un altro nome")
    now = time.time() if now is None else now
    e = {"nome": p["nome"], "file": proto.name, "sha256": sha256(proto), "ts": now,
         "data": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now))}
    if p.get("sorgenti"):
        missing = [s for s in p["sorgenti"] if not (Path(root) / s).is_file()]
        if missing:
            raise ProtocolError(f"sorgenti non trovati: {', '.join(missing)}")
        e["sorgenti"] = {s: sha256(Path(root) / s) for s in p["sorgenti"]}
    clash = set(extra) & set(e)
    if clash:
        raise ProtocolError(f"sezioni riservate: {', '.join(sorted(clash))}")
    e.update(extra)
    with reg.open("a", encoding="utf-8") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return e


def load(proto: Path, root: Path = ROOT) -> tuple[dict, dict]:
    """Protocollo e voce del registro; errore se non registrato, o se protocollo o sorgenti sono cambiati."""
    proto = Path(proto)
    p = json.loads(proto.read_text(encoding="utf-8"))
    validate(p)
    e = next((x for x in _entries(_registry(proto)) if x["nome"] == p["nome"]), None)
    if e is None:
        raise ProtocolError(f"protocollo {p['nome']} non registrato: registralo prima della campagna")
    if sha256(proto) != e["sha256"]:
        raise ProtocolError(f"protocollo {p['nome']} modificato dopo la registrazione del {e['data']}")
    changed = [s for s, h in (e.get("sorgenti") or {}).items()
               if not (Path(root) / s).is_file() or sha256(Path(root) / s) != h]
    if changed:
        raise ProtocolError(f"sorgenti modificati dopo la registrazione del {e['data']}: {', '.join(changed)}")
    return p, e


def verify(entry: dict, current: dict) -> None:
    """Confronta le sezioni congelate alla registrazione (compiti, modelli, config) con lo stato attuale."""
    for key in FROZEN_SECTIONS:
        frozen = entry.get(key) or {}
        diff = [k for k, v in frozen.items() if (current.get(key) or {}).get(k) != v]
        if diff:
            raise ProtocolError(f"{key} cambiati dopo la registrazione del {entry['data']}: {', '.join(diff)}")


def plan(p: dict) -> list[list[dict]]:
    """Per ogni blocco la lista ordinata delle unita' {blocco, compito, variante}."""
    out = []
    for b in range(1, int(p["blocchi"]) + 1):
        rnd = random.Random(f"{p['seme']}:{b}")
        arms = sorted(p["varianti"])
        rnd.shuffle(arms)
        units = []
        for arm in arms:
            tasks = list(p["compiti"])
            rnd.shuffle(tasks)
            units += [{"blocco": b, "compito": t, "variante": arm} for t in tasks]
        out.append(units)
    return out


def _key(r: dict) -> tuple:
    return r["blocco"], r["compito"], r["variante"]


def split(records: list[dict], p: dict, sha: str) -> tuple[list[dict], list[dict], list[int]]:
    """(righe dei blocchi completi, righe da spostare, blocchi ancora da fare).
    Errore se ci sono righe di un altro protocollo."""
    foreign = [r for r in records if r.get("protocollo_sha256") != sha]
    if foreign:
        raise ProtocolError(f"{len(foreign)} righe misurate con un altro protocollo o con una sua versione diversa")
    keep, move, todo = [], [], []
    for units in plan(p):
        b = units[0]["blocco"]
        want = {_key(u) for u in units}
        rows = [r for r in records if r["blocco"] == b]
        got = {_key(r) for r in rows}
        if want <= got and len(rows) == len(want):
            keep += rows
        else:
            move += rows
            todo.append(b)
    return keep, move, todo


def resume(results: Path, p: dict, sha: str) -> tuple[list[dict], list[int]]:
    """Prepara la ripresa: sposta le righe dei blocchi incompleti e riscrive il file con i soli blocchi completi."""
    results = Path(results)
    recs = [json.loads(x) for x in results.read_text(encoding="utf-8").splitlines() if x.strip()] \
        if results.exists() else []
    keep, move, todo = split(recs, p, sha)
    if move:
        side = results.with_suffix(".incompleti.jsonl")
        with side.open("a", encoding="utf-8") as f:
            for r in move:
                f.write(json.dumps(dict(r, spostato=time.time()), ensure_ascii=False) + "\n")
        tmp = results.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep), encoding="utf-8")
        tmp.replace(results)
    return keep, todo


def append(results: Path, row: dict) -> None:
    results = Path(results)
    results.parent.mkdir(parents=True, exist_ok=True)
    with results.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()


def _decide(c: dict, s: dict, alfa: float) -> str:
    """Regola di F2-12 su un confronto x-y; con piu' confronti usa i p corretti con Holm."""
    x, y, esito, energia = c["a"], c["b"], c["esito"], c["energia_netta_j"]
    pe = esito.get("p_holm", esito["p"])
    pj = energia.get("p_holm", energia.get("p"))
    if esito["n"] and pe < alfa and abs(esito["diff"]) >= float(s["diff_min_esito"]):
        return f"{y} migliore" if esito["diff"] > 0 else f"{x} migliore"
    if (pj is not None and pj < alfa and energia["rapporto_mediane"] is not None
            and energia["rapporto_mediane"] <= float(s["rapporto_energia_max"]) and esito["solo_a"] <= esito["solo_b"]):
        return f"{y} consuma meno senza esiti peggiori"
    return "nessuna differenza dimostrata"


def _policies(by: dict, units: list[tuple], p: dict, entry: dict | None) -> dict:
    """Controllo casuale a pari costo: ogni politica congelata contro la scelta a caso sulle stesse prove."""
    labels = sorted(p["varianti"])
    alfa = float(p["soglie"]["alfa"])
    outcomes = [{v: bool(by[(b, t, v)]["esito"]) for v in labels} for b, t in units]
    learn = ((entry or {}).get("apprendimento") or {}).get("net_j")
    primary = (p.get("controllo_casuale") or {}).get("primaria")
    out = {}
    for name, pol in ((entry or {}).get("politiche") or {}).items():
        sc = pol["scelta"]
        choices = [sc[t] if isinstance(sc, dict) else sc for _b, t in units]
        r = dict(stats.random_policy_test(outcomes, choices), scelta=sc, primaria=name == primary)
        j_pol = [by[(b, t, c)].get("net_j") for (b, t), c in zip(units, choices)]
        j_all = [[by[(b, t, v)].get("net_j") for v in labels] for b, t in units]
        if units and all(x is not None for x in j_pol) and all(x is not None for row in j_all for x in row):
            j_rand = sum(statistics.fmean(row) for row in j_all)
            r["politica_j"], r["caso_j_atteso"] = round(sum(j_pol)), round(j_rand)
            r["j_per_successo_politica"] = round(sum(j_pol) / r["politica_ok"]) if r["politica_ok"] else None
            r["j_per_successo_caso"] = round(j_rand / r["caso_atteso"]) if r["caso_atteso"] else None
            r["pareggio_successi"] = stats.break_even(learn, r["j_per_successo_caso"], r["j_per_successo_politica"])
        # due code, alfa/2 per parte
        r["esito"] = ("meglio del caso" if r["p_sopra"] < alfa / 2 else
                      "peggio del caso" if r["p_sotto"] < alfa / 2 else "non distinguibile dal caso")
        out[name] = r
    return out


def analyse(records: list[dict], p: dict, sha: str, entry: dict | None = None) -> dict:
    """Analisi appaiata sui soli blocchi completi, con le soglie del protocollo."""
    keep, _move, todo = split(records, p, sha)
    by = {_key(r): r for r in keep}
    units = sorted({(b, t) for (b, t, _v) in by})
    s = p["soglie"]
    alfa = float(s["alfa"])
    comps = []
    for x, y in comparisons(p):
        pairs = [(by[(b, t, x)], by[(b, t, y)]) for b, t in units]
        comps.append({"a": x, "b": y,
                      "esito": stats.paired_binary([(bool(a["esito"]), bool(b["esito"])) for a, b in pairs]),
                      "energia_netta_j": stats.paired_continuous([(a.get("net_j"), b.get("net_j")) for a, b in pairs],
                                                                 seed=int(p["seme"])),
                      "secondi": stats.paired_continuous([(a.get("secondi"), b.get("secondi")) for a, b in pairs],
                                                         seed=int(p["seme"]))})
    if len(comps) > 1:   # F2-14: Holm sui confronti, separatamente per esito ed energia
        raw = {"esito": [stats.mcnemar_exact(c["esito"]["solo_a"], c["esito"]["solo_b"]) for c in comps],   # p esatti
               "energia_netta_j": [c["energia_netta_j"]["p"] if c["energia_netta_j"].get("p") is not None else 1.0
                                   for c in comps]}
        for field, ps in raw.items():
            for c, ph in zip(comps, stats.holm(ps)):
                c[field]["p_holm"] = round(ph, 4)
    for c in comps:
        c["decisione"] = _decide(c, s, alfa)
    first = comps[0]
    need = stats.min_discordant(alfa)
    out = {"protocollo": p["nome"], "protocollo_sha256": sha, "blocchi_completi": int(p["blocchi"]) - len(todo),
           "blocchi_mancanti": todo, "coppie": len(units), "compiti_distinti": len({t for (_, t, _) in by}),
           "esito": first["esito"], "energia_netta_j": first["energia_netta_j"], "secondi": first["secondi"],
           "potenza": f"servono almeno {need} coppie discordanti nello stesso verso per p < {alfa}",
           "decisione": first["decisione"], "regola": p["regola"]}
    if len(comps) > 1:
        out["confronti"] = comps
    if p.get("controllo_casuale"):
        pol = _policies(by, units, p, entry)
        out["controllo_casuale"] = pol
        prim = next((n for n, r in pol.items() if r["primaria"]), None)
        if p.get("primario") == "controllo_casuale" and prim:
            out["confronto_secondario"] = first["decisione"]
            out["decisione"] = f"politica {prim} ({pol[prim]['scelta']}): {pol[prim]['esito']}"
    return out

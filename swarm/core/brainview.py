"""F2-04: vista del cervello per l'interfaccia nel browser.

structure(): aree, agenti e connessioni di brain.json in una forma pronta da disegnare.
BrainView: riceve gli eventi del registro (EventLog) e tiene i contatori per area e per connessione;
apply() restituisce la riga da mostrare nell'interfaccia, oppure None se l'evento non riguarda la vista.

Sola lettura: non decide niente e non cambia il comportamento dello swarm. I contatori valgono per la
sessione in corso (si azzerano con "Nuova sessione"); la fonte dei dati resta il registro eventi.
"""
from __future__ import annotations

import time
from collections import deque

from . import envelope
from .connectome import MODERATORE

AREA_ZERO = {"in": 0, "out": 0, "turns": 0, "seconds": 0.0, "tokens": 0, "tools": 0, "last": None}


def _expand(side, areas: list[str]) -> list[str]:
    side = [side] if isinstance(side, str) else list(side)
    out: list[str] = []
    for n in side:
        out.extend(areas if n == "*" else [n])
    return out


def structure(cfg: dict, agents: list[dict], profiles: dict | None = None, area_models: dict | None = None) -> dict:
    """Nodi (Moderatore + aree) e connessioni. Una connessione nata solo da "*" e' marcata wild: l'interfaccia
    la disegna solo quando serve, altrimenti il grafo diventa illeggibile."""
    by_area = {a["area"]: a for a in agents}
    names = [a["name"] for a in cfg["areas"]]
    nodes = [{"name": MODERATORE, "kind": "moderatore", "note": "L'interfaccia umana: scrive i compiti, approva "
              "i comandi e riceve esiti, domande e segnali."}]
    for a in cfg["areas"]:
        n = {"name": a["name"], "kind": a["kind"], "note": a.get("_nota", ""), "entry": a["name"] == cfg.get("entry"),
             "contract": a.get("contract")}      # FH-01: l'interfaccia lo mostra nel dettaglio dell'area
        ag = by_area.get(a["name"])
        if ag:
            n.update(agent=ag["name"], model=ag["model"], color=ag.get("color"), tools=ag.get("tools"),
                     num_ctx=ag.get("num_ctx"), temperature=ag.get("temperature"),
                     routes=[{"when": r["when"], "to": r["to"], "type": r["type"]} for r in a.get("routes", [])])
        elif a["kind"] in ("deterministic", "background", "interface", "acceptance"):
            n["handler"] = a.get("handler")
            prof = (a.get("params") or {}).get("profile")
            if prof and profiles and prof in profiles:
                # area a regole che usa un modello per una chiamata breve
                n["model"] = (area_models or {}).get(a["name"]) or profiles[prof]["model"]
            if a["kind"] in ("background", "interface", "acceptance"):
                n["params"] = {k: v for k, v in (a.get("params") or {}).items() if k != "profile"}
            if a["kind"] in ("interface", "acceptance"):
                n["color"] = (a.get("params") or {}).get("color")
        nodes.append(n)
    edges: dict[tuple[str, str], dict] = {}
    for e in cfg.get("connectome", []):
        wild = e["from"] == "*" or e["to"] == "*"
        kind = e.get("kind", "eccitatoria")
        for s in _expand(e["from"], names):
            for d in _expand(e["to"], names):
                if s == d:
                    continue
                rec = edges.setdefault((s, d), {"from": s, "to": d, "kinds": [], "types": [], "wild": True,
                                                "all_types": False})
                if kind not in rec["kinds"]:
                    rec["kinds"].append(kind)
                if e.get("types") is None:
                    rec["all_types"] = True
                else:
                    rec["types"] = sorted(set(rec["types"]) | set(e["types"]))
                rec["wild"] = rec["wild"] and wild
    out = []
    for rec in edges.values():
        if rec.pop("all_types"):
            rec["types"] = None          # porta ogni tipo di messaggio
        out.append(rec)
    return {"entry": cfg.get("entry"), "nodes": nodes, "edges": out}


class BrainView:
    def __init__(self, areas: list[str], keep: int = 80):
        self.areas = {n: dict(AREA_ZERO) for n in [MODERATORE, *areas]}
        self.edges: dict[str, int] = {}           # "A>B" -> messaggi passati
        self.dropped = 0
        self.tasks = 0
        self.gate = {"ok": 0, "ko": 0}
        self.amigdala: dict[str, int] = {}
        self.feed: deque[dict] = deque(maxlen=keep)

    # ---------------------------------------------------------------- stato
    def _area(self, name: str) -> dict:
        return self.areas.setdefault(name, dict(AREA_ZERO))

    def counters(self) -> dict:
        return {"areas": self.areas, "edges": self.edges, "dropped": self.dropped, "tasks": self.tasks,
                "gate": self.gate, "amigdala": self.amigdala}

    def snapshot(self) -> dict:
        return dict(self.counters(), feed=list(self.feed))

    def apply(self, rec: dict) -> dict | None:
        fn = getattr(self, "_ev_" + str(rec.get("ev", "")), None)
        if fn is None:
            return None
        msg = fn(rec)
        if msg is None:
            return None
        msg["ts"] = rec.get("ts") or time.time()
        if not msg.get("quiet"):
            self.feed.append({"ts": msg["ts"], "k": msg["k"], "text": msg["text"]})
        return msg

    # ---------------------------------------------------------------- eventi
    def _ev_sent(self, rec):
        env = rec.get("env") or {}
        s, d = envelope.area_of(env.get("from", "?")), envelope.area_of(env.get("to", "?"))
        ts = rec.get("ts")
        self._area(s)["out"] += 1
        self._area(s)["last"] = ts
        self._area(d)["in"] += 1
        self._area(d)["last"] = ts
        self.edges[f"{s}>{d}"] = self.edges.get(f"{s}>{d}", 0) + 1
        edge = rec.get("edge") or ""
        text = f"{s} → {d} · {env.get('type', '?')}" + (f" ({edge})" if edge and edge != "stessa area" else "")
        return {"k": "msg", "from": s, "to": d, "type": env.get("type"), "edge": edge, "text": text}

    def _ev_dropped(self, rec):
        env = rec.get("env") or {}
        s, d = envelope.area_of(env.get("from", "?")), envelope.area_of(env.get("to", "?"))
        self.dropped += 1
        return {"k": "drop", "from": s, "to": d, "text": f"Messaggio scartato {s} → {d}: {rec.get('reason', '')}"}

    def _ev_turn(self, rec):
        area = envelope.area_of(rec.get("agent", "?"))
        name = rec.get("agent", "?").split("/")[-1]
        a = self._area(area)
        a["turns"] += 1
        a["seconds"] = round(a["seconds"] + (rec.get("seconds") or 0), 1)
        a["tokens"] += rec.get("tokens") or 0
        a["last"] = rec.get("ts")
        return {"k": "turn", "area": area, "agent": name, "model": rec.get("model"),
                "text": f"{name} ({area}) ha chiuso il turno: {rec.get('seconds') or 0:.0f} s, "
                        f"{rec.get('tokens') or 0} token"}

    def _ev_tool(self, rec):
        area = envelope.area_of(rec.get("agent", "?"))
        self._area(area)["tools"] += 1
        return {"k": "tool", "area": area, "quiet": True, "text": ""}

    def _ev_model(self, rec):
        before, after = rec.get("before"), rec.get("after")
        text = f"Modello in memoria: {after}" + (f" (prima {before})" if before and before != after else "")
        return {"k": "model", "before": before, "after": after, "text": text}

    def _ev_gate(self, rec):
        ok = bool(rec.get("ok"))
        why = rec.get("motivo") or "fatto"       # I-49: il controllo parte anche senza [FATTO]
        where = ", ".join(rec.get("projects") or []) or "nessun progetto con codice modificato"
        if why == "fatto":                       # il contatore resta quello dei [FATTO] confermati e respinti
            self.gate["ok" if ok else "ko"] += 1
            head = "Controllo test superato" if ok else "Controllo test respinto"
        else:
            head = (("Controllo finale senza [FATTO]" if why == "fine compito" else "Controllo dopo la revisione")
                    + (": test superati" if ok else ": test non superati"))
        return {"k": "gate", "ok": ok, "area": "Cervelletto", "text": f"{head}: {where}"}

    def _ev_amigdala(self, rec):
        final = rec.get("final") or "?"
        self.amigdala[final] = self.amigdala.get(final, 0) + 1
        return {"k": "amigdala", "final": final, "area": "Amigdala",
                "text": f"Amigdala: {final} su «{(rec.get('command') or '')[:70]}»"}

    def _ev_route(self, rec):
        return {"k": "route", "area": "Talamo",
                "text": f"Talamo: richiesta di tipo {rec.get('label') or 'non riconosciuto'} → {rec.get('to')}"}

    def _ev_cpm(self, rec):
        if rec.get("agree") is not False:
            return None      # d'accordo con la scelta fatta (o nessun parere): niente da mostrare
        return {"k": "cpm", "area": rec.get("area"),
                "text": f"CPM01 ({rec.get('area')}): usato {rec.get('actual')}, avrebbe proposto "
                        f"{rec.get('candidate')}"}

    def _ev_cpm_learn(self, rec):
        v = rec.get("verified")
        esito = "test superati" if v is True else "test non superati" if v is False else "nessun verdetto"
        return {"k": "cpm", "text": f"CPM01 ha registrato l'esito del compito: {esito}"}

    def _ev_selection(self, rec):
        why = rec.get("stop") or rec.get("tool_loop")
        if not why:
            return None
        return {"k": "selezione", "area": "Selezione", "text": f"Selezione: {why}"}

    def _ev_note(self, rec):
        text = rec.get("text") or ""
        if text == "compito ricevuto":
            self.tasks += 1
            return {"k": "inizio", "text": "Compito ricevuto"}
        if text == "fine compito":
            return {"k": "fine", "esito": rec.get("esito"),
                    "text": f"Fine compito: {rec.get('esito')} ({rec.get('secondi')} s)"}
        return {"k": "nota", "text": text[:200]}

    def _ev_energia(self, rec):
        if rec.get("net_j") is None:
            return None
        return {"k": "energia", "text": f"Energia GPU del compito: {rec['net_j']:.0f} J netti "
                                        f"({rec.get('gross_j') or 0:.0f} lordi)"}

    def _ev_snapshot(self, rec):
        return {"k": "istantanea", "text": f"Istantanea del workspace ({rec.get('files')} file)"}

    # FA-01 / FA-02: modalita' persistente e Rete di default (lavora fuori dal bus: gli eventi li scrive il server)
    def _ev_proactive(self, rec):
        area, ts = rec.get("area") or "Rete di default", rec.get("ts")
        a = self._area(area)
        a["last"] = ts
        if rec.get("phase") == "inizio":
            a["in"] += 1
            self._area("Memoria")["out"] += 1
            self.edges[f"Memoria>{area}"] = self.edges.get(f"Memoria>{area}", 0) + 1
            return {"k": "msg", "from": "Memoria", "to": area, "type": "contesto", "edge": "eccitatoria",
                    "text": f"Memoria → {area} · {rec.get('sources') or 0} fatti da rileggere"}
        a["turns"] += 1
        a["seconds"] = round(a["seconds"] + (rec.get("seconds") or 0), 1)
        a["tokens"] += rec.get("tokens") or 0
        esito = rec.get("esito") or "ok"
        if esito != "ok":
            return {"k": "nota", "area": area, "text": f"{area}: ciclo di proposte chiuso senza proposte ({esito})"}
        a["out"] += 1
        self._area(MODERATORE)["in"] += 1
        self.edges[f"{area}>{MODERATORE}"] = self.edges.get(f"{area}>{MODERATORE}", 0) + 1
        return {"k": "msg", "from": area, "to": MODERATORE, "type": "proposte", "edge": "interfaccia",
                "text": f"{area} → {MODERATORE} · {rec.get('proposte') or 0} proposte "
                        f"({rec.get('seconds') or 0:.0f} s, {rec.get('tokens') or 0} token)"}

    def _ev_proposal_decision(self, rec):
        return {"k": "nota", "text": f"Moderatore: proposta {rec.get('id')} {rec.get('stato')}"
                                     + (f" → progetto {rec.get('project')}" if rec.get("project") else "")}

    def _ev_stage(self, rec):
        head = f"Progetto {rec.get('project')}: tappa {rec.get('id')}"
        if rec.get("phase") == "inizio":
            return {"k": "nota", "text": f"{head} ({rec.get('n')} di {rec.get('total')}), tentativo {rec.get('tentativo')}"}
        return {"k": "nota", "text": f"{head} {'chiusa' if rec.get('ok') else 'non chiusa'} · {rec.get('why') or ''}"}

    def _ev_resume(self, rec):
        q = ", ".join(rec.get("queue") or []) or "nessun progetto"
        return {"k": "nota", "text": f"Server riavviato: coda ripristinata ({q})"}

    def _ev_autonomy(self, rec):
        return {"k": "nota", "text": "Autonomia " + ("accesa" if rec.get("on") else "spenta")
                                     + (f": {rec.get('why')}" if rec.get("why") else "")}

    def _ev_auto_approve(self, rec):
        return {"k": "nota", "text": "Approvazione automatica " + ("accesa" if rec.get("on") else "spenta")
                                     + (f": {rec.get('why')}" if rec.get("why") else "")}

    def _ev_auto_approval(self, rec):
        cmd = (rec.get("command") or "")[:70]
        if rec.get("ok"):
            return {"k": "approvato", "text": f"Approvazione automatica: approvato «{cmd}»"}
        return {"k": "rifiutato", "text": f"Approvazione automatica: rifiutato «{cmd}» ({rec.get('why') or '?'})"}

    # FA-10: Intermediario (fuori dal bus: gli eventi li scrive il server)
    def _ev_inter(self, rec):
        area, ts, phase = rec.get("area") or "Intermediario", rec.get("ts"), rec.get("phase")
        a = self._area(area)
        a["last"] = ts

        def edge(s, d):
            self._area(s)["out"] += 1
            self._area(d)["in"] += 1
            self.edges[f"{s}>{d}"] = self.edges.get(f"{s}>{d}", 0) + 1

        if phase == "domanda":
            edge(MODERATORE, area)
            return {"k": "msg", "from": MODERATORE, "to": area, "type": "percept", "edge": "interfaccia",
                    "text": f"{MODERATORE} → {area} · messaggio"}
        if phase == "risposta":
            a["turns"] += 1
            a["seconds"] = round(a["seconds"] + (rec.get("seconds") or 0), 1)
            a["tokens"] += rec.get("tokens") or 0
            a["tools"] += rec.get("tools") or 0
            n = rec.get("istruzioni") or 0
            return {"k": "diretta", "area": area,
                    "text": f"{area}: risposta in {rec.get('seconds') or 0:.0f} s, {rec.get('tokens') or 0} token"
                            + (f", {n} istruzioni preparate" if n else "")
                            + (" (tra un passo e l'altro del compito)" if rec.get("inline") else "")}
        if phase == "invio":
            edge(area, MODERATORE)
            return {"k": "msg", "from": area, "to": MODERATORE, "type": "task", "edge": "interfaccia",
                    "text": f"{area} → {MODERATORE} · istruzione {rec.get('id')} ({rec.get('tipo')}"
                            + (f", {rec.get('project')}" if rec.get("project") else "") + f") inviata da {rec.get('by')}"}
        if phase == "scarto":
            return {"k": "nota", "area": area, "text": f"Moderatore: istruzione {rec.get('id')} scartata"}
        if phase == "diretto":
            return {"k": "nota", "area": area,
                    "text": "Intermediario: invio diretto " + ("acceso" if rec.get("on") else "spento")}
        return None

    def _ev_direct(self, rec):
        area = rec.get("area") or "?"
        a = self._area(area)
        a["last"] = rec.get("ts")
        return {"k": "diretta", "area": area,
                "text": f"Chat diretta con {rec.get('agent')}: {rec.get('seconds') or 0:.0f} s, "
                        f"{rec.get('tokens') or 0} token"}

"""Aree, swarm e agenti da configurazione (F0-03) e loro collegamento al bus.

Brain legge brain.json, costruisce connettoma, bus e registro, e iscrive al bus un gestore per ogni area attiva:
- "llm": il messaggio va all'agente dello swarm (per ora uno per area); il suo testo finale diventa la busta in
  uscita secondo "routes" (when: moderatore = contiene @Moderatore; done = contiene [FATTO]; default).
  "passthrough" inoltra senza modello i messaggi di un certo tipo (es. l'esito finale verso il Moderatore).
- "deterministic": un gestore Python dal registro HANDLERS, scelto per nome in configurazione.
- "inactive": area dichiarata (serve al connettoma) ma senza gestore.
- "background": area che lavora fuori dal bus, a swarm fermo (FA-02, Rete di default): dichiarata qui con i suoi
  parametri e il profilo del modello, ma senza gestore sul bus. Non riceve compiti e non ne avvia.
- "interface": area che parla con il Moderatore fuori dal bus (FA-10, Intermediario): analizza l'attivita' e
  prepara istruzioni tecniche; come "background" ha parametri e profilo, non un gestore sul bus.
- "acceptance": area che scrive il criterio di accettazione di una tappa che non lo ha (FA-16, Collaudatore):
  fuori dal bus, la chiama il server dalla coda dei progetti.
Aggiungere un'area o cambiare il flusso si fa nel file, senza toccare il codice (RF-01).
Ogni area dichiara anche un contratto (FH-01, contract.py): senza un contratto valido il cervello non nasce; mentre
lavora, messaggi, operazioni e bilanci fuori contratto diventano eventi `contract_violation`.

Il modello vero e proprio e i suoi strumenti restano fuori: Brain riceve una funzione run_agent(agent, env)
che esegue un turno e restituisce il testo finale (nel server: Swarm.run_turn).
"""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Awaitable, Callable

from . import contract, envelope, homeostasis, providers
from .areas import HANDLERS
from .bus import Bus
from .connectome import MODERATORE, Connectome
from .events import EventLog
from .reserve import reserve_due
from .selection import STOP, Selection

RunAgent = Callable[[dict, dict], Awaitable[str]]
KINDS = ("llm", "deterministic", "inactive", "background", "interface", "acceptance")
OFF_BUS = ("background", "interface", "acceptance")       # aree con un modello che lavorano fuori dal bus
WHEN = ("moderatore", "done", "default")
DONE_MARK = "[FATTO]"
# I-49: motivo per cui parte il controllo dei test. Solo il primo e' una dichiarazione del Revisore.
GATE_DONE, GATE_REVIEW, GATE_END = "fatto", "revisione", "fine compito"
VERDICT_ASK = ("CONTROLLO AUTOMATICO DEI TEST: {tests}\nNel tuo ultimo messaggio non c'e' [FATTO], quindi il compito "
               "non e' chiuso. Scegli una delle due strade, senza rifare il lavoro gia' fatto:\n"
               "- se il lavoro rispetta la consegna, rispondi con [FATTO] e un riepilogo breve per il Moderatore;\n"
               "- se chiedi modifiche, elencale (file, riga, correzione) e non scrivere [FATTO]: andranno al Coder.\n"
               "I test che passano non bastano da soli: se il codice non fa quello che la consegna chiede, dillo.")


class ConfigError(ValueError):
    pass


def load_config(path: Path, profiles: list[dict]) -> dict:
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    check_config(cfg, profiles)
    return cfg


def check_config(cfg: dict, profiles: list[dict]):
    names = [a.get("name") for a in cfg.get("areas", [])]
    if not names or len(names) != len(set(names)):
        raise ConfigError("aree mancanti o con nomi ripetuti")
    if cfg.get("entry") not in names:
        raise ConfigError("'entry' deve essere un'area dichiarata")
    prof = {p["name"] for p in profiles}
    agents = []
    for a in cfg["areas"]:
        kind = a.get("kind")
        if kind not in KINDS:
            raise ConfigError(f"area {a['name']}: kind '{kind}' non tra {KINDS}")
        if kind == "deterministic" and a.get("handler") not in HANDLERS:
            raise ConfigError(f"area {a['name']}: gestore '{a.get('handler')}' sconosciuto ({sorted(HANDLERS)})")
        if kind in OFF_BUS:
            if kind in ("interface", "acceptance") and sum(1 for x in cfg["areas"] if x.get("kind") == kind) > 1:
                raise ConfigError(f"area {a['name']}: una sola area di tipo '{kind}'")
            p = (a.get("params") or {}).get("profile")
            if p not in prof:
                raise ConfigError(f"area {a['name']}: profilo '{p}' non in config.json")
            if a["name"] == cfg.get("entry"):
                raise ConfigError(f"area {a['name']}: un'area fuori dal bus non puo' essere l'ingresso")
        if kind == "llm":
            ags = [g for s in a.get("swarms", []) for g in s.get("agents", [])]
            if len(ags) != 1:
                raise ConfigError(f"area {a['name']}: in F0 uno swarm LLM ha esattamente un agente")
            for g in ags:
                if g.get("profile") not in prof:
                    raise ConfigError(f"agente {g.get('name')}: profilo '{g.get('profile')}' non in config.json")
                agents.append(g["name"])
            routes = a.get("routes") or []
            if not routes or routes[-1].get("when") != "default":
                raise ConfigError(f"area {a['name']}: le routes devono finire con when=default")
            for r in routes:
                if r.get("when") not in WHEN or r.get("type") not in envelope.TYPES:
                    raise ConfigError(f"area {a['name']}: route non valida {r}")
                if r.get("to") not in names + [MODERATORE]:
                    raise ConfigError(f"area {a['name']}: route verso area sconosciuta {r.get('to')}")
    if len(agents) != len(set(agents)):
        raise ConfigError("nomi di agenti ripetuti")
    for a in cfg["areas"]:       # l'area di interfaccia ha una chat con il suo nome: non puo' essere quello di un agente
        if a.get("kind") == "interface" and a["name"] in agents:
            raise ConfigError(f"area {a['name']}: il nome e' gia' quello di un agente")
    conn = Connectome(names, cfg.get("connectome", []))  # solleva ConnectomeError se incoerente
    # ogni route deve essere ammessa dal connettoma
    for a in cfg["areas"]:
        for r in list(a.get("routes") or []) + list((a.get("passthrough") or {}).values()):
            probe = {"from": a["name"], "to": r["to"], "type": r["type"]}
            ok, why = conn.check(probe)
            if not ok:
                raise ConfigError(f"area {a['name']}: route non ammessa dal connettoma ({why})")
    errs = contract.check(cfg, conn)        # FH-01: un componente senza un contratto valido non parte
    if errs:
        raise ConfigError("contratti non validi: " + "; ".join(errs))


class _Services:
    """I servizi del server visti da un'area a regole: solo quelli scritti nel suo contratto (FH-01)."""

    def __init__(self, brain: "Brain", area: str):
        self._brain, self._area = brain, area

    def _real(self, name: str) -> bool:
        if name not in self._brain.services:
            return False
        if self._brain.contracts.allows(self._area, name):
            return True
        if (self._area, name) not in self._brain.refused_services:      # una volta per servizio: non e' un contatore
            self._brain.refused_services.add((self._area, name))
            self._brain.violation(None, self._area, "operazione", f"servizio {name} fuori dal contratto", op=name)
        return False

    def get(self, name: str, default=None):
        return self._brain.services[name] if self._real(name) else default

    def __contains__(self, name: str) -> bool:
        return self._real(name)

    def __getitem__(self, name: str):
        if not self._real(name):
            raise KeyError(name)
        return self._brain.services[name]


class _Scoped:
    """Il Brain come lo vede il gestore di un'area a regole: tutto uguale, tranne i servizi."""

    def __init__(self, brain: "Brain", area: str):
        object.__setattr__(self, "_brain", brain)
        object.__setattr__(self, "services", _Services(brain, area))

    def __getattr__(self, name: str):
        return getattr(self._brain, name)

    def __setattr__(self, name: str, value):
        setattr(self._brain, name, value)


class Brain:
    """services (tutti facoltativi): llm(profilo, messaggi, opzioni) -> testo; ws_signature() -> impronta del
    workspace; loaded_model() -> nome; memory (Memory); amigdala(comando) -> parere; stats() -> misure;
    unload() -> scarica i modelli; test_gate(trace_id, agente[, motivo]) -> verdetto del controllo dei test;
    tell(trace_id, testo) -> mette il testo dove gli agenti lo leggono al turno successivo (I-49: il contenuto
    delle buste serve all'instradamento, non e' cio' che il modello vede)."""

    def __init__(self, cfg: dict, profiles: list[dict], log: EventLog, run_agent: RunAgent,
                 notify: Callable[[str, str], Awaitable[None]] | None = None, services: dict | None = None):
        check_config(cfg, profiles)
        self.cfg = cfg
        self.profiles = {p["name"]: p for p in profiles}
        self.area_models: dict[str, str] = {}   # I-66: modello scelto dal Moderatore per un'area (config area_models)
        self.log = log
        self.run_agent = run_agent
        self.notify = notify
        self.services = services or {}
        self.areas = {a["name"]: a for a in cfg["areas"]}
        self.connectome = Connectome(list(self.areas), cfg.get("connectome", []))
        self.bus = Bus(self.connectome, log)
        self.contracts = contract.Contracts(cfg)
        self.violations = 0                 # FH-01: violazioni di contratto da quando il cervello e' nato
        self.refused_services: set[tuple[str, str]] = set()
        self.bus.guard = self._guard
        self.outcome: dict | None = None    # ultimo messaggio al Moderatore
        self.turns = 0
        self.max_turns: int | None = None
        self.reserve = 1           # F2-11: turni tenuti per la verifica
        self.unverified = False    # lavoro prodotto dopo l'ultima verifica
        self.reserve_used = False
        self.asked_verdict = False  # I-49: al Revisore il verdetto esplicito si chiede una volta per compito
        self.verifier = next((a["name"] for a in cfg["areas"] if a["kind"] == "llm"
                              and any(r["when"] == "done" for r in a["routes"])), None)
        self.stopped = False
        self._bg: set = set()               # avvisi in corso (un task senza riferimenti puo' sparire a meta')
        self.last_label: str | None = None
        self.last_hint: str | None = None
        sel =self.areas.get("Selezione", {})
        self.selection = Selection(**(sel.get("params") or {})) if sel.get("kind") == "deterministic" else None
        if self.areas.get("Omeostasi", {}).get("kind") == "deterministic":
            self.bus.picker = self._pick
        for name, a in self.areas.items():
            if a["kind"] == "llm":
                self.bus.subscribe(name, self._llm_handler(a))
            elif a["kind"] == "deterministic":
                self.bus.subscribe(name, HANDLERS[a["handler"]](_Scoped(self, name), a))
        self.bus.subscribe(MODERATORE, self._to_moderator)

    # ------------------------------------------------------------ scheduler (Omeostasi)
    def model_of(self, env: dict) -> str | None:
        a = self.areas.get(envelope.area_of(env["to"]))
        if not a:
            return None
        if a["kind"] == "llm":
            m = self.agent_for(a)["model"]
        else:
            prof = (a.get("params") or {}).get("profile")
            m = self.area_profile(a["name"], prof)["model"] if prof else None
        return None if providers.is_cloud(m) else m      # un modello in cloud non si carica: costa zero scambi

    def _pick(self, queue: list[dict]) -> int:
        loaded = self.services["loaded_model"]() if "loaded_model" in self.services else None
        return homeostasis.pick(queue, loaded, self.model_of, queued_at=self.bus.queued_at)

    async def _ws_sig(self) -> str | None:
        fn = self.services.get("ws_signature")
        return await asyncio.to_thread(fn) if fn else None

    async def _tell(self, env: dict, text: str):
        """Testo del sistema che gli agenti devono leggere al prossimo turno (nella chat, non solo nella busta)."""
        fn = self.services.get("tell")
        if fn:
            await fn(env["trace_id"], text)

    async def _select_stop(self, env: dict, reason: str):
        """La Selezione ferma il compito: segnale al Moderatore."""
        self.stopped = True
        self.log.emit("note", env["trace_id"], text=f"Selezione: {reason}")
        self.bus.queue.clear()
        self.bus.publish(envelope.reply(env, "Selezione", MODERATORE, "signal", f"Selezione: {reason}"))
        if self.notify:
            await self.notify(f"Selezione: {reason}. Compito fermato: scrivi un messaggio per continuare.", "warn")

    # ------------------------------------------------------------ contratti (FH-01)
    def violation(self, trace_id: str | None, area: str | None, kind: str, reason: str, **data) -> str:
        """Registra una violazione di contratto e restituisce la reazione prevista per quell'area."""
        self.violations += 1
        react = self.contracts.reaction(area) if area else "segnala"
        self.log.emit("contract_violation", trace_id, area=area, kind=kind, reason=reason, reaction=react, **data)
        return react

    def _warn_later(self, text: str):
        """Avviso al Moderatore da un punto che non puo' aspettare (publish non e' una coroutine)."""
        if not self.notify:
            return
        try:
            task = asyncio.get_running_loop().create_task(self.notify(text, "warn"))
        except RuntimeError:        # nessun ciclo in corso: resta l'evento nel registro
            return
        self._bg.add(task)
        task.add_done_callback(self._bg.discard)

    def _halt(self, env: dict, area: str, text: str):
        """Reazione "ferma": niente altri turni, coda vuota, segnale al Moderatore."""
        self.stopped = True
        self.bus.queue.clear()
        self.bus.publish(envelope.reply(env, area, MODERATORE, "signal", text))

    def _guard(self, env: dict) -> tuple[bool, str]:
        """Per il bus: una busta ammessa dal connettoma passa solo se la prevedono anche i contratti."""
        ok, why, who = self.contracts.check_message(env)
        if ok:
            return True, ""
        react = self.violation(env.get("trace_id"), who, "messaggio", why, from_=env["from"], to=env["to"],
                               type=env["type"])
        text = f"Contratto: messaggio scartato ({why})."
        if react == "ferma" and who in self.areas:
            self._halt(env, who, text + " Compito fermato: scrivi un messaggio per continuare.")
        self._warn_later(text)
        return False, why

    async def account(self, env: dict | None, area: str, seconds=None, tokens=None, joules=None) -> list[dict]:
        """A turno finito: confronta le misure con il bilancio del contratto dell'area. Restituisce i bilanci
        superati. env = None per un'area fuori dal bus: li' non c'e' un compito da fermare."""
        over = self.contracts.over_budget(area, seconds, tokens, joules)
        if not over:
            return over
        tid = env["trace_id"] if env else None
        react = "segnala"
        for o in over:
            react = self.violation(tid, area, "bilancio",
                                   f"{o['bilancio']}: {o['misura']} oltre il limite di {o['limite']}", **o)
        text = (f"Contratto: il turno dell'area {area} ha superato il bilancio ("
                + ", ".join(f"{o['bilancio']} {o['misura']} su {o['limite']}" for o in over) + ").")
        if react == "ferma" and env is not None:
            text += " Compito fermato: scrivi un messaggio per continuare."
            self._halt(env, area, text)
        if self.notify:
            await self.notify(text, "warn")
        return over

    def refuse_operation(self, env: dict | None, area: str, op: str) -> str:
        """Un'operazione fuori contratto non viene eseguita: qui si registra e si applica la reazione dell'area
        (restituita a chi chiama). env = None fuori da un compito: li' non c'e' niente da fermare."""
        react = self.violation(env["trace_id"] if env else None, area, "operazione",
                               f"operazione {op} fuori dal contratto", op=op)
        if react == "ferma" and env is not None:
            self._halt(env, area, f"Contratto: l'area {area} ha chiesto l'operazione {op}, che il suo contratto non "
                                  "prevede. Compito fermato: scrivi un messaggio per continuare.")
        return react

    # --------------------------------------------------------------- agenti
    def agent_for(self, area: dict) -> dict:
        g = area["swarms"][0]["agents"][0]
        merged = dict(self.profiles[g["profile"]])
        merged.update({k: v for k, v in g.items() if k != "profile"})
        if self.area_models.get(area["name"]):
            merged["model"] = self.area_models[area["name"]]
        merged["tools"] = self.contracts.operations(area["name"])   # FH-01: gli strumenti sono quelli del contratto
        merged["area"] = area["name"]
        merged["address"] = f"{area['name']}/{area['swarms'][0]['name']}/{g['name']}"
        return merged

    def area_profile(self, area: str, profile: str) -> dict:
        """Copia del profilo usato da un'area senza agenti (Talamo, Rete di default, Intermediario), con il modello
        scelto dal Moderatore per quell'area se c'e'."""
        p = dict(self.profiles[profile])
        if self.area_models.get(area):
            p["model"] = self.area_models[area]
        return p

    def agents(self) -> list[dict]:
        return [self.agent_for(a) for a in self.areas.values() if a["kind"] == "llm"]

    def route(self, area: dict, text: str) -> dict:
        low = text.lower()
        for r in area["routes"]:
            # al Moderatore solo una domanda vera: @Moderatore seguito da un "?" (non "@Moderatore: conferma ...")
            if r["when"] == "moderatore" and "@moderatore" in low and "?" in low[low.index("@moderatore"):]:
                return r
            if r["when"] == "done" and DONE_MARK.lower() in low:
                return r
            if r["when"] == "default":
                return r
        raise AssertionError("routes senza default")

    def destination(self, area_name: str) -> str:
        """Dove va di norma il testo di un'area (per dirlo all'agente nel prompt)."""
        return next(r["to"] for r in self.areas[area_name]["routes"] if r["when"] == "default")

    def _llm_handler(self, area: dict):
        async def handle(env: dict):
            if self.stopped:
                return
            pt = (area.get("passthrough") or {}).get(env["type"])
            if pt:
                self.bus.publish(envelope.reply(env, area["name"], pt["to"], pt["type"], env["content"]))
                return
            if self.max_turns is not None and self.turns >= self.max_turns:
                self.stopped = True
                self.log.emit("note", env["trace_id"], text="limite di turni raggiunto")
                if self.notify:
                    await self.notify(f"Raggiunto il limite di {self.max_turns} turni automatici. "
                                      "Scrivi un messaggio per continuare.", "warn")
                return
            if (self.verifier and self.destination(area["name"]) == self.verifier
                    and reserve_due(self.max_turns, self.turns, self.reserve)):
                # F2-11: i turni rimasti sono per la verifica, non per nuovo lavoro che nessuno controllerebbe
                left = self.max_turns - self.turns
                if not self.unverified:
                    # niente di nuovo da verificare (il Revisore ha appena parlato, o c'e' solo il piano):
                    # nuovo lavoro ora resterebbe senza verifica, quindi il compito si ferma qui
                    self.stopped = True
                    self.log.emit("note", env["trace_id"], text="limite di turni raggiunto",
                                  riserva="nessun lavoro da verificare", skipped=area["name"])
                    if self.notify:
                        await self.notify(f"Limite di {self.max_turns} turni: l'ultimo turno e' tenuto per la verifica "
                                          f"e l'area {area['name']} non puo' usarlo. Leggi l'ultimo messaggio e scrivi "
                                          "un messaggio per continuare.", "warn")
                    return
                self.reserve_used = True
                self.log.emit("note", env["trace_id"], text="turno di riserva alla verifica", skipped=area["name"])
                if self.notify:
                    await self.notify(f"Turni quasi finiti: il prossimo va al {self.verifier} per verificare lo "
                                      f"stato attuale invece che all'area {area['name']}.", "info")
                head = (f"TURNO DI RISERVA: restano {left} turni automatici (limite {self.max_turns}) e l'area "
                        f"{area['name']} non ne ha altri. Verifica lo stato attuale dei file ed esegui i test: se "
                        "passano scrivi [FATTO]; altrimenti riassumi per il Moderatore cosa manca e cosa correggere.")
                await self._tell(env, head)
                msg = f"{head}\n\nMessaggio che era diretto a {area['name']}:\n{env['content']}"
                self.bus.publish(envelope.reply(env, area["name"], self.verifier, "result", msg))
                return
            agent = self.agent_for(area)
            self.turns += 1
            advise = self.services.get("advisor")
            if advise:  # F2-07: parere di CPM01 registrato accanto alla scelta reale, non cambia niente
                await advise(env["trace_id"], area["name"], agent)
            sig0 = await self._ws_sig() if self.selection else None
            if self.selection:
                self.selection.start_turn()
            text = await self.run_agent(agent, env)
            if self.stopped:        # FH-01: nel turno un contratto con reazione "ferma" e' stato violato
                return
            if self.selection:
                sig1 = await self._ws_sig()
                changed = None if sig0 is None or sig1 is None else sig0 != sig1
                reason = self.selection.after_turn(agent["name"], area["name"], text, changed)
                self.log.emit("selection", env["trace_id"], agent=agent["name"], changed=changed, stop=reason)
                if reason:
                    await self._select_stop(env, reason)
                    return
            if area["name"] == self.verifier:
                self.unverified = False
            elif self.destination(area["name"]) == self.verifier:
                self.unverified = True   # lavoro che il Revisore deve ancora vedere
            if DONE_MARK.lower() in text.lower() and not any(r["when"] == "done" for r in area["routes"]):
                self.log.emit("note", env["trace_id"], text=f"[FATTO] di {agent['name']} ignorato: solo il Cervelletto chiude")
                if self.notify:
                    await self.notify(f"[FATTO] di {agent['name']} ignorato: solo il Revisore (Cervelletto) "
                                      "puo' chiudere il compito, dopo i test.", "warn")
            r = self.route(area, text)
            gate = self.services.get("test_gate")
            if r["when"] == "done" and gate:
                # F2-02: il completamento lo decide il codice eseguendo tutti i test, non il modello
                v = await gate(env["trace_id"], agent["name"])
                if v["ok"]:
                    text = f"{text}\n\n{v['message']}"
                else:
                    text = re.sub(r"\[fatto\]", "[FATTO respinto]", text, flags=re.I) + "\n\n" + v["message"]
                    want = "moderatore" if v.get("refused") else "default"
                    r = next((x for x in area["routes"] if x["when"] == want),
                             next(x for x in area["routes"] if x["when"] == "default"))
            elif gate and area["name"] == self.verifier and r["when"] == "default" and not self.asked_verdict:
                # I-49: il Revisore non ha scritto [FATTO]. Il controllo dei test parte lo stesso. Se i test passano
                # tutti, la revisione non va al Coder, che riscriverebbe codice gia' giusto: torna una volta al
                # Revisore, che deve scegliere tra [FATTO] e modifiche precise. A chiudere resta il Revisore.
                v = await gate(env["trace_id"], agent["name"], GATE_REVIEW)
                if v["ok"] and v.get("projects"):
                    self.asked_verdict = True
                    ask = VERDICT_ASK.format(tests=v["message"])
                    await self._tell(env, ask)
                    self.log.emit("note", env["trace_id"], text="verdetto chiesto al Revisore", agent=agent["name"])
                    self.bus.publish(envelope.reply(env, agent["address"], area["name"], "review", f"{text}\n\n{ask}"))
                    return
            self.bus.publish(envelope.reply(env, agent["address"], r["to"], r["type"], text or "(nessun messaggio)"))
        return handle

    async def _to_moderator(self, env: dict):
        self.outcome = env
        self.stopped = True  # il compito torna al Moderatore: niente altri turni automatici

    # --------------------------------------------------------------- avvio
    def start(self, text: str) -> dict:
        """Nuovo compito: un percept dal Moderatore all'area d'ingresso, con un trace_id nuovo."""
        self.outcome, self.turns, self.stopped, self.last_label, self.last_hint = None, 0, False, None, None
        self.unverified = self.reserve_used = self.asked_verdict = False
        if self.selection:
            self.selection.reset()
        env = envelope.make(MODERATORE, self.cfg["entry"], "percept", text)
        self.bus.publish(env)
        return env

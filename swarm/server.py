"""Swarm AI locale: modelli Ollama che collaborano per aree, con moderazione via browser.
Avvio:  .venv\\Scripts\\python.exe swarm\\server.py   ->  http://127.0.0.1:<port di config.json> (8766)

Interfaccia (F2-04): vista del cervello (aree, connessioni, traffico dei messaggi), chat di gruppo (entra dal
Talamo), chat diretta con un singolo agente (sola lettura, fuori dal bus) e cartella condivisa dei progetti
(= workspace) con coda: un progetto alla volta, consegna in COMPITO.md, esito in memory/progetti.jsonl.

Modalita' persistente (FA-01): coda, progetto in corso, sessione e interruttore dell'autonomia stanno in
memory/stato.json e tornano al riavvio; il progetto interrotto riparte dalla testa della coda. Con l'autonomia
accesa lo swarm riprende la coda e scrive proposte da solo, ma solo quando il PC e' libero (core/persist.py).
Figura proattiva (FA-02): l'area «Rete di default» scrive proposte in memory/proposte.json; non avvia compiti:
una proposta diventa un progetto solo quando il Moderatore la approva (core/proactive.py).
"""
from __future__ import annotations

import asyncio
import json
import os
import platform
import re
import shutil
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

import monitor
from core import amigdala, homeostasis
from core.brain import GATE_DONE, GATE_END, GATE_REVIEW, Brain
from core.events import EventLog
from core.memory import Memory
from core.selection import STOP, WARN
from core.snapshot import Snapshots, SnapshotError
from core.testgate import TestGate
from core.advisor import Advisor, AdvisorError
from core.reserve import TurnDemand
from core import energy
from core import explore
from core import brainview, projects
import sik_api
from core import persist, proactive, stages
from core import collaudo, intermediary
from core import approval
from core import providers
from core import shell
from core import genome
from core import events as eventlog
from core.snapshot import EXCLUDE_DIRS
from tools import TOOL_SPECS, Tools

BASE = Path(__file__).resolve().parent
SYSTEM_NAME = {"Darwin": "macOS"}.get(platform.system(), platform.system()) + " " + platform.release()
# FA-15: in un contenitore il codice e' in sola lettura e tutto cio' che cambia sta in SWARM_DATI
DATA = Path(os.environ.get("SWARM_DATI") or BASE.parent)
CFG_PATH = (DATA if os.environ.get("SWARM_DATI") else BASE) / "config.json"
BRAIN_PATH = (DATA if os.environ.get("SWARM_DATI") else BASE) / "brain.json"
SESS_DIR = DATA / "sessions"
SESS_DIR.mkdir(exist_ok=True)
SNAP_DIR = DATA / "snapshots"
MEMORY_PATH = DATA / "memory" / "episodes.jsonl"
CPM_PATH = DATA / "memory" / "cpm01.json"
DEMAND_PATH = DATA / "memory" / "turn_demand.json"
REPLAY_DIR = DATA / "memory" / "replay"          # F2-09: registri di prova (fuori dal workspace)
REPLAY_ARCHIVE = DATA / "archive" / "replay"
PROJECTS_PATH = DATA / "memory" / "progetti.jsonl"   # F2-04: esiti dei progetti messi in coda
STATE_PATH = DATA / "memory" / "stato.json"          # FA-01: cio' che deve tornare dopo un riavvio
PROPOSALS_PATH = DATA / "memory" / "proposte.json"   # FA-02: proposte della Rete di default
PLANS_DIR = DATA / "piani"                           # FA-06: piani a tappe, fuori dal workspace
STAGES_PATH = DATA / "memory" / "tappe.json"         # FA-06: tappe chiuse e tentativi
INTER_PATH = DATA / "memory" / "intermediario.json"  # FA-10: istruzioni preparate dall'Intermediario
COLLAUDO_PATH = DATA / "memory" / "collaudo.json"    # FA-16: tentativi del Collaudatore per tappa
REPORT_DIR = DATA / "report"                         # report di monitoraggio (l'Intermediario li puo' leggere)
CHARS_PER_TOKEN = 3.2  # stima prudente per codice + italiano
READ_TOOLS = ("list_dir", "read_file", "search_files")     # F2-04: la chat diretta e' di sola lettura
# I-50: chiude l'esito dei test che gli agenti leggono dopo una revisione senza [FATTO] e con test non superati
REVIEW_FACTS = ("\nQuesto e' l'esito dell'esecuzione di tutti i test della cartella, fatta dal sistema: vale piu' dei "
                "conteggi scritti nei messaggi. Le correzioni partono dai test elencati qui; chi rivede li riesegue.")
# I-51: una risposta fermata dal limite di uscita lascia nel testo la chiamata allo strumento, che non e' mai partita.
# Visto dal vivo il 20/12: 7 turni del Coder con edit_file sull'intera funzione, 4096 token esatti, nessun file scritto.
LEAK = re.compile(r"<tool_call>|<function=[\w.-]+>")
LEAK_NAME = re.compile(r"<function=([\w.-]+)>")
MAX_CUT_RETRIES = 2
CUT_NOTE = ("[Sistema]: la tua risposta e' stata troncata dal limite di uscita ({n} token) mentre scrivevi una chiamata "
            "a {tool}: la chiamata NON e' partita e nessun file e' stato modificato. Rifalla piu' corta. Con edit_file "
            "metti in old_text SOLO le poche righe da cambiare, copiate esatte (non l'intera funzione), e in new_text "
            "le righe nuove; fai una modifica per chiamata, anche piu' chiamate di fila. Solo per un file corto puoi "
            "usare write_file con il contenuto completo.")
REPEATED = re.compile(r"(.{20,200}?)(?:\s*\1){3,}", re.S)


def cut_call(content: str) -> tuple[str, str] | None:
    """Chiamata a uno strumento rimasta nel testo: (testo scritto prima della chiamata, nome dello strumento)."""
    m = LEAK.search(content)
    if not m:
        return None
    name = LEAK_NAME.search(content, m.start())
    return content[:m.start()].rstrip(), (name.group(1) if name else "uno strumento")


def squeeze(text: str) -> str:
    """Una frase ripetuta piu' di tre volte di fila resta una volta sola: un modello in ripetizione riempirebbe il
    contesto dei turni successivi (visto dal vivo: 14.000 caratteri della stessa riga)."""
    return REPEATED.sub(lambda m: m.group(1).rstrip() + " (frase ripetuta piu' volte: tolta)", text)


def load_cfg() -> dict:
    return json.loads(CFG_PATH.read_text(encoding="utf-8"))


def genome_store() -> Path:
    """F2-13: registro e versioni del genoma, accanto allo stato salvato (cosi' i test non toccano quello vero)."""
    return STATE_PATH.parent / "genoma"


def apply_settings(cfg: dict, new, areas: tuple = ()) -> None:
    """Applica a cfg le sole chiavi che il Moderatore puo' cambiare da "Impostazioni". areas = le aree che usano
    un modello: solo per quelle vale area_models (I-66); un valore vuoto riporta l'area al modello predefinito."""
    new = new if isinstance(new, dict) else {}
    if isinstance(new.get("area_models"), dict):
        am = {k: v.strip() for k, v in new["area_models"].items() if k in areas and isinstance(v, str) and v.strip()}
        if am:
            cfg["area_models"] = am
        else:
            cfg.pop("area_models", None)
    for k in EDITABLE & new.keys():
        cfg[k] = new[k]
    cfg["auto_approve_commands"] = cfg.get("auto_approve_commands") is True
    for na in new.get("agents") or []:
        for a in cfg["agents"]:
            if isinstance(na, dict) and a["name"] == na.get("name"):
                for k in AGENT_EDITABLE & na.keys():
                    a[k] = na[k]


class LiveLog(EventLog):
    """Registro eventi che avvisa anche l'interfaccia (F2-04). emit() puo' arrivare da un altro thread."""

    def __init__(self, path, listener):
        super().__init__(path)
        self.listener = listener

    def emit(self, ev: str, trace_id: str | None = None, **data) -> dict:
        rec = super().emit(ev, trace_id, **data)
        try:
            self.listener(rec)
        except Exception:  # noqa: BLE001  la vista non deve mai fermare lo swarm
            pass
        return rec


class Swarm:
    def __init__(self):
        self.cfg = load_cfg()
        self.tools = Tools(self.cfg, self.request_approval)
        self.clients: set[WebSocket] = set()
        self.transcript: list[dict] = []
        self.state = "idle"          # idle | running | paused
        self.detail = ""
        self.current_agent: str | None = None
        self.run_task: asyncio.Task | None = None
        self.resume_event = asyncio.Event()
        self.resume_event.set()
        self.inbox: list[str] = []   # messaggi del moderatore arrivati durante un turno
        self.approvals: dict[str, dict] = {}
        self.loaded_model: str | None = None
        self.last_stats: dict = {}
        self.http = httpx.AsyncClient(timeout=httpx.Timeout(None, connect=10))
        self.current_trace: str | None = None
        self.swaps = homeostasis.Swaps()
        self.energy = energy.TaskEnergy(monitor.energy_j)   # F2-05: energia lorda/netta per compito e scambio
        self.task_res = {"ram_min_gb": None, "swap_max_pct": None}
        self.gate = TestGate(Path(self.cfg["workspace"]))
        self.task_gate: bool | None = None   # ultimo verdetto del controllo dei test nel compito
        self.task_gate_why: str | None = None  # I-49: da dove viene quel verdetto ([FATTO], revisione, fine compito)
        self.gate_refused = False            # il Moderatore ha rifiutato il controllo in questo compito
        self.task_bad: list[str] = []        # I-50: nomi dei test non superati all'ultimo controllo del compito
        self.advisor: Advisor | None = None  # F2-07, creato al primo compito (servono le dimensioni dei modelli)
        self.turn_tokens = 0
        # F2-04: vista del cervello, chat diretta e coda dei progetti
        try:
            self.loop: asyncio.AbstractEventLoop | None = asyncio.get_running_loop()
        except RuntimeError:
            self.loop = None
        self.evq: asyncio.Queue = asyncio.Queue()   # eventi del registro verso l'interfaccia, in ordine
        self.run_channel: str | None = None          # nome dell'agente se il turno in corso e' una chat diretta
        self.queue: list[str] = []                   # progetti in attesa
        self.queue_task: asyncio.Task | None = None
        self.run_project: str | None = None
        self.project_last = projects.load_outcomes(PROJECTS_PATH)
        self.stages = stages.StageStore(STAGES_PATH)          # FA-06: progetti a tappe
        self.stage_runs: dict[str, int] = {}                  # giri fatti da quando il Moderatore ha inviato il progetto
        self.stage_turns: int | None = None                   # limite di turni del giro in corso, se il piano lo fissa
        self.stops = 0                                        # Stop premuti: un giro fermato non conta come tentativo
        # FA-01: stato che torna dopo un riavvio; FA-02: proposte della Rete di default
        self.persist = persist.StateStore(STATE_PATH)
        self.proposals = proactive.ProposalStore(PROPOSALS_PATH)
        self.shutting_down = False
        self.queue_hold = False                      # coda ripristinata, in attesa di ripartire
        self.resumed: dict | None = None             # che cosa e' stato ripristinato all'avvio
        self.run_kind: str | None = None             # "ciclo" mentre la Rete di default scrive proposte
        self.auto_why = ""                           # perche' l'autonomia sta aspettando (per l'interfaccia)
        self._auto_sent: tuple | None = None
        self.idle_fn = persist.user_idle_s           # sostituibile nei test
        self.cycle_poll_s = 2.0                      # ogni quanto un ciclo di proposte controlla i suoi tetti
        # FA-10: Intermediario (fuori dal bus). Risponde subito a swarm fermo, altrimenti tra un passo e l'altro.
        self.inter = intermediary.InstructionStore(INTER_PATH)
        self.collaudo = collaudo.Store(COLLAUDO_PATH)   # FA-16: criterio di accettazione scritto dal Collaudatore
        self.inter_busy = False                      # un suo turno e' in corso
        self.inter_analysis = False                  # l'ultima domanda chiede solo un'analisi: niente strumento istruzione
        self.inter_todo = False                      # il Moderatore gli ha scritto e aspetta la risposta
        self.inter_task: asyncio.Task | None = None  # il suo turno quando lo swarm non sta lavorando
        # F2-13: genoma in vigore (numero e impronta della voce di registro) ed eventuale errore dei file
        self.brain: Brain | None = None
        self.genome_rec: dict | None = None
        self.genome_error: str | None = None
        self.genome_text = ""
        saved = self.persist.load()
        aut = persist.settings(self.cfg)
        self.autonomy: bool = saved["autonomia"] if saved["autonomia"] is not None else aut["attiva"]
        self.idle_gate = persist.IdleGate(aut["campioni"])
        self.session_file = self._resume_session(saved.get("session")) or self._new_session_file()
        self._new_brain()
        self._replay_view()
        self._restore_queue(saved)

    # ------------------------------------------------------------------ util
    def _new_session_file(self) -> Path:
        return SESS_DIR / f"session_{datetime.now():%Y%m%d_%H%M%S}.json"

    # ------------------------------------------------- FA-01: modalita' persistente
    def _resume_session(self, name: str | None) -> Path | None:
        """Riapre la sessione che era in corso: trascrizione e registro eventi continuano negli stessi file."""
        if not name or not re.fullmatch(r"session_\d{8}_\d{6}\.json", name):
            return None
        p = SESS_DIR / name
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(data, list):
            return None
        self.transcript = [e for e in data if isinstance(e, dict)]
        return p

    def _replay_view(self):
        """Contatori e attivita' della vista ricostruiti dal registro eventi della sessione ripresa."""
        try:
            recs = eventlog.load(self.events.path)
        except (OSError, ValueError):
            return
        for rec in recs:
            try:
                self.view.apply(rec)
            except Exception:  # noqa: BLE001  un evento vecchio o rovinato non deve impedire l'avvio
                pass

    def _restore_queue(self, saved: dict):
        ws = Path(self.cfg["workspace"])
        rec = persist.recover(saved, lambda n: projects.project_path(ws, n) is not None and bool(projects.brief(ws, n)))
        if rec["queue"] or rec["dropped"]:
            self.queue = rec["queue"]
            self.queue_hold = bool(self.queue)     # non riparte da sola qui: decide l'autonomia o il Moderatore
            self.resumed = rec
            self.events.emit("resume", None, queue=rec["queue"], interrupted=rec["interrupted"],
                             dropped=rec["dropped"])
        self.save_state()

    def save_state(self):
        if not self.shutting_down:   # in chiusura lo stato resta com'era: al riavvio la coda riprende da li'
            self.persist.save(self.queue, self.run_project, self.session_file.name, self.autonomy)

    async def after_start(self):
        r = self.resumed
        if not r:
            return
        parts = []
        if r["queue"]:
            names = [f"{n} (interrotto a meta')" if n == r["interrupted"] else n for n in r["queue"]]
            parts.append("Coda dei progetti ripristinata: " + ", ".join(names) + ". "
                         + ("Riparte da sola quando il PC e' libero, oppure premi Riprendi coda nella scheda Progetti."
                            if self.autonomy else "L'autonomia e' spenta: premi Riprendi coda nella scheda Progetti."))
        if r["dropped"]:
            parts.append("Non piu' in coda perche' la cartella o la consegna non ci sono piu': " + ", ".join(r["dropped"]) + ".")
        await self.notice("Server riavviato. " + " ".join(parts), "warn")

    async def queue_resume(self) -> bool:
        """Fa ripartire la coda ripristinata dopo un riavvio."""
        self.queue_hold = False
        if not self.queue or self.queue_task is not None:
            return False
        self.queue_task = asyncio.create_task(self.queue_loop())
        return True

    def auto_payload(self) -> dict:
        return {"type": "auto", "on": self.autonomy, "why": self.auto_why, "hold": self.queue_hold,
                "queue": len(self.queue)}

    async def broadcast_auto(self, force: bool = False):
        key = (self.autonomy, self.auto_why, self.queue_hold, len(self.queue))
        if force or key != self._auto_sent:
            self._auto_sent = key
            await self.broadcast(self.auto_payload())

    async def set_autonomy(self, on: bool, why: str = ""):
        self.autonomy = bool(on)
        self.idle_gate.reset()
        self.auto_why = "" if self.autonomy else "spenta"
        self.save_state()
        self.events.emit("autonomy", None, on=self.autonomy, why=why)
        await self.broadcast_auto(force=True)

    async def autonomy_tick(self, s: dict) -> str | None:
        """Un controllo dell'autonomia. Restituisce che cosa ha avviato ("coda", "ciclo") oppure None.
        Avvia qualcosa solo con: autonomia accesa, swarm fermo, qualcosa da fare e PC libero per N controlli di fila."""
        if not self.autonomy:
            self.auto_why = "spenta"
            self.idle_gate.reset()
            return None
        if self.run_task or self.queue_task or self.approvals:
            self.auto_why = "lo swarm sta lavorando"
            self.idle_gate.reset()
            return None
        want = "coda" if (self.queue and self.queue_hold) else None
        if want is None:
            if self.pro_area() is None or not self.bus_engine:
                self.auto_why = "niente da fare"
                return None
            ok, why = proactive.due(self.proposals, self.pro_settings(), time.time())
            if not ok:
                self.auto_why = why
                self.idle_gate.reset()
                return None
            want = "ciclo"
        try:       # un modello dello swarm gia' in memoria? Lo dice Ollama, non il ricordo del server
            own = bool(await asyncio.wait_for(self.ollama_ps(), 8))
        except Exception:  # noqa: BLE001
            self.auto_why = "Ollama non risponde: nessun lavoro autonomo"
            self.idle_gate.reset()
            return None
        ok, why = persist.pc_free(await asyncio.to_thread(monitor.snapshot), s, self.idle_fn(), own)
        self.idle_gate.need = s["campioni"]
        if not self.idle_gate.feed(ok):
            todo = "riprendere la coda" if want == "coda" else "scrivere proposte"
            self.auto_why = (f"in attesa di {todo}: {why}" if not ok else
                             f"in attesa di {todo}: PC libero, controllo {self.idle_gate.count} di {s['campioni']}")
            return None
        self.idle_gate.reset()
        self.auto_why = ""
        if want == "coda":
            await self.notice("PC libero: riprendo la coda dei progetti ripristinata.", "info")
            await self.queue_resume()
            await self.broadcast_projects()
        else:
            self.start_cycle("autonomo")
        return want

    async def autonomy_loop(self):
        while True:
            s = persist.settings(self.cfg)
            await asyncio.sleep(s["controllo_s"])
            try:
                await self.autonomy_tick(s)
                await self.broadcast_auto()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001  l'autonomia non deve mai fermare il server
                pass

    # ------------------------------------------------- FA-02: Rete di default (proposte)
    def pro_area(self) -> dict | None:
        return next((a for a in self.brain.areas.values() if a["kind"] == "background"), None)

    def pro_settings(self) -> dict:
        return proactive.settings(((self.pro_area() or {}).get("params")))

    def pro_profile(self, ps: dict) -> dict:
        return self.brain.area_profile(self.pro_area()["name"], ps["profile"])

    def cycle_digest(self, ps: dict) -> tuple[str, dict]:
        ws = Path(self.cfg["workspace"])
        names = [p["name"] for p in projects.list_projects(ws)]
        return proactive.digest(self.project_last, self.memory.episodes(),
                                proactive.recent_events(SESS_DIR, ps["sessioni"]), self.proposals.items(),
                                names, ps["digest_chars"])

    async def cycle_call(self, prof: dict, messages: list[dict], ps: dict) -> tuple[str, dict]:
        """La sola chiamata al modello del ciclo: senza strumenti, risposta in JSON."""
        if providers.is_cloud(prof["model"]):
            r = await self.cloud_call(prof["model"], messages, None, ps["num_predict"], ps["temperature"], True)
            return r["content"], {"tokens": r["stats"]["gen_tokens"], "prompt_tokens": r["stats"]["prompt_tokens"],
                                  "load_s": 0}
        await self.ensure_model(prof["model"])
        body = {"model": prof["model"], "messages": messages, "stream": False, "keep_alive": "15m", "format": "json",
                "options": {"num_ctx": prof["num_ctx"], "num_predict": ps["num_predict"],
                            "temperature": ps["temperature"]}}
        if prof.get("think") is not None:
            body["think"] = bool(prof["think"])
        e0, t0 = monitor.energy_j(), time.monotonic()
        r = await self.http.post(self.cfg["ollama_host"] + "/api/chat", json=body)
        if r.status_code != 200:
            raise RuntimeError(f"Ollama {r.status_code}: {r.text[:200]}")
        data = r.json()
        self.swap_energy(prof["model"], e0, t0, data.get("load_duration", 0) / 1e9)
        return (data.get("message", {}).get("content", ""),
                {"tokens": data.get("eval_count", 0), "prompt_tokens": data.get("prompt_eval_count", 0),
                 "load_s": round(data.get("load_duration", 0) / 1e9, 1)})

    def start_cycle(self, trigger: str) -> bool:
        if self.run_task or self.pro_area() is None:
            return False
        self.run_kind = "ciclo"
        self.run_task = asyncio.create_task(self.run_cycle(trigger))
        return True

    async def run_cycle(self, trigger: str):
        """Un ciclo della Rete di default: rilegge i fatti, chiede proposte al modello, tiene solo quelle valide.
        Non avvia compiti e non scrive nel workspace. Tempo ed energia hanno un tetto: oltre, la chiamata e' fermata."""
        ps = self.pro_settings()
        t0, e0 = time.time(), monitor.energy_j()
        cyc = {"ts": round(t0, 1), "trigger": trigger, "esito": "errore", "proposte": 0, "scartate": [], "lette": 0}
        ok, sources, usage, model = [], {}, {}, None
        try:
            if self.inter_busy:              # FA-10: una risposta dell'Intermediario in corso finisce prima del ciclo
                await self.inter_quiet()
                t0, e0 = time.time(), monitor.energy_j()
            await self.set_state("running", "Rete di default: rileggo esiti e compiti...")
            text, sources = await asyncio.to_thread(self.cycle_digest, ps)
            self.events.emit("proactive", None, phase="inizio", area=proactive.AREA, trigger=trigger,
                             sources=len(sources), chars=len(text))
            prof = self.pro_profile(ps)
            model = prof["model"]
            await self.set_state(detail=f"Rete di default: scrivo proposte con {model} (al massimo {ps['budget_s']} s)")
            call = asyncio.create_task(self.cycle_call(prof, proactive.build_messages(text, ps["max_proposte"]), ps))
            try:
                while True:
                    done, _ = await asyncio.wait({call}, timeout=self.cycle_poll_s)
                    if done:
                        break
                    if time.time() - t0 > ps["budget_s"]:
                        raise proactive.ProposalError(f"budget di tempo superato ({ps['budget_s']} s)")
                    e = monitor.energy_j()
                    if e0 is not None and e is not None and e - e0 > ps["budget_j"]:
                        raise proactive.ProposalError(f"budget di energia superato ({ps['budget_j']} J)")
            finally:
                if not call.done():
                    call.cancel()
            raw, usage = call.result()
            items = proactive.parse(raw)
            names = [p["name"] for p in await asyncio.to_thread(projects.list_projects, Path(self.cfg["workspace"]))]
            ok, bad = proactive.validate(items, sources, self.proposals.items(), names, ps["max_proposte"])
            cyc.update(esito="ok" if ok else "nessuna proposta valida", scartate=bad[:10], lette=len(items))
        except asyncio.CancelledError:
            cyc["esito"] = "interrotto"
            if not self.shutting_down:
                await self.notice("Ciclo di proposte interrotto dal Moderatore.", "warn")
        except proactive.ProposalError as e:
            cyc["esito"] = str(e)
            await self.notice(f"Rete di default: ciclo fermato, {e}.", "warn")
        except Exception as e:  # noqa: BLE001
            cyc["esito"] = f"errore: {type(e).__name__}: {str(e)[:120]}"
            await self.notice(f"Rete di default: {cyc['esito']}", "error")
        finally:
            e1 = monitor.energy_j()
            cyc.update(secondi=round(time.time() - t0, 1), tokens=usage.get("tokens", 0),
                       prompt_tokens=usage.get("prompt_tokens", 0), model=model, proposte=len(ok),
                       gross_j=round(e1 - e0) if e0 is not None and e1 is not None and e1 >= e0 else None)
            cid = self.proposals.add_cycle(cyc)
            saved = self.proposals.add(ok, cid, sources) if ok else []
            self.events.emit("proactive", None, phase="fine", area=proactive.AREA, trigger=trigger, esito=cyc["esito"],
                             proposte=len(saved), scartate=len(cyc["scartate"]), seconds=cyc["secondi"],
                             tokens=cyc["tokens"], gross_j=cyc["gross_j"], model=model, ids=[p["id"] for p in saved])
            if saved:
                await self.notice(f"Rete di default: {len(saved)} nuove proposte nella scheda Proposte "
                                  f"({cyc['secondi']:.0f} s). Nessun compito e' stato avviato: decidi tu.", "ok")
            elif cyc["esito"] == "nessuna proposta valida":
                await self.notice(f"Rete di default: nessuna proposta valida in questo ciclo ({cyc['lette']} lette, "
                                  f"{len(cyc['scartate'])} scartate; i motivi sono nella scheda Proposte).", "warn")
            self.run_kind = None
            self.run_task = None
            self.current_agent = None
            self.resume_event.set()
            if trigger == "autonomo" and not self.queue:   # il PC e' del Moderatore: la VRAM torna libera
                try:
                    await self.unload()
                except Exception:  # noqa: BLE001
                    pass
            await self.set_state("idle", "")
            await self.broadcast_proposals()

    def proposals_payload(self) -> dict:
        ps = self.pro_settings()
        area = self.pro_area()
        return {"type": "proposals", "items": list(reversed(self.proposals.items()[-80:])),
                "stats": self.proposals.stats(), "cycles": list(reversed(self.proposals.data["cycles"][-5:])),
                "busy": self.run_kind == "ciclo", "available": area is not None and self.bus_engine,
                "model": self.brain.area_profile(area["name"], ps["profile"])["model"] if area else None,
                "settings": {k: ps[k] for k in ("max_proposte", "budget_s", "budget_j", "intervallo_h", "max_in_attesa")}}

    async def broadcast_proposals(self):
        await self.broadcast(self.proposals_payload())

    async def decide_proposal(self, pid: str, action: str, note: str = "", edit: dict | None = None,
                              queue: bool = False) -> dict:
        """La decisione del Moderatore. Approvare un progetto crea la cartella con la consegna nella cartella
        condivisa (e lo mette in coda solo se richiesto); approvare una proposta di tipo swarm la registra soltanto:
        nessun agente puo' modificare lo swarm."""
        p = self.proposals.get(pid)
        if p is None or p.get("stato") != "nuova":
            raise proactive.ProposalError("proposta non trovata o gia' decisa")
        if action not in ("approva", "rifiuta"):
            raise proactive.ProposalError("decisione non valida")
        edit = edit if isinstance(edit, dict) else {}
        project = None
        if action == "approva" and p["tipo"] == "progetto":
            name = str(edit.get("cartella") or p["cartella"]).strip()
            brief = str(edit.get("consegna") or p["consegna"]).strip()
            if "unittest" not in brief:
                brief += ("\n\nRegole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file "
                          "test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.")
            path = await asyncio.to_thread(projects.create, Path(self.cfg["workspace"]), name, brief)
            project = path.name
        rec = self.proposals.decide(pid, "approvata" if action == "approva" else "rifiutata", note, edit)
        if project:
            rec["project"] = project
            self.proposals.save()
        self.events.emit("proposal_decision", None, id=pid, tipo=rec["tipo"], stato=rec["stato"], project=project,
                         modificata=bool(rec.get("modificata")))
        if project and queue and self.bus_engine:
            await self.queue_add([project])
        return rec

    def _new_brain(self):
        """Motore per aree (F0): bus, connettoma e aree da brain.json; registro eventi accanto alla sessione.
        F2-13: i file si caricano solo se il genoma e' valido (tipi, intervalli, struttura, contratti). All'avvio un
        genoma non valido ferma il server; a una nuova sessione resta il cervello di prima, con un avviso."""
        stem = self.session_file.stem.replace("session_", "")
        self.events = LiveLog(SESS_DIR / f"events_{stem}.jsonl", self.on_event)
        self.metrics_file = SESS_DIR / f"metrics_{stem}.json"
        services = {"llm": self.llm_call, "ws_signature": lambda: self.snaps.signature(),
                    "loaded_model": lambda: self.loaded_model, "memory": self.memory, "stats": self.stats_now,
                    "unload": self.unload, "amigdala": self.assess_command, "tell": self.tell}
        if self.cfg.get("test_gate", True):
            services["test_gate"] = self.test_gate
        if (self.cfg.get("cpm01") or {}).get("enabled", True):
            services["advisor"] = self.advise
        try:
            brain_text = BRAIN_PATH.read_text(encoding="utf-8")
            brain_cfg = json.loads(brain_text)
            errs = genome.validate(public_cfg(self.cfg), brain_cfg)
        except (OSError, ValueError) as e:
            brain_cfg, brain_text, errs = None, "", [f"brain.json non leggibile: {e}"]
        self.genome_error = "; ".join(errs)[:1500] if errs else None
        if errs:
            if self.brain is None:
                raise genome.GenomeError("genoma non valido, il server non parte: " + "; ".join(errs))
            brain_cfg = self.brain.cfg               # i file di adesso non si caricano: resta il cervello di prima
        else:
            self.genome_text = brain_text
        self.brain = Brain(brain_cfg, self.cfg["agents"], self.events, self.run_agent_bus, self.notice, services)
        self.brain.area_models = dict(self.cfg.get("area_models") or {})    # I-66: scelte del Moderatore per area
        self.view = brainview.BrainView(list(self.brain.areas))
        if errs:
            self.events.emit("genome", None, valido=False, errore=self.genome_error[:400],
                             **{k: (self.genome_rec or {}).get(k) for k in ("n", "impronta")})
        else:
            self.genome_sync("avvio")

    def genome_sync(self, origine: str, motivo: str = ""):
        """F2-13: se il genoma in vigore e' cambiato lo aggiunge al registro; in ogni caso lo scrive nel registro
        eventi della sessione, cosi' ogni sessione dice con quale genoma ha lavorato."""
        try:
            reg = genome.Registry(genome_store())
            if not motivo:
                motivo = "prima registrazione" if reg.last() is None else "file cambiati dall'ultima registrazione"
            rec = reg.sync(public_cfg(self.cfg), self.brain.cfg, self.genome_text, origine, motivo)
        except (OSError, ValueError) as e:
            self.events.emit("note", None, text="registro del genoma non scritto", error=str(e)[:200])
            return
        self.genome_rec = genome.brief(rec)
        self.events.emit("genome", None, valido=True, n=rec["n"], impronta=rec["impronta"], origine=rec["origine"],
                         nuova=rec["nuova"], cambi=len(rec.get("cambi") or []))

    # ------------------------------------------------- F2-04: vista del cervello
    def on_event(self, rec: dict):
        """Ogni evento del registro va in coda per l'interfaccia (anche da un thread di lavoro)."""
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self.evq.put_nowait, rec)

    async def event_pump(self):
        while True:
            rec = await self.evq.get()
            try:
                msg = self.view.apply(rec)
                if msg is not None:
                    await self.broadcast({"type": "brain", "ev": msg, "counters": self.view.counters()})
            except Exception:  # noqa: BLE001
                pass

    def brain_structure(self) -> dict:
        return brainview.structure(self.brain.cfg, self.brain.agents(), self.brain.profiles, self.brain.area_models)

    # ------------------------------------------------- I-66: modello per area e modelli in cloud
    def model_areas(self) -> list[dict]:
        """Le aree che usano un modello, con quello in vigore e quello predefinito (brain.json e profili)."""
        out = []
        for a in self.brain.areas.values():
            prof = (a.get("params") or {}).get("profile")
            if a["kind"] == "llm":
                g = a["swarms"][0]["agents"][0]
                out.append({"area": a["name"], "agente": g["name"],
                            "predefinito": g.get("model") or self.brain.profiles[g["profile"]]["model"]})
            elif prof in self.brain.profiles:
                out.append({"area": a["name"], "agente": a["name"], "predefinito": self.brain.profiles[prof]["model"]})
        for o in out:
            o["scelto"] = self.brain.area_models.get(o["area"], "")
            o["modello"] = o["scelto"] or o["predefinito"]
        return out

    async def models_payload(self) -> dict:
        try:
            tags = (await self.http.get(self.cfg["ollama_host"] + "/api/tags", timeout=8)).json()["models"]
            local = sorted(m["name"] for m in tags)
        except Exception:  # noqa: BLE001
            local = []
        cloud = await asyncio.to_thread(providers.all_models)
        return {"type": "models", "models": local + cloud, "providers": providers.status(),
                "areas": self.model_areas()}

    async def cloud_call(self, model: str, messages: list[dict], tools: list[dict] | None, num_predict: int,
                         temperature: float | None, json_mode: bool = False) -> dict:
        """Una chiamata a un modello in cloud, in un thread. Gli errori del provider diventano RuntimeError, come
        quelli di Ollama: chi chiama li tratta allo stesso modo."""
        try:
            return await asyncio.to_thread(providers.chat, model, messages, tools, num_predict, temperature, json_mode)
        except providers.ProviderError as e:
            raise RuntimeError(str(e)) from None

    @property
    def bus_engine(self) -> bool:
        return self.cfg.get("engine", "classic") == "bus"

    @property
    def snaps(self) -> Snapshots:
        return Snapshots(Path(self.cfg["workspace"]), SNAP_DIR)

    @property
    def memory(self) -> Memory:
        return Memory(MEMORY_PATH, Path(self.cfg["workspace"]))

    async def stats_now(self) -> dict:
        return dict(monitor.snapshot(), loaded_model=self.loaded_model)

    def agent(self, name: str) -> dict:
        return next(a for a in self.cfg["agents"] if a["name"] == name)

    def other(self, name: str) -> str:
        return next(a["name"] for a in self.cfg["agents"] if a["name"] != name)

    async def broadcast(self, msg: dict):
        dead = []
        data = json.dumps(msg, ensure_ascii=False)
        for ws in list(self.clients):
            try:
                await ws.send_text(data)
            except Exception:  # noqa: BLE001
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)

    async def set_state(self, state: str | None = None, detail: str | None = None):
        if state is not None:
            self.state = state
        if detail is not None:
            self.detail = detail
        await self.broadcast({"type": "state", "state": self.state, "detail": self.detail,
                              "agent": self.current_agent, "loaded_model": self.loaded_model,
                              "channel": self.run_channel, "project": self.run_project})

    async def notice(self, text: str, level: str = "info"):
        await self.add_entry({"kind": "system", "text": text, "level": level})

    async def tell(self, trace_id: str | None, text: str, level: str = "info", shown: str | None = None):
        """I-49: messaggio del sistema che anche gli agenti leggono, al loro prossimo turno nel compito. Un avviso
        normale (notice) lo vede solo il Moderatore: gli agenti ricevono la chat del compito, non le buste del bus.
        `shown` e' il testo breve per la chat, quando quello per gli agenti e' lungo."""
        entry = {"kind": "system", "text": shown or text, "level": level, "per_agenti": text}
        if trace_id:
            entry["trace_id"] = trace_id
        await self.add_entry(entry)

    async def add_entry(self, entry: dict):
        entry.setdefault("id", uuid.uuid4().hex[:10])
        entry.setdefault("ts", time.time())
        self.transcript.append(entry)
        await self.broadcast({"type": "entry", "entry": entry})
        self.save()

    def save(self):
        # FA-01: scrittura atomica, cosi' un arresto a meta' non lascia una sessione troncata
        tmp = self.session_file.with_name(self.session_file.name + ".tmp")
        try:
            tmp.write_text(json.dumps(self.transcript, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.session_file)
        except OSError:
            pass

    # ------------------------------------------------------------- approvals
    def amigdala_llm(self):
        """Valutatore LLM dell'Amigdala (config "amigdala_llm"): "loaded" = il modello gia' in memoria."""
        mode = self.cfg.get("amigdala_llm", "loaded")
        if not mode:
            return None
        target = self.loaded_model if mode == "loaded" else mode
        prof = next((p for p in self.brain.agents() if p["model"] == target), None)
        if prof is None:
            if mode == "loaded":
                return None
            prof = {"model": mode, "num_ctx": 32768}

        async def call(msgs):
            return await self.llm_call(prof, msgs, {"num_predict": 128, "temperature": 0})
        return call

    async def assess_command(self, command: str, cwd: str | None = None) -> dict:
        ws = self.cfg["workspace"]
        return await amigdala.assess(command, cwd or ws, ws, self.amigdala_llm())

    async def take_snapshot(self, label: str):
        """F1-07: istantanea del workspace prima di un comando approvato (solo se e' cambiato)."""
        try:
            meta = await asyncio.to_thread(self.snaps.take_if_changed, label, self.current_trace)
        except (SnapshotError, OSError) as e:
            await self.notice(f"Istantanea del workspace non presa: {e}", "warn")
            return
        if meta:
            self.events.emit("snapshot", self.current_trace, id=meta["id"], files=meta["files"], label=label[:120])
            await self.broadcast({"type": "snapshots", "items": self.snaps.list()[-20:]})

    async def auto_decide(self, agent: str, command: str, cwd: str, risk: dict | None) -> tuple[bool, str]:
        """Risposta dell'approvazione automatica a una richiesta (regola in core/approval.py), registrata."""
        ok, why = approval.decide(agent, command, cwd, risk, Path(self.cfg["workspace"]))
        self.events.emit("auto_approval", self.current_trace, agent=agent, command=command[:300], ok=ok, why=why)
        if ok:
            return True, ""
        await self.notice(f"Approvazione automatica: rifiutato a {agent} «{command[:160]}» ({why}).", "warn")
        return False, f"Rifiutato dall'approvazione automatica ({why}). {approval.NOTE}"

    async def auto_approve_changed(self, why: str = ""):
        """L'interruttore e' cambiato: lo registra e, se ora e' acceso, risponde alle richieste gia' in attesa."""
        on = bool(self.cfg.get("auto_approve_commands"))
        self.events.emit("auto_approve", None, on=on, why=why)
        if not on:
            return
        for ap in list(self.approvals.values()):
            if not ap["future"].done():
                ap["future"].set_result(await self.auto_decide(ap["agent"], ap["command"], ap["cwd"], ap.get("risk")))

    async def set_auto_approve(self, on: bool, why: str = ""):
        """Interruttore dell'approvazione automatica (tasto nell'intestazione). Resta in config.json."""
        self.cfg["auto_approve_commands"] = bool(on)
        try:
            CFG_PATH.write_text(json.dumps(public_cfg(self.cfg), indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            await self.notice(f"Impostazione non salvata su disco ({e}): vale fino al prossimo riavvio.", "warn")
        await self.broadcast({"type": "config", "cfg": public_cfg(self.cfg)})
        await self.auto_approve_changed(why)

    async def update_settings(self, new) -> bool:
        """Impostazioni salvate dal Moderatore (tasto ⚙). F2-13: le modifiche si provano su una copia; se il genoma
        non resta valido non si salva niente e il modulo torna ai valori veri. True se sono state salvate."""
        cand = json.loads(json.dumps(public_cfg(self.cfg)))
        areas = tuple(o["area"] for o in self.model_areas())
        apply_settings(cand, new, areas)
        errs = genome.validate(cand, self.brain.cfg)
        if errs:
            self.events.emit("genome", None, valido=False, respinta="Impostazioni", errore="; ".join(errs)[:400])
            await self.notice("Impostazioni NON salvate: " + "; ".join(errs)[:700], "warn")
            await self.broadcast({"type": "config", "cfg": public_cfg(self.cfg)})
            return False
        auto_before = bool(self.cfg.get("auto_approve_commands"))
        models_before = dict(self.brain.area_models)
        apply_settings(self.cfg, new, areas)
        self.brain.area_models = dict(self.cfg.get("area_models") or {})
        CFG_PATH.write_text(json.dumps(public_cfg(self.cfg), indent=2, ensure_ascii=False), encoding="utf-8")
        self.genome_sync("moderatore", "Impostazioni")
        await self.broadcast({"type": "config", "cfg": public_cfg(self.cfg), "brain": self.brain_structure(),
                              "genome": self.genome_rec})
        await self.notice("Impostazioni salvate.", "ok")
        if self.brain.area_models != models_before:
            await self.models_changed(models_before)
        if self.cfg["auto_approve_commands"] != auto_before:
            await self.auto_approve_changed("Impostazioni")
        await self.broadcast_projects()   # il workspace (cartella condivisa) puo' essere cambiato
        return True

    async def models_changed(self, before: dict):
        """I-66: dopo un cambio di modello per area. Lo registra, avvisa di cio' che esce dal PC e delle coppie che
        il Moderatore aveva escluso, e aggiorna i menu della pagina."""
        now = self.brain.area_models
        excluded = {(e.get("area"), e.get("model")): e.get("reason") or "" for e in
                    (self.cfg.get("explore") or {}).get("exclude") or []}
        for area in sorted(set(before) | set(now)):
            if before.get(area) == now.get(area):
                continue
            m = now.get(area)
            self.events.emit("area_model", None, area=area, before=before.get(area), after=m)
            sp = providers.split(m)
            if sp:
                await self.notice(f"{area} usa ora un modello in cloud ({m}): i messaggi dell'area e i file che "
                                  f"legge vengono inviati a {providers.PROVIDERS[sp[0]]['nome']}, a pagamento secondo "
                                  "il tuo contratto con il provider.", "warn")
            if m and (area, m) in excluded:
                await self.notice(f"{area}: {m} era tra le coppie escluse ({excluded[(area, m)]}). Vale la tua "
                                  "scelta di adesso; l'esclusione continua a valere per le promozioni automatiche.",
                                  "warn")
        self.advisor = None                 # CPM01 si ricrea al prossimo compito con i modelli di adesso
        await self.broadcast(await self.models_payload())
        await self.broadcast_inter()
        await self.broadcast_proposals()

    async def request_approval(self, agent: str, command: str, cwd: str):
        t0 = time.time()
        risk = await self.assess_command(command, cwd)
        self.events.emit("amigdala", self.current_trace, agent=agent, command=command[:300],
                         rule=risk["rule"], rule_why=risk["rule_why"], llm=risk["llm"], llm_why=risk["llm_why"],
                         final=risk["final"], seconds=round(time.time() - t0, 1))
        if risk["auto_block"]:
            await self.notice(f"Amigdala: comando di {agent} bloccato ({risk['rule_why']}): {command[:200]}", "warn")
            return False, f"Bloccato dall'Amigdala: {risk['rule_why']}. Non riprovarlo: cerca un'altra strada."
        if self.cfg.get("auto_approve_commands"):     # interruttore del Moderatore: risponde la regola fissa
            ok, note = await self.auto_decide(agent, command, cwd, risk)
            if ok:
                await self.take_snapshot(f"prima di: {command[:100]}")
            return ok, note
        aid = uuid.uuid4().hex[:8]
        fut = asyncio.get_running_loop().create_future()
        self.approvals[aid] = {"future": fut, "agent": agent, "command": command, "cwd": cwd, "risk": risk}
        await self.broadcast({"type": "approval", "id": aid, "agent": agent, "command": command, "cwd": cwd,
                              "risk": risk})
        await self.set_state(detail=f"{agent} attende approvazione comando")
        try:
            ok, note = await fut
        finally:
            self.approvals.pop(aid, None)
            await self.broadcast({"type": "approval_done", "id": aid})
        if ok:
            await self.take_snapshot(f"prima di: {command[:100]}")
        return ok, note

    async def test_gate(self, trace_id: str, agent: str, why: str = GATE_DONE) -> dict:
        """F2-02: al [FATTO] il codice esegue tutti i test dei progetti toccati (dopo l'approvazione del Moderatore).
        I-49: lo stesso controllo parte anche senza [FATTO]: dopo una revisione che non lo contiene (why =
        revisione) e a fine compito, se il compito si ferma per limite di turni o per la Selezione (why = fine
        compito). Cosi' il verdetto viene dalla prova e non dipende da una parola scritta da un modello."""
        gate = self.gate
        plan = await asyncio.to_thread(gate.plan)
        runs, refused = [], False
        if not plan["missing"] and not plan["shrunk"]:
            for pr in plan["projects"]:
                tests = plan["tests"][pr]
                if not tests:
                    continue
                cmd = gate.display(pr, tests)
                await self.set_state(detail=f"controllo test: {cmd}")
                ok, _ = await self.request_approval("Controllo test", cmd, str(gate.ws))
                if not ok:
                    refused = True
                    break
                runs.append(await asyncio.to_thread(gate.run, pr, tests))
        v = gate.verdict(plan, runs, refused)
        if not v["ok"] and why != GATE_DONE:      # nessuno ha scritto [FATTO]: non c'e' niente da respingere
            v["message"] = v["message"].replace("[FATTO] respinto dal controllo automatico dei test:",
                                                "Controllo automatico dei test non superato:", 1)
        self.events.emit("gate", trace_id, agent=agent, motivo=why, ok=v["ok"], refused=refused,
                         projects=v["projects"], runs=v["runs"], missing=v["missing"], shrunk=v["shrunk"],
                         bad=v.get("bad") or [])
        if why == GATE_DONE:                      # la misura del Cervelletto conta i [FATTO] giusti e sbagliati
            self.events.add_metric("Cervelletto", gate_ok=int(v["ok"]), gate_ko=int(not v["ok"]))
        self.task_res["test_gate"] = [r for r in v["runs"]] if v["ok"] else "respinto"
        self.gate_refused = self.gate_refused or refused
        judged = bool(v["projects"]) or refused
        if judged:
            self.task_gate, self.task_gate_why = v["ok"], why
            self.task_bad = [] if v["ok"] else list(v.get("bad") or [])   # I-50: serve al tentativo successivo
        lines = v["message"].split("\n")
        short = (lines[0] + (" " + lines[1].lstrip("- ").strip() if len(lines) > 1 else ""))[:400]
        if why == GATE_DONE:
            if v["ok"]:
                await self.notice(v["message"], "ok")
            else:     # I-49: chi riceve il [FATTO] respinto deve leggerne il motivo, altrimenti ripete se stesso
                await self.tell(trace_id, v["message"], "warn", shown=short)
        elif why == GATE_END:
            if judged:
                await self.notice("Controllo finale (compito fermato senza [FATTO]). " + (v["message"] if v["ok"] else short),
                                  "ok" if v["ok"] else "warn")
        elif judged and not v["ok"]:              # revisione senza [FATTO] e test non superati: tutto prosegue
            # I-50: l'esito lo leggono anche gli agenti. Dal vivo (20/12, DA-12) il Revisore ripeteva "2 errori"
            # senza eseguire i test mentre i falliti erano 10, e il Coder correggeva sulla sua parola.
            head = "Dopo la revisione, senza [FATTO]. "
            await self.tell(trace_id, head + v["message"] + REVIEW_FACTS, "info", shown=head + short)
        return v

    async def make_advisor(self):
        """F2-07: CPM01 in osservazione. Candidati = modelli delle aree LLM (o config cpm01.candidates)."""
        if self.advisor is not None or not (self.cfg.get("cpm01") or {}).get("enabled", True):
            return
        c = self.cfg.get("cpm01") or {}
        cands = c.get("candidates") or sorted({a["model"] for a in self.brain.agents()})
        try:
            tags = (await self.http.get(self.cfg["ollama_host"] + "/api/tags")).json().get("models", [])
            sizes = {m["name"]: m["size"] / 2**20 for m in tags}
            sizes.update({m: 0 for m in cands if providers.is_cloud(m)})    # in cloud: non occupa memoria qui
            self.advisor = Advisor(CPM_PATH, cands, sizes, swap_s=c.get("swap_s", 20), prior=c.get("prior"),
                                   scale=c.get("scale", "area"))
        except (AdvisorError, OSError, httpx.HTTPError, ValueError) as e:
            self.cfg.setdefault("cpm01", {})["enabled"] = False
            await self.notice(f"CPM01 non attivo: {e}", "warn")

    async def advise(self, trace_id: str, area: str, agent: dict):
        if not self.advisor:
            return
        p = self.advisor.consult(area, agent["model"], self.loaded_model, await self.stats_now(), time.time())
        self.events.emit("cpm", trace_id, **p)
        self.events.add_metric("Omeostasi", cpm_pareri=1, cpm_accordo=int(bool(p.get("agree"))))

    # ------------------------------------------------------- model handling
    async def ollama_ps(self) -> list[dict]:
        r = await self.http.get(self.cfg["ollama_host"] + "/api/ps")
        return r.json().get("models", [])

    async def unload(self, keep: str | None = None):
        for m in await self.ollama_ps():
            if m["name"] != keep:
                await self.http.post(self.cfg["ollama_host"] + "/api/generate",
                                     json={"model": m["name"], "keep_alive": 0})
        if keep is None:
            self.loaded_model = None

    async def ensure_model(self, model: str):
        """Un solo modello alla volta: ~20 GB + ~26 GB non stanno in 32 GB RAM + 12 GB VRAM."""
        if providers.is_cloud(model):       # I-66: niente da caricare; il modello locale in memoria resta dov'e'
            return
        loaded = [m["name"] for m in await self.ollama_ps()]
        if loaded == [model]:
            self.loaded_model = model
            return
        await self.set_state(detail=f"Scarico altri modelli e carico {model} (~20 s)...")
        prev = next((m for m in loaded if m != model), None) if model not in loaded else model
        mark = self.energy.swap_start(prev, model)
        await self.unload(keep=model)
        g = self.cfg["guard"]
        for _ in range(20):  # attende che la RAM venga liberata
            if monitor.snapshot()["ram_free_gb"] >= g["min_free_ram_gb"] + 6:
                break
            await asyncio.sleep(0.5)
        ok, why = homeostasis.admit(monitor.snapshot(), g)   # Omeostasi: ammissione del caricamento
        if not ok:
            raise RuntimeError(why + ": chiudi altre app")
        if prev != model:   # il modello va davvero caricato: l'energia dello scambio si chiude alla prima chiamata
            self.energy.swap_ready(mark)
        self.swaps.model_change(prev, model)
        self.events.emit("model", self.current_trace, before=prev, after=model)
        self.loaded_model = model

    async def llm_call(self, prof: dict, messages: list[dict], opts: dict | None = None) -> str:
        """Chiamata breve senza streaming (Talamo, Amigdala) con lo stesso modello e contesto di un profilo."""
        opts = opts or {}
        if providers.is_cloud(prof["model"]):
            return (await self.cloud_call(prof["model"], messages, None, opts.get("num_predict", 256),
                                          opts.get("temperature", 0)))["content"]
        await self.ensure_model(prof["model"])
        body = {"model": prof["model"], "messages": messages, "stream": False, "keep_alive": "15m",
                "options": {"num_ctx": prof["num_ctx"], "num_predict": opts.get("num_predict", 256),
                            "temperature": opts.get("temperature", 0)}}
        if prof.get("think") is not None:
            body["think"] = bool(prof["think"])
        e0, t0 = monitor.energy_j(), time.monotonic()
        r = await self.http.post(self.cfg["ollama_host"] + "/api/chat", json=body)
        if r.status_code != 200:
            raise RuntimeError(f"Ollama {r.status_code}: {r.text[:200]}")
        data = r.json()
        self.swap_energy(prof["model"], e0, t0, data.get("load_duration", 0) / 1e9)
        return data.get("message", {}).get("content", "")

    def swap_energy(self, model: str, e0: float | None, t0: float, load_s: float):
        """F2-05: chiude la stima di energia di uno scambio in sospeso verso questo modello."""
        if self.energy.pending is None:
            return
        e1 = monitor.energy_j()
        call_j = e1 - e0 if e0 is not None and e1 is not None and e1 >= e0 else None
        rec = self.energy.call_done(model, call_j, time.monotonic() - t0, load_s)
        if rec is not None:
            self.events.emit("swap_energy", self.current_trace, **rec)

    # ------------------------------------------------------ prompt building
    def system_prompt(self, a: dict) -> str:
        c = self.cfg
        if a.get("area"):  # motore per aree: il messaggio finale segue le routes dell'area
            names = ", ".join(f"{x['name']} ({x['area']})" for x in self.brain.agents())
            dest = self.brain.destination(a["area"])
            nxt = next((x["name"] for x in self.brain.agents() if x["area"] == dest), dest)
        else:
            names = ", ".join(x["name"] for x in c["agents"])
            nxt = self.other(a["name"])
        tools = a.get("tools") or [t["function"]["name"] for t in TOOL_SPECS]
        done_rule = ("- Scrivi [FATTO] solo quando l'intero compito e' completato e verificato."
                     if not a.get("area") or any(r["when"] == "done" for r in self.brain.areas[a["area"]]["routes"])
                     else "- Non scrivere [FATTO]: il compito lo chiude solo il Revisore, dopo i test.")
        return f"""{a['role']}

Fai parte di un team di agenti AI ({names}) che lavora su questo PC. Il Moderatore umano supervisiona la chat e da' le istruzioni.
Workspace (cartella di default, i percorsi relativi partono da qui): {c['workspace']}
Puoi LEGGERE in: {'; '.join(c['read_roots'])}
Puoi SCRIVERE solo in: {'; '.join(c['write_roots'])}
Sistema: {SYSTEM_NAME}, comandi con {shell.NAME}, Python disponibile come `python`. Data: {datetime.now():%Y-%m-%d}.

Regole:
- I tuoi strumenti sono: {', '.join(tools)}. Usali davvero; non limitarti a mostrare codice in chat.
- write_file crea da solo le cartelle mancanti: non usare mkdir. Usa run_command solo per eseguire/testare codice.
- run_command usa {shell.NAME}{'' if shell.POSIX else ': NON esiste `&&` (usa `;`)'}. Ogni comando parte da zero: `cd` non resta attivo tra due chiamate, quindi usa il parametro cwd (es. cwd="todo_cli").
- Rispondi in chat in testo semplice/markdown, mai in JSON.
- In chat scrivi messaggi brevi, in italiano. Non incollare in chat file interi gia' salvati su disco.
- Per terminare il tuo turno rispondi SENZA chiamare strumenti: il messaggio passa a {nxt}.
- NON chiedere al Moderatore il permesso di procedere: il compito e' gia' autorizzato, passa direttamente il lavoro al collega. Scrivi @Moderatore SOLO se manca un'informazione indispensabile o c'e' una scelta ambigua che non puoi decidere tu (il turno si fermera' in attesa).
{done_rule}
- Non scrivere a nome di altri agenti e non iniziare i messaggi con "[Nome]:".
- Mai comandi distruttivi (cancellazioni di massa, formattazioni, registro, impostazioni di sistema). Non avviare server o programmi che non terminano da soli: i comandi hanno un timeout.""" + self.memory_context(a)

    def memory_context(self, a: dict) -> str:
        """Memoria (F1-06): indice del workspace e riassunto dei compiti precedenti, al posto della loro storia."""
        if not a.get("area") or not self.current_trace:
            return ""
        mem = self.memory
        _, summary = mem.build_history([], self.current_trace)
        out = ""
        if a["area"] == "Esecutivo" and self.brain.last_label:
            out += f"\n\nClassificazione del Talamo per questa richiesta: {self.brain.last_label}."
            if self.brain.last_hint:
                out += f" Nota: {self.brain.last_hint}."
        out += "\n\nFile nel workspace (indice della Memoria):\n" + mem.workspace_index()
        if summary:
            out += "\n\n" + summary
        return out

    @staticmethod
    def _tool_summary(entry: dict) -> str:
        if not entry.get("tools"):
            return ""
        rows = [f"- {t['name']}({t.get('brief', '')}) -> {t['result'][:120].splitlines()[0] if t['result'] else ''}"
                for t in entry["tools"][-12:]]
        return "\n(Azioni eseguite:\n" + "\n".join(rows) + ")"

    def history_for(self, name: str, upto: int, trace_id: str | None = None) -> list[dict]:
        msgs: list[dict] = []
        src = [e for e in self.transcript[:upto] if not e.get("channel")]   # le chat dirette restano fuori
        if trace_id:  # motore per aree: solo il compito in corso; il resto lo riassume la Memoria
            src = [e for e in src if e.get("trace_id") == trace_id]
        for e in src:
            if e["kind"] == "user":
                role, text = "user", f"[Moderatore]: {e['text']}"
            elif e["kind"] == "agent":
                body = (e.get("text") or "(nessun messaggio)") + self._tool_summary(e)
                if e["agent"] == name:
                    role, text = "assistant", body
                else:
                    role, text = "user", f"[{e['agent']}]: {body}"
            elif e["kind"] == "system" and e.get("per_agenti"):
                role, text = "user", f"[Sistema]: {e['per_agenti']}"    # I-49: es. perche' un [FATTO] e' respinto
            else:
                continue
            if msgs and msgs[-1]["role"] == role:
                msgs[-1]["content"] += "\n\n" + text
            else:
                msgs.append({"role": role, "content": text})
        if msgs and msgs[0]["role"] == "assistant":
            msgs.insert(0, {"role": "user", "content": "(inizio conversazione)"})
        return msgs

    # ------------------------------------------------- F2-04: chat diretta con un agente
    def direct_agent(self, name: str) -> dict | None:
        """Profilo dell'agente per la chat diretta: quello della sua area, con i soli strumenti di lettura."""
        a = next((x for x in self.brain.agents() if x["name"] == name), None)
        if a is None:
            return None
        a = dict(a)
        allowed = a.get("tools") or [t["function"]["name"] for t in TOOL_SPECS]
        a["tools"] = [t for t in allowed if t in READ_TOOLS]
        return a

    def direct_prompt(self, a: dict) -> str:
        c = self.cfg
        mem = self.memory
        _, summary = mem.build_history([], "")
        return f"""{a['role']}

In questo momento NON sei nel flusso di lavoro del team: il Moderatore umano ti scrive in una chat diretta, a tu per tu.
Workspace (cartella condivisa dei progetti; i percorsi relativi partono da qui): {c['workspace']}
Sistema: {SYSTEM_NAME}. Data: {datetime.now():%Y-%m-%d}.

Regole della chat diretta:
- Rispondi tu al Moderatore, in italiano, in modo breve e concreto. Il tuo messaggio non passa a nessun collega.
- Strumenti disponibili qui: {', '.join(a['tools']) or 'nessuno'} (sola lettura). In questa chat non puoi scrivere file ne' eseguire comandi: il lavoro sui file parte dalla chat di gruppo. Se il Moderatore chiede una modifica, spiega cosa faresti e digli di chiederla nella chat di gruppo.
- Non scrivere [FATTO] e non scrivere @Moderatore.
- Testo semplice o markdown, mai JSON.

File nel workspace (indice della Memoria):
{mem.workspace_index()}""" + (f"\n\n{summary}" if summary else "")

    def direct_history(self, name: str, upto: int) -> list[dict]:
        """Solo i messaggi di questa chat diretta: il Moderatore come user, l'agente come assistant."""
        msgs: list[dict] = []
        for e in self.transcript[:upto]:
            if e.get("channel") != name:
                continue
            if e["kind"] == "user":
                role, text = "user", e["text"]
            elif e["kind"] == "agent":
                role, text = "assistant", (e.get("text") or "(nessun messaggio)") + self._tool_summary(e)
            else:
                continue
            if msgs and msgs[-1]["role"] == role:
                msgs[-1]["content"] += "\n\n" + text
            else:
                msgs.append({"role": role, "content": text})
        return msgs

    async def run_direct(self, agent: dict):
        """Un turno di chat diretta: risponde solo l'agente scelto, niente bus, niente passaggio ad altre aree."""
        name = agent["name"]
        t0 = time.time()
        self.turn_tokens = 0
        try:
            await self.set_state("running", "")
            text = await self.run_turn(name, a=agent, channel=name)
            self.events.emit("direct", None, agent=name, area=agent.get("area"), model=agent["model"],
                             seconds=round(time.time() - t0, 1), tokens=self.turn_tokens, chars=len(text))
        except asyncio.CancelledError:
            await self.add_entry({"kind": "system", "text": "Risposta interrotta dal Moderatore.", "level": "warn",
                                  "channel": name})
        except Exception as e:  # noqa: BLE001
            await self.add_entry({"kind": "system", "text": f"Errore: {type(e).__name__}: {e}", "level": "error",
                                  "channel": name})
        finally:
            self.current_agent = None
            self.run_task = None
            self.run_channel = None
            self.resume_event.set()
            await self.set_state("idle", "")

    # ------------------------------------------------- FA-10: Intermediario
    def inter_area(self) -> dict | None:
        return next((a for a in self.brain.areas.values() if a["kind"] == "interface"), None)

    def inter_settings(self) -> dict:
        return intermediary.settings((self.inter_area() or {}).get("params"))

    def inter_agent(self) -> dict | None:
        """Profilo dell'Intermediario: modello e contesto di un profilo di config.json (lo stesso del Coder, cosi'
        Ollama non ricarica), strumenti di sola lettura piu' `istruzione`."""
        area = self.inter_area()
        if area is None:
            return None
        ps = self.inter_settings()
        a = self.brain.area_profile(area["name"], ps["profile"])
        ops = self.brain.contracts.operations(area["name"])      # FH-01: solo le operazioni del suo contratto
        tools = [t for t in list(READ_TOOLS) + [intermediary.TOOL] if t in ops]
        a.update(name=area["name"], area=area["name"], color=ps["color"], num_predict=ps["num_predict"],
                 temperature=ps["temperature"], tools=tools,
                 specs=[t for t in TOOL_SPECS if t["function"]["name"] in tools and t["function"]["name"] in READ_TOOLS]
                 + ([intermediary.SPEC] if intermediary.TOOL in tools else []))
        return a

    def inter_readable(self) -> list[str]:
        """Dove puo' leggere: cartella condivisa, piani delle tappe, report di monitoraggio. Non tutto read_roots."""
        return [str(Path(self.cfg["workspace"])), str(PLANS_DIR), str(REPORT_DIR)]

    def inter_why(self) -> str:
        """Perche' la risposta non e' ancora partita (per l'interfaccia)."""
        if not self.inter_todo or self.inter_busy:
            return ""
        a = self.inter_agent()
        if self.run_task and a and self.loaded_model not in (None, a["model"]) and not providers.is_cloud(a["model"]):
            return (f"risponde appena torna in memoria {a['model']}: ora lavora {self.current_agent or 'un altro agente'} "
                    f"con {self.loaded_model}, e cambiare modello adesso costerebbe due caricamenti")
        if self.run_task:
            return "risponde al prossimo passo libero dello swarm"
        return ""

    def inter_payload(self) -> dict:
        a = self.inter_agent()
        return {"type": "inter", "available": a is not None, "name": a["name"] if a else intermediary.NAME,
                "model": a["model"] if a else None, "color": a["color"] if a else None,
                "busy": self.inter_busy, "todo": self.inter_todo, "why": self.inter_why(),
                "diretto": self.inter.direct, "stats": self.inter.stats(), "items": self.inter.items()[-80:]}

    async def broadcast_inter(self):
        await self.broadcast(self.inter_payload())

    def _session_events(self, n: int) -> list[dict]:
        """Le ultime righe del registro eventi della sessione (anche quelle di prima di un riavvio)."""
        try:
            lines = Path(self.events.path).read_text(encoding="utf-8", errors="replace").splitlines()[-n:]
        except (OSError, TypeError):
            return list(self.events.events)[-n:]
        out = []
        for line in lines:
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                out.append(rec)
        return out

    async def inter_digest(self, ps: dict) -> tuple[str, list[str]]:
        """(quadro dei fatti, nomi dei progetti). Tutto letto dallo stato del server e dai suoi registri."""
        items = (await self.projects_payload())["items"]
        stage_info = {}
        for p in items:
            pl = p.get("plan")
            if pl and not pl.get("error") and pl.get("id"):
                stage_info[p["name"]] = {"ultimo": self.stages.last(p["name"], pl["id"]),
                                         "nota": self.stages.note(p["name"], pl["id"])}
        events = await asyncio.to_thread(self._session_events, ps["eventi"])
        working = bool(self.run_task) and not self.run_channel and self.run_kind not in ("ciclo", "collaudo")
        trace = self.current_trace if working else None
        res = await asyncio.to_thread(monitor.snapshot)
        state = {"state": self.state, "working": working, "kind": self.run_kind, "channel": self.run_channel,
                 "project": self.run_project, "agent": self.current_agent, "trace": trace,
                 "turns": self.brain.turns if working else None,
                 "max_turns": self.brain.max_turns if working else None,
                 "since": next((e.get("ts") for e in reversed(events) if e.get("ev") == "note"
                                and e.get("text") == "compito ricevuto" and e.get("trace_id") == trace), None),
                 "queue": list(self.queue), "queue_hold": self.queue_hold, "loaded_model": self.loaded_model,
                 "autonomy": self.autonomy, "auto_approve": bool(self.cfg.get("auto_approve_commands")),
                 "approvals": [{"agent": v["agent"], "command": v["command"]} for v in self.approvals.values()],
                 "res": {k: res.get(k) for k in ("ram_free_gb", "vram_used_gb", "vram_total_gb", "disk_free_gb")}}
        if working and self.run_project:
            start = next((e for e in reversed(events) if e.get("ev") == "stage" and e.get("phase") == "inizio"
                          and e.get("project") == self.run_project), None)
            pl = next((p.get("plan") for p in items if p["name"] == self.run_project), None)
            if start and pl and not pl.get("error"):
                titolo = next((t["titolo"] for t in pl.get("tappe", []) if t["id"] == start.get("id")), "")
                state["stage"] = {"id": start.get("id"), "titolo": titolo, "tentativo": start.get("tentativo"),
                                  "max": pl.get("max_tentativi")}
        text = intermediary.digest(time.time(), state, items, stage_info, events, self.transcript, self.inter.items(),
                                   self.proposals.pending(), ps["digest_chars"])
        return text, [p["name"] for p in items]

    def inter_history(self, upto: int, n: int) -> list[dict]:
        """La conversazione con il Moderatore: i suoi messaggi, le risposte, e che fine hanno fatto le istruzioni."""
        name = self.inter_area()["name"]
        msgs: list[dict] = []
        for e in self.transcript[:upto]:
            if e.get("channel") != name:
                continue
            if e["kind"] == "user":
                role, text = "user", e["text"]
            elif e["kind"] == "agent":
                # solo le parole: l'elenco delle letture fatte verrebbe imitato come testo (visto dal vivo), e
                # l'esito delle istruzioni arriva gia' dalle righe [Sistema] qui sotto
                role, text = "assistant", intermediary.spoken(e.get("text")) or "(nessun messaggio)"
            elif e["kind"] == "instruction":
                it = self.inter.get(e.get("iid")) or {}
                role = "user"
                text = (f"[Sistema]: istruzione {e.get('iid')} ({it.get('tipo')}"
                        + (f", {it['progetto']}" if it.get("progetto") else "") + f"): {it.get('stato', 'non trovata')}"
                        + (f" - {it['esito']}" if it.get("esito") else "")
                        + (f" - invio non riuscito: {it['errore']}" if it.get("errore") else ""))
            else:
                continue
            if msgs and msgs[-1]["role"] == role:
                msgs[-1]["content"] += "\n\n" + text
            else:
                msgs.append({"role": role, "content": text})
        msgs = msgs[-n:]
        while msgs and msgs[0]["role"] != "user":
            msgs.pop(0)
        return msgs

    async def inter_message(self, text: str, ws: WebSocket | None = None, analysis: bool = False):
        """Il Moderatore scrive all'Intermediario. Il messaggio entra sempre: la risposta arriva subito a swarm
        fermo, altrimenti al primo passo libero del compito in corso. `analysis` = richiesta di sola analisi (il
        tasto dell'interfaccia): in quel turno lo strumento `istruzione` non viene offerto al modello."""
        area = self.inter_area()
        if area is None:
            await self.busy(ws, text, intermediary.NAME, "L'area Intermediario non e' configurata in brain.json.")
            return
        self.inter_analysis = analysis is True       # decide l'ultima domanda
        await self.add_entry({"kind": "user", "text": text, "channel": area["name"]})
        self.events.emit("inter", None, phase="domanda", area=area["name"], chars=len(text))
        self.inter_todo = True
        self.inter_kick()
        await self.broadcast_inter()

    def inter_kick(self) -> bool:
        """Avvia il turno dell'Intermediario se lo swarm non sta usando il modello: fermo, in pausa o in attesa di
        un'approvazione. Dentro un compito che sta lavorando lo serve checkpoint(), tra un passo e l'altro."""
        if not self.inter_todo or self.inter_busy or self.inter_area() is None:
            return False
        if self.inter_task is not None and not self.inter_task.done():
            return False
        if self.run_task and self.state != "paused" and not self.approvals:
            return False
        self.inter_task = asyncio.create_task(self.inter_turn())
        return True

    async def inter_loop(self):
        """Fa partire le risposte rimaste in attesa quando il compito in corso finisce o si ferma."""
        while True:
            await asyncio.sleep(1.0)
            try:
                if self.inter_kick():
                    await self.broadcast_inter()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001
                pass

    async def inter_quiet(self):
        """Aspetta la fine di un turno dell'Intermediario: due chiamate al modello non si sovrappongono."""
        while self.inter_busy:
            await asyncio.sleep(0.2)

    async def inter_serve(self):
        """Dentro un compito, tra un passo e l'altro: se il Moderatore ha scritto all'Intermediario e in memoria
        c'e' gia' il suo modello, risponde qui (nessuno scambio di modello in piu'), poi il compito riprende."""
        await self.inter_quiet()
        if not self.inter_todo:
            return
        a = self.inter_agent()
        if a is None or (self.loaded_model not in (None, a["model"]) and not providers.is_cloud(a["model"])):
            return
        if self.inter_task is not None and not self.inter_task.done():
            return
        await self.inter_turn(inline=True)

    async def inter_turn(self, inline: bool = False):
        """Un turno dell'Intermediario: quadro dei fatti, risposta al Moderatore e, se serve, istruzioni tecniche.
        Non passa dal bus e non tocca il compito in corso: `inline` = chiamato da checkpoint() dentro un compito."""
        a = self.inter_agent()
        if a is None or self.inter_busy:
            return
        self.inter_busy, self.inter_todo = True, False
        only, self.inter_analysis = self.inter_analysis, False
        if only:                                     # sola analisi: restano gli strumenti di lettura
            a = dict(a, tools=[t for t in a["tools"] if t != intermediary.TOOL],
                     specs=[s for s in a["specs"] if s["function"]["name"] != intermediary.TOOL])
        ps = self.inter_settings()
        name = a["name"]
        keep = (self.last_stats, self.turn_tokens, self.detail)   # il compito in corso riprende con i suoi numeri
        self.turn_tokens = 0
        eid = uuid.uuid4().hex[:10]
        entry = {"id": eid, "kind": "agent", "agent": name, "model": a["model"], "text": "", "thinking": "",
                 "tools": [], "ts": time.time(), "area": a["area"], "channel": name}
        made: list[dict] = []
        t0, e0 = time.time(), monitor.energy_j()
        completed = False
        await self.broadcast_inter()
        await self.broadcast({"type": "stream_start", "entry": entry})
        try:
            upto = len(self.transcript)
            facts, names = await self.inter_digest(ps)
            entry["facts"] = facts                   # il Moderatore puo' vedere che cosa ha ricevuto il modello
            system = intermediary.system_prompt(facts, self.cfg["workspace"], self.inter_readable(), names,
                                                self.inter.direct, a["tools"])
            reader = Tools(dict(self.cfg, read_roots=self.inter_readable(), write_roots=[]), self.request_approval)
            turn: list[dict] = []
            final_text, said = "", ""
            steps = ps["max_passi_lavoro"] if inline else ps["max_passi"]   # dentro un compito: il compito aspetta meno
            for step in range(steps + 1):
                await self.ensure_model(a["model"])
                hist = self.inter_history(upto, ps["storia"])
                if hist and hist[-1]["role"] == "user":      # lo stato di adesso vicino alla domanda: le risposte
                    hist[-1] = dict(hist[-1], content=hist[-1]["content"] + intermediary.now_note(facts))   # di prima invecchiano
                msgs = self.fit_context(a, system, hist, turn)
                use_tools = step < steps
                if not use_tools:
                    msgs.append({"role": "user", "content": "[Sistema]: limite di passi raggiunto. Rispondi ora al "
                                 "Moderatore con quello che sai, senza strumenti."})
                think = a.get("think")
                if think == "first":
                    think = step == 0
                content, thinking, calls = await self.chat(a, msgs, eid, use_tools, think)
                entry["thinking"] += thinking
                leak = cut_call(content) if self.last_stats.get("done_reason") == "length" else None
                if leak:        # I-51: una chiamata rimasta a meta' non e' partita
                    content = (leak[0] + f"\n(chiamata a {leak[1]} troncata dal limite di uscita: non eseguita)").strip()
                if not calls:
                    final_text = content.strip()
                    break
                turn.append({"role": "assistant", "content": content, "tool_calls": calls})
                if content.strip():
                    said = content.strip()           # testo scritto insieme a una chiamata: vale solo se manca la risposta finale
                for c in calls:
                    fn = c["function"]
                    tname, args = fn.get("name", "?"), fn.get("arguments") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except json.JSONDecodeError:
                            args = {}
                    if not isinstance(args, dict):
                        args = {}
                    brief = ", ".join(f"{k}={str(v)[:60]!r}" for k, v in args.items() if k not in ("testo", "motivo"))
                    await self.broadcast({"type": "tool_call", "id": eid, "name": tname, "args": args})
                    if tname == intermediary.TOOL and only:
                        result = ("ERRORE: istruzione non preparata: in questo turno il Moderatore ha chiesto solo "
                                  "un'analisi. Descrivi a parole l'istruzione che proponi e chiedigli se la vuole.")
                    elif tname == intermediary.TOOL and tname in a["tools"]:
                        result = await self.inter_propose(args, names, made)
                    elif tname in READ_TOOLS and tname in a["tools"]:
                        result = await reader.call(name, tname, args)
                    else:
                        self.brain.refuse_operation(None, a["area"], tname)      # FH-01: fuori contratto, non eseguita
                        result = (f"ERRORE: {tname} non e' disponibile per l'Intermediario. Strumenti: "
                                  f"{', '.join(a['tools'])}. Scrivere file ed eseguire comandi spetta allo swarm: "
                                  "prepara un'istruzione.")
                    entry["tools"].append({"name": tname, "args": args, "brief": brief, "result": result})
                    await self.broadcast({"type": "tool_result", "id": eid, "name": tname, "result": result})
                    turn.append({"role": "tool", "content": result, "tool_name": tname})
            # una risposta sola: i passi intermedi non si ripetono, e un elenco di azioni scritto come testo si toglie
            entry["text"] = squeeze(intermediary.spoken(final_text) or intermediary.spoken(said))
            completed = True
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001  un errore qui non deve fermare il compito in corso
            entry["text"] = (entry["text"] + f"\n(errore: {type(e).__name__}: {str(e)[:200]})").strip()
            completed = True
        finally:
            entry["stats"] = self.last_stats
            if not completed:
                entry["text"] = (entry["text"] + "\n(risposta interrotta)").strip()
            elif not entry["text"]:
                entry["text"] = "(nessun messaggio)"
            self.transcript.append(entry)
            cards = [{"id": uuid.uuid4().hex[:10], "kind": "instruction", "channel": name, "iid": it["id"],
                      "ts": time.time()} for it in made]     # la scheda sta nella chat, subito dopo la risposta
            self.transcript.extend(cards)
            self.save()
            e1 = monitor.energy_j()
            secs, tokens = time.time() - t0, self.turn_tokens
            gross = round(e1 - e0) if e0 is not None and e1 is not None and e1 >= e0 else None
            net_j = energy.net(gross, self.energy.base_w, secs)      # fondo GPU dell'ultimo compito misurato, se c'e'
            self.events.emit("inter", None, phase="risposta", area=a["area"], model=a["model"], inline=inline,
                             seconds=round(secs, 1), tokens=tokens, tools=len(entry["tools"]),
                             istruzioni=len(made), chars=len(entry["text"]), completed=completed,
                             gross_j=gross, net_j=net_j)
            self.last_stats, self.turn_tokens = keep[0], keep[1]
            self.inter_busy = False
            if not inline:
                self.inter_task = None
            try:
                for e in [entry] + cards:
                    await self.broadcast({"type": "entry", "entry": e})
                if self.detail != keep[2]:      # es. "Scarico altri modelli e carico ..." lasciato da ensure_model
                    await self.set_state(detail=keep[2] if self.run_task else "")
                await self.broadcast_inter()
                await self.brain.account(None, a["area"], secs, tokens, net_j)   # FH-01: bilancio del suo contratto
            except Exception:  # noqa: BLE001
                pass

    async def inter_propose(self, args: dict, names: list[str], made: list[dict]) -> str:
        """Lo strumento `istruzione`: controlla, registra e (solo con l'invio diretto) invia. Il testo che torna al
        modello dice che cosa e' successo davvero."""
        ps = self.inter_settings()
        plans = {}
        for n in names:
            try:
                plan = stages.load_plan(PLANS_DIR, n)
                if plan:
                    plans[n] = stages.summary(plan, self.stages)
            except stages.PlanError as e:
                plans[n] = {"error": str(e)}
        try:
            rec = intermediary.validate(args, names, plans)
            if rec["tipo"] == "coda" and rec["progetto"] in self.queue:
                raise intermediary.InstructionError(
                    f"{rec['progetto']} e' gia' in coda"
                    + (": la coda e' ferma dopo un riavvio e riparte quando il Moderatore preme «Riprendi coda» nella "
                       "scheda Progetti" if self.queue_hold else ": parte quando tocca a lui") + ". Non serve un'istruzione")
            if rec["tipo"] == "coda" and self.run_task and rec["progetto"] == self.run_project:
                raise intermediary.InstructionError(f"lo swarm sta gia' lavorando a {rec['progetto']}. Per correggere il "
                                                    "lavoro in corso usa 'messaggio' o 'nota_tappa'")
            if len(self.inter.pending()) >= ps["max_in_attesa"]:
                raise intermediary.InstructionError(
                    f"ci sono gia' {len(self.inter.pending())} istruzioni in attesa della decisione del Moderatore: "
                    "digli di inviarle o scartarle prima di prepararne altre")
            same = next((i for i in self.inter.pending() if (i["tipo"], i["progetto"], i["testo"]) ==
                         (rec["tipo"], rec["progetto"], rec["testo"])), None)
            if same:
                raise intermediary.InstructionError(f"istruzione identica gia' preparata ({same['id']}, in attesa)")
        except intermediary.InstructionError as e:
            return f"ERRORE: istruzione non preparata: {e}"
        it = self.inter.add(rec)
        made.append(it)
        head = f"Istruzione {it['id']} preparata ({it['tipo']}" + (f", progetto {it['progetto']}" if it["progetto"] else "") + "). "
        if not self.inter.direct:
            return head + ("NON e' ancora partita: il Moderatore la vede qui sotto e decide se inviarla allo swarm o "
                           "scartarla. Diglielo in una riga, senza ripeterne il testo.")
        try:
            done = await self.inter_send(it["id"], by=intermediary.NAME)
            return head + f"Invio diretto acceso: inviata. Esito: {done['esito']}"
        except intermediary.InstructionError as e:
            return head + f"Invio diretto acceso, ma l'invio non e' riuscito: {e}. Resta in attesa del Moderatore."

    async def inter_send(self, iid: str, text: str | None = None, by: str = "Moderatore") -> dict:
        """Manda allo swarm un'istruzione in attesa. La decisione e' del Moderatore (o dell'invio diretto che ha
        acceso lui); qui si fanno solo le quattro cose previste, con le stesse regole dei tasti dell'interfaccia."""
        it = self.inter.waiting(iid)
        if text is not None:
            it = self.inter.edit(iid, text)
        tipo, prog = it["tipo"], it.get("progetto") or ""
        ws = Path(self.cfg["workspace"])
        try:
            if tipo == "messaggio":
                if self.run_task and (self.run_channel or self.run_kind == "ciclo"):
                    raise intermediary.InstructionError(
                        "in questo momento e' in corso " + (f"una chat diretta con {self.run_channel}"
                                                             if self.run_channel else "un ciclo di proposte")
                        + ": riprova appena finisce")
                running = bool(self.run_task)
                await self.user_message(intermediary.message_text(it), via=self.inter_area()["name"])
                esito = ("entrata nel compito in corso: la legge l'agente di turno al suo prossimo passo" if running
                         else "inviata alla chat di gruppo: lo swarm ha aperto un compito nuovo")
            elif tipo == "nota_tappa":
                plan = stages.load_plan(PLANS_DIR, prog)
                pos = stages.position(plan, self.stages) if plan else None
                if not pos or pos["stage"] is None:
                    raise intermediary.InstructionError(f"il progetto {prog} non ha una tappa aperta")
                sid = pos["stage"]["id"]
                if not self.stages.set_note(prog, sid, intermediary.note_text(it, f"{datetime.now():%Y-%m-%d}")):
                    raise intermediary.InstructionError(f"la tappa {sid} e' gia' chiusa")
                esito = f"nota scritta sulla tappa {sid} di {prog}: gli agenti la ricevono con la consegna"
                if self.run_project == prog:
                    esito += ", dal prossimo tentativo (quello in corso e' partito senza)"
                elif pos["stato"] == "bloccata":
                    esito += ". La tappa pero' e' bloccata: riparte solo se il Moderatore la riapre"
                elif pos["stato"] == "non pronta":
                    esito += ". La tappa pero' non ha ancora il criterio di accettazione: non parte finche' manca"
                elif prog not in self.queue:
                    esito += ". Il progetto non e' in coda: per farlo partire serve un'istruzione di tipo coda"
            elif tipo == "coda":
                added, skipped = await self.queue_add([prog])
                if not added:
                    raise intermediary.InstructionError(skipped[0] if skipped else "non messo in coda")
                esito = f"progetto {prog} messo in coda"
            else:   # nuovo_progetto
                p = await asyncio.to_thread(projects.create, ws, prog, it["testo"])
                added, skipped = await self.queue_add([p.name])
                esito = f"progetto {p.name} creato nella cartella condivisa" + (
                    " e messo in coda" if added else f", ma non messo in coda ({'; '.join(skipped)})")
        except (intermediary.InstructionError, projects.ProjectError, stages.PlanError, OSError) as e:
            self.inter.failed(iid, str(e))
            await self.broadcast_inter()
            raise intermediary.InstructionError(str(e)) from e
        it = self.inter.close(iid, intermediary.SENT, esito, by)
        self.events.emit("inter", None, phase="invio", area=self.inter_area()["name"], id=iid, tipo=tipo,
                         project=prog or None, by=by, edited=bool(it.get("modificata")))
        await self.notice(f"Istruzione {iid} dell'Intermediario inviata allo swarm"
                          + ("" if by == "Moderatore" else " (invio diretto)") + f": {esito}.", "ok")
        await self.broadcast_inter()
        await self.broadcast_projects()
        return it

    async def inter_drop(self, iid: str) -> dict:
        it = self.inter.close(iid, intermediary.DROPPED, "scartata dal Moderatore")
        self.events.emit("inter", None, phase="scarto", area=(self.inter_area() or {}).get("name"), id=iid)
        await self.broadcast_inter()
        return it

    async def inter_set_direct(self, on: bool):
        """L'interruttore dell'invio diretto: lo tocca solo il Moderatore, dall'interfaccia."""
        self.inter.set_direct(on)
        self.events.emit("inter", None, phase="diretto", area=(self.inter_area() or {}).get("name"), on=self.inter.direct)
        await self.notice("Intermediario: invio diretto acceso. Le istruzioni tecniche che prepara partono subito, "
                          "senza la tua conferma. Non puo' comunque approvare comandi, cambiare interruttori, riaprire "
                          "tappe o toccare test e piani." if self.inter.direct else
                          "Intermediario: invio diretto spento. Ogni istruzione aspetta la tua conferma.",
                          "warn" if self.inter.direct else "info")
        await self.broadcast_inter()

    # ------------------------------------------------- FA-16: Collaudatore (criterio di accettazione delle tappe)
    def col_area(self) -> dict | None:
        return next((a for a in self.brain.areas.values() if a["kind"] == "acceptance"), None)

    def col_settings(self) -> dict:
        return collaudo.settings((self.col_area() or {}).get("params"))

    def col_agent(self) -> dict | None:
        """Profilo del Collaudatore: un profilo di config.json e i quattro strumenti del suo contratto (FH-01).
        Senza tutti e quattro non puo' lavorare: l'area resta spenta."""
        area = self.col_area()
        if area is None or not self.bus_engine:
            return None
        ops = self.brain.contracts.operations(area["name"])
        if any(t not in ops for t in collaudo.TOOLS):
            return None
        ps = self.col_settings()
        a = self.brain.area_profile(area["name"], ps["profile"])
        a.update(name=area["name"], area=area["name"], color=ps["color"], num_predict=ps["num_predict"],
                 temperature=ps["temperature"], tools=list(collaudo.TOOLS), specs=list(collaudo.SPECS))
        return a

    def col_ready(self, name: str, pos: dict) -> bool:
        """La tappa su cui il progetto e' fermo non ha un criterio e il Collaudatore puo' ancora provare a scriverlo."""
        if pos.get("stato") != "non pronta" or not collaudo.can_write(pos.get("stage")) or self.col_agent() is None:
            return False
        return self.collaudo.attempts(name, pos["stage"]["id"]) < self.col_settings()["max_tentativi"]

    def col_why(self, name: str, pos: dict) -> str:
        """Per l'avviso di progetto fermo: che cosa ha fatto il Collaudatore su questa tappa."""
        if pos.get("stato") != "non pronta" or not pos.get("stage"):
            return ""
        if self.col_area() is None:
            return ""
        sid = pos["stage"]["id"]
        n = self.collaudo.attempts(name, sid)
        if not collaudo.can_write(pos["stage"]):
            return " Il Collaudatore non puo' scriverlo: nel piano la tappa non dice quale file .py va consegnato."
        if self.col_agent() is None:
            return " Il Collaudatore non e' disponibile (contratto incompleto o motore classico)."
        if n:
            return (f" Il Collaudatore ha provato {n} volte senza riuscire a scriverne uno che superi le prove "
                    f"(ultimo esito: {self.collaudo.last(name, sid)[:300]}). Serve una decisione del Moderatore.")
        return ""

    async def col_wait(self, name: str, plan: dict, pos: dict):
        """Dalla coda dei progetti: fa lavorare il Collaudatore sulla tappa non pronta e aspetta che finisca."""
        self.run_project = name
        self.save_state()              # FA-01: un arresto a meta' riporta il progetto in testa alla coda
        self.run_kind = "collaudo"
        self.run_task = asyncio.create_task(self.run_collaudo(name, plan, pos))
        try:
            await self.broadcast_projects()
            while self.run_task:
                await asyncio.sleep(0.5)
        finally:
            self.run_project = None
            self.save_state()

    async def run_collaudo(self, name: str, plan: dict, pos: dict):
        """Un tentativo del Collaudatore su una tappa: scrive consegna, test e riferimento con il modello, il codice
        li prova (collaudo.trial) e solo se passano li mette nel piano. Non avvia la tappa: lo fa la coda."""
        a, ps, stage = self.col_agent(), self.col_settings(), pos["stage"]
        sid = stage["id"]
        ws = Path(self.cfg["workspace"])
        module, test_name = collaudo.names(stage)
        t0, e0 = time.time(), monitor.energy_j()
        self.turn_tokens = 0
        eid = uuid.uuid4().hex[:10]
        entry = {"id": eid, "kind": "agent", "agent": a["name"], "model": a["model"], "text": "", "thinking": "",
                 "tools": [], "ts": time.time(), "area": a["area"]}
        out = {"ok": False, "perche": "errore", "passi": 0, "prove": 0, "ultima": None, "draft": {}}
        counted, refused, broken = True, [], False
        try:
            if self.inter_busy:
                await self.inter_quiet()
            self.current_agent = a["name"]
            await self.set_state("running", f"Collaudatore: scrivo il criterio di accettazione della tappa {sid} di "
                                            f"{name} con {a['model']}")
            await self.notice(f"Progetto {name}: la tappa {sid} ({stage['titolo']}) non ha un criterio di accettazione. "
                              f"Lo prepara il Collaudatore (tentativo {self.collaudo.attempts(name, sid) + 1} di "
                              f"{ps['max_tentativi']}); entra nel piano solo se supera le prove del codice.", "info")
            self.events.emit("collaudo", None, phase="inizio", area=a["area"], project=name, id=sid, model=a["model"],
                             tentativo=self.collaudo.attempts(name, sid) + 1)
            await self.broadcast({"type": "stream_start", "entry": entry})
            raw = await asyncio.to_thread(lambda: json.loads((PLANS_DIR / name / stages.PLAN).read_text(encoding="utf-8")))
            facts = await asyncio.to_thread(collaudo.context, raw, sid, ws / name, PLANS_DIR / name / stages.ACC_DIR,
                                            projects.brief(ws, name) or "")
            system = collaudo.system_prompt(facts, module, test_name, ps)

            async def chat(msgs: list[dict]):
                await self.ensure_model(a["model"])
                think = a.get("think")
                content, thinking, calls = await self.chat(a, msgs, eid, True, False if think == "first" else think)
                entry["thinking"] += thinking
                return content, calls, self.last_stats.get("done_reason") == "length"

            async def prove(draft: dict) -> dict:
                ok, note = await self.request_approval("Prova del criterio", f"python -m unittest -v {test_name[:-3]}",
                                                       str(ws / name))
                await self.set_state(detail=f"Collaudatore: provo il criterio della tappa {sid} (riferimento, modulo "
                                            f"vuoto, varianti sbagliate)")
                if not ok:
                    refused.append(str(note)[:200])
                    raise collaudo.CollaudoError(f"prova del criterio non approvata ({str(note)[:200]})")
                return await asyncio.to_thread(collaudo.trial, draft, stage, ws / name, ps)

            async def on_tool(tname: str, args: dict, result: str):
                shown = dict(args)
                if shown.get("parte") == "riferimento":       # la soluzione non entra nella chat ne' nella sessione
                    for k in ("testo", "vecchio", "nuovo"):
                        if isinstance(shown.get(k), str):
                            shown[k] = f"(soluzione di riferimento: {len(shown[k])} caratteri, non mostrata)"
                    if tname == collaudo.T_READ:
                        result = "(soluzione di riferimento riletta: non mostrata)"
                brief = ", ".join(f"{k}={str(v)[:60]!r}" for k, v in shown.items() if k == "parte")
                await self.broadcast({"type": "tool_call", "id": eid, "name": tname, "args": shown})
                entry["tools"].append({"name": tname, "args": shown, "brief": brief, "result": result[:4000]})
                await self.broadcast({"type": "tool_result", "id": eid, "name": tname, "result": result[:4000]})

            def over_budget() -> str | None:
                if time.time() - t0 > ps["budget_s"]:
                    return f"budget di tempo superato ({ps['budget_s']} s)"
                e = monitor.energy_j()
                if e0 is not None and e is not None and e - e0 > ps["budget_j"]:
                    return f"budget di energia superato ({ps['budget_j']} J)"
                return None

            out = await collaudo.run(chat, prove, system, ps, on_tool=on_tool, over_budget=over_budget,
                                     shrink=not providers.is_cloud(a["model"]))
            if out["ok"]:
                last = out["ultima"]
                meta = {"modello": a["model"], "test": last["test"], "varianti": last["varianti"],
                        "scoperte": last["scoperte"], "passi": out["passi"], "prove": out["prove"]}
                await asyncio.to_thread(collaudo.promote, PLANS_DIR, name, sid, out["draft"], meta)
                entry["text"] = (f"Criterio di accettazione della tappa {sid} scritto e accettato dalle prove: "
                                 f"{last['test']} test in {test_name}; varianti sbagliate del riferimento scoperte: "
                                 f"{last['scoperte']} su {last['varianti']}. Consegna:\n\n{out['draft']['consegna']}")
        except asyncio.CancelledError:
            counted = False                               # uno Stop del Moderatore non consuma un tentativo
            out["perche"] = "interrotto dal Moderatore"
            if not self.shutting_down:
                await self.notice(f"Collaudatore interrotto: la tappa {sid} di {name} resta senza criterio.", "warn")
        except collaudo.CollaudoError as e:
            counted = not refused                         # una prova non approvata non e' un tentativo fallito
            out.update(ok=False, perche=str(e))
        except Exception as e:  # noqa: BLE001  (piano illeggibile, modello che non risponde, disco)
            counted, broken = False, True                 # un guasto non e' un tentativo fallito del Collaudatore
            out.update(ok=False, perche=f"errore: {type(e).__name__}: {str(e)[:200]}")
        finally:
            secs, tokens = time.time() - t0, self.turn_tokens
            e1 = monitor.energy_j()
            gross = round(e1 - e0) if e0 is not None and e1 is not None and e1 >= e0 else None
            last = out.get("ultima") or {}
            if counted:
                self.collaudo.record(name, sid, out["ok"], out["perche"],
                                     {"passi": out["passi"], "prove": out["prove"], "secondi": round(secs, 1),
                                      "modello": a["model"], "test": last.get("test"), "varianti": last.get("varianti"),
                                      "scoperte": last.get("scoperte")})
            self.events.emit("collaudo", None, phase="fine", area=a["area"], project=name, id=sid, ok=out["ok"],
                             why=out["perche"][:300], passi=out["passi"], prove=out["prove"], test=last.get("test"),
                             varianti=last.get("varianti"), scoperte=last.get("scoperte"), counted=counted,
                             seconds=round(secs, 1), tokens=tokens, gross_j=gross, model=a["model"])
            if not entry["text"]:
                entry["text"] = f"Criterio della tappa {sid} non scritto: {out['perche']}"
            entry["stats"] = self.last_stats
            self.transcript.append(entry)
            self.save()
            self.run_kind = None
            self.run_task = None
            self.current_agent = None
            self.resume_event.set()
            try:
                await self.broadcast({"type": "entry", "entry": entry})
                if out["ok"]:
                    await self.notice(f"Collaudatore: criterio di accettazione della tappa {sid} di {name} pronto "
                                      f"({last.get('test')} test, {last.get('scoperte')} varianti sbagliate scoperte su "
                                      f"{last.get('varianti')}; {secs:.0f} s). La tappa puo' partire.", "ok")
                elif counted:
                    left = ps["max_tentativi"] - self.collaudo.attempts(name, sid)
                    await self.notice(f"Collaudatore: criterio della tappa {sid} di {name} non accettato: "
                                      f"{out['perche'][:400]}. "
                                      + (f"Restano {left} tentativi." if left > 0 else
                                         "Tentativi finiti: serve una decisione del Moderatore."), "warn")
                elif broken:
                    await self.notice(f"Collaudatore: lavoro sulla tappa {sid} di {name} interrotto da un guasto "
                                      f"({out['perche'][:300]}). La tappa resta senza criterio; il tentativo non e' "
                                      f"contato: rimanda il progetto quando il guasto e' risolto.", "error")
                elif refused:
                    await self.notice(f"Collaudatore: la prova del criterio della tappa {sid} non e' stata approvata "
                                      f"({refused[-1]}). La tappa resta senza criterio; il tentativo non e' contato.",
                                      "warn")
                await self.brain.account(None, a["area"], secs, tokens, energy.net(gross, self.energy.base_w, secs))
                await self.set_state("idle", "")
                await self.broadcast_projects()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------- F2-04: cartella condivisa e coda dei progetti
    async def projects_payload(self) -> dict:
        ws = Path(self.cfg["workspace"])
        items = await asyncio.to_thread(projects.list_projects, ws)
        for p in items:
            p["last"] = self.project_last.get(p["name"])
            p["queued"] = p["name"] in self.queue
            p["running"] = p["name"] == self.run_project
            try:                                   # FA-06: tappe del piano e indicatore, se il progetto li ha
                plan = stages.load_plan(PLANS_DIR, p["name"])
                p["plan"] = stages.summary(plan, self.stages) if plan else None
                if p["plan"] and p["plan"].get("stato") == "non pronta" and self.col_area() is not None:   # FA-16
                    pos = stages.position(plan, self.stages)
                    p["plan"]["collaudo"] = {"puo": self.col_ready(p["name"], pos),
                                             "tentativi": self.collaudo.attempts(p["name"], pos["stage"]["id"]),
                                             "max": self.col_settings()["max_tentativi"],
                                             "esito": self.collaudo.last(p["name"], pos["stage"]["id"])[:300]}
            except stages.PlanError as e:
                p["plan"] = {"error": str(e)}
            if p["plan"]:
                p["indicator"] = self.indicator(p["name"])
        return {"type": "projects", "path": str(ws), "brief_name": projects.BRIEF, "items": items,
                "queue": list(self.queue), "running": self.run_project}

    async def broadcast_projects(self):
        try:
            await self.broadcast(await self.projects_payload())
        except OSError:
            pass

    async def queue_add(self, names: list) -> tuple[int, list[str]]:
        ws = Path(self.cfg["workspace"])
        added, skipped = 0, []
        for n in names:
            if not isinstance(n, str) or projects.project_path(ws, n) is None:
                skipped.append(f"{str(n)[:40]}: non e' una cartella della cartella condivisa")
            elif not projects.brief(ws, n):
                skipped.append(f"{n}: manca {projects.BRIEF}")
            elif n in self.queue or n == self.run_project:
                skipped.append(f"{n}: gia' in coda")
            else:
                self.queue.append(n)
                self.stage_runs[n] = 0     # FA-06: ogni invio del Moderatore da' un nuovo numero di giri
                added += 1
        if added:
            self.queue_hold = False    # il Moderatore ha messo in coda: anche la coda ripristinata riparte
        self.save_state()
        if self.queue and self.queue_task is None and not self.queue_hold:
            self.queue_task = asyncio.create_task(self.queue_loop())
        return added, skipped

    async def queue_loop(self):
        """Un progetto alla volta: il successivo parte quando lo swarm e' di nuovo libero."""
        try:
            while self.queue:
                if self.run_task:
                    await asyncio.sleep(0.5)
                    continue
                name = self.queue.pop(0)
                ws = Path(self.cfg["workspace"])
                text = projects.brief(ws, name)
                if not text:
                    await self.notice(f"Progetto {name} saltato: {projects.BRIEF} non c'e' piu'.", "warn")
                    self.save_state()
                    continue
                plan = stage = None
                try:                   # FA-06: un progetto con un piano lavora una tappa per giro
                    plan = stages.load_plan(PLANS_DIR, name)
                    if plan:
                        pos = stages.position(plan, self.stages)
                        if self.col_ready(name, pos):          # FA-16: manca il criterio, lo scrive il Collaudatore
                            stops = self.stops
                            await self.col_wait(name, plan, pos)
                            if self.shutting_down or stops != self.stops:
                                continue
                            plan = stages.load_plan(PLANS_DIR, name)
                            pos = stages.position(plan, self.stages)
                        if pos["stato"] != "aperta":
                            await self.notice(stages.why_stopped(plan, pos) + self.col_why(name, pos),
                                              "ok" if pos["stato"] == "finito" else "warn")
                            self.save_state()
                            continue
                        stage = pos["stage"]
                        await asyncio.to_thread(stages.prepare, plan, stage, ws)
                        text = stages.stage_brief(text, plan, pos, self.stages.last(name, stage["id"]),
                                                  self.stages.note(name, stage["id"]))
                        self.events.emit("stage", None, phase="inizio", project=name, id=stage["id"], n=pos["n"],
                                         total=pos["total"], tentativo=pos["tentativi"] + 1)
                except (stages.PlanError, OSError) as e:
                    await self.notice(f"Progetto {name} saltato: piano delle tappe non utilizzabile ({e}).", "warn")
                    self.save_state()
                    continue
                self.run_project = name
                self.save_state()      # FA-01: da qui un arresto riporta questo progetto in testa alla coda
                t0, stops = time.time(), self.stops
                self.stage_turns = (plan["turni"] or None) if stage else None
                try:
                    await self.user_message(projects.task_text(name, text), project=name)
                    await self.broadcast_projects()
                    while self.run_task:
                        await asyncio.sleep(0.5)
                finally:
                    self.stage_turns = None        # il limite della tappa non passa ai compiti successivi
                if self.run_project == name:   # motore classico: nessun esito strutturato da registrare
                    self.project_done(None, "nessun esito (motore classico)", time.time() - t0)
                if stage and not self.shutting_down and stops == self.stops:
                    await self.stage_done(name, plan, stage)
        finally:
            self.queue_task = None
            await self.broadcast_projects()

    async def stage_done(self, name: str, plan: dict, stage: dict):
        """FA-06: chiude la tappa solo se il controllo dei test e' passato E passano i test di accettazione del
        Moderatore. Poi, entro il limite di giri, rimette il progetto in testa alla coda: tappa successiva se
        chiusa, altro tentativo se no. Un compito interrotto dal Moderatore non conta come tentativo."""
        sid, last = stage["id"], self.project_last.get(name) or {}
        if str(last.get("esito") or "").startswith("interrotto"):
            return
        res = {"ok": False, "why": "il controllo dei test del compito non e' passato", "tail": "", "passed": 0,
               "failed": 0, "errors": 0, "expected": 0, "missing": []}
        if last.get("verified") is True:
            ok, _ = await self.request_approval("Accettazione tappa", stages.display(stage),
                                                str(Path(self.cfg["workspace"]) / name))
            await self.set_state(detail="")        # a swarm fermo non resta scritto "attende approvazione"
            if not ok:
                await self.notice(f"Tappa {sid} di {name}: test di accettazione non eseguiti (non approvati). "
                                  f"La tappa resta aperta.", "warn")
                return
            res = await asyncio.to_thread(stages.acceptance, plan, stage, Path(self.cfg["workspace"]))
        elif last.get("verified") is None:
            res["why"] = "il compito si e' chiuso senza un verdetto del controllo dei test"
        # I-50: chi riprova deve sapere quali test non passano, non solo che qualcosa non e' passato
        bad = res.get("bad") or (last.get("non_superati") if last.get("verified") is False else None) or []
        names = f"Test non superati: {', '.join(str(b) for b in bad)}\n" if bad and not res["ok"] else ""
        self.stages.record(name, sid, res["ok"], f"{res['why']}\n{names}{res['tail']}".strip(), last.get("trace_id"))
        pos = stages.position(plan, self.stages)
        self.events.emit("stage", last.get("trace_id"), phase="fine", project=name, id=sid, ok=res["ok"],
                         why=res["why"], passed=res["passed"], failed=res["failed"], errors=res["errors"],
                         expected=res["expected"], missing=res["missing"], done=pos["done"], total=pos["total"])
        self.stage_runs[name] = self.stage_runs.get(name, 0) + 1
        head = (f"Tappa {sid} di {name} chiusa ({res['why']}). Tappe chiuse: {pos['done']} di {pos['total']}."
                if res["ok"] else f"Tappa {sid} di {name} non chiusa: {res['why']}.")
        writable = self.col_ready(name, pos)        # FA-16: tappa senza criterio che il Collaudatore puo' scrivere
        if pos["stato"] != "aperta" and not writable:
            await self.notice(head + " " + stages.why_stopped(plan, pos) + self.col_why(name, pos),
                              "ok" if pos["stato"] == "finito" else "warn")
        elif self.stage_runs[name] >= plan["tappe_per_avvio"]:
            await self.notice(head + f" Limite di {plan['tappe_per_avvio']} giri per invio raggiunto: per proseguire "
                                     f"invia di nuovo il progetto allo swarm.", "ok" if res["ok"] else "warn")
        elif name not in self.queue:
            self.queue.insert(0, name)             # obiettivo a catena: prossima tappa, o un altro tentativo
            self.save_state()
            nxt = pos["stage"]
            await self.notice(head + (f" Prossima tappa: {nxt['id']} ({nxt['titolo']}): non ha un criterio di "
                                      f"accettazione, lo prepara il Collaudatore." if writable else
                                      f" Prossima tappa: {nxt['id']} ({nxt['titolo']})." if res["ok"] else
                                      f" Nuovo tentativo ({pos['tentativi'] + 1} di {plan['max_tentativi']})."),
                              "ok" if res["ok"] else "warn")
        await self.broadcast_projects()

    def indicator(self, name: str) -> dict | None:
        """FA-06: l'indicatore del progetto (piani/<progetto>/stato.json), scritto dal suo script di misura."""
        try:
            d = json.loads((PLANS_DIR / name / "stato.json").read_text(encoding="utf-8"))
            return {k: d.get(k) for k in ("indice", "livello", "livello_nome", "misure_valide", "parametri", "data",
                                          "veto", "prossimo")} if isinstance(d, dict) else None
        except (OSError, ValueError):
            return None

    def project_done(self, trace_id: str | None, esito: str | None, seconds: float):
        """Registra l'esito del progetto in corso (un JSON per riga in memory/progetti.jsonl)."""
        if self.shutting_down:   # FA-01: il server si sta chiudendo, il progetto riparte al riavvio: nessun esito
            return
        name, self.run_project = self.run_project, None
        self.save_state()
        if not name:
            return
        rec = {"project": name, "trace_id": trace_id, "esito": esito, "verified": self.task_gate,
               "controllo": self.task_gate_why if self.task_gate is not None else None,   # I-49: origine del verdetto
               "secondi": round(seconds), "turni": self.brain.turns, "ts": round(time.time(), 1),
               "session": self.session_file.name}
        if self.task_gate is False and self.task_bad:
            rec["non_superati"] = list(self.task_bad)       # I-50: il tentativo successivo riparte da questi nomi
        self.project_last[name] = rec
        try:
            projects.append_outcome(PROJECTS_PATH, rec)
        except OSError:
            pass

    @staticmethod
    def _size(msgs: list[dict]) -> int:
        n = 0
        for m in msgs:
            n += len(m.get("content") or "")
            for tc in m.get("tool_calls") or []:
                n += len(json.dumps(tc["function"].get("arguments", {}), ensure_ascii=False))
        return n

    def fit_context(self, a: dict, system: str, hist: list[dict], turn: list[dict]) -> list[dict]:
        budget = int((a["num_ctx"] - a["num_predict"] - 1500) * CHARS_PER_TOKEN)
        budget -= len(json.dumps(TOOL_SPECS)) + len(system)
        # 1) accorcia i risultati vecchi degli strumenti nel turno corrente
        tool_idx = [i for i, m in enumerate(turn) if m["role"] == "tool"]
        for i in tool_idx[:-2]:
            if self._size(hist) + self._size(turn) <= budget:
                break
            c = turn[i]["content"]
            if len(c) > 500:
                turn[i]["content"] = c[:400] + "\n...[output vecchio accorciato]"
        # 2) elimina i messaggi storici piu' vecchi, tenendo il primo (il compito)
        hist = list(hist)
        dropped = False
        while len(hist) > 2 and self._size(hist) + self._size(turn) > budget:
            hist.pop(1)
            dropped = True
        if dropped:
            hist.insert(1, {"role": "assistant" if hist[0]["role"] == "user" else "user",
                            "content": "[... messaggi precedenti omessi per limiti di contesto ...]"})
        # 3) ultimo ripiego: taglia il messaggio storico piu' lungo
        while self._size(hist) + self._size(turn) > budget and hist:
            longest = max(hist, key=lambda m: len(m["content"]))
            if len(longest["content"]) < 2000:
                break
            longest["content"] = longest["content"][:1000] + "\n...[tagliato]...\n" + longest["content"][-800:]
        return [{"role": "system", "content": system}] + hist + turn

    # ----------------------------------------------------------- the loop
    async def checkpoint(self):
        """Punto in cui pausa e guard di memoria/disco vengono applicati."""
        g = self.cfg["guard"]
        while True:
            if not self.resume_event.is_set():
                await self.set_state("paused", "In pausa")
                await self.resume_event.wait()
                await self.set_state("running", "")
            s = monitor.snapshot()
            if s["disk_free_gb"] < g["min_free_disk_gb"]:
                self.resume_event.clear()
                await self.notice(f"Spazio disco basso ({s['disk_free_gb']} GB): swarm in pausa. "
                                  "Libera spazio e premi Riprendi.", "error")
                continue
            break
        await self.inter_serve()     # FA-10: tra un passo e l'altro puo' rispondere l'Intermediario

    async def run_conversation(self, start_agent: str):
        self.cfg["_auto_turns"] = 0
        speaker = start_agent
        spoken: list[str] = []
        try:
            await self.set_state("running", "")
            while True:
                text = await self.run_turn(speaker)
                spoken.append(speaker)
                if "[FATTO]" in text:
                    # si chiude solo se: chi parla e' il revisore (can_finish) E l'altro agente
                    # ha gia' lavorato in questa conversazione (niente [FATTO] sul piano iniziale)
                    others_worked = any(s != speaker for s in spoken)
                    if self.agent(speaker).get("can_finish", True) and others_worked:
                        await self.notice("Compito segnato come completato. In attesa del Moderatore.", "ok")
                        break
                    await self.notice(f"[FATTO] di {speaker} ignorato: il lavoro non e' ancora stato "
                                      "eseguito/verificato dall'altro agente.", "warn")
                if "@moderatore" in text.lower():
                    await self.notice(f"{speaker} chiede l'intervento del Moderatore.", "warn")
                    break
                self.cfg["_auto_turns"] += 1
                if self.cfg["_auto_turns"] >= self.cfg["max_auto_turns"]:
                    await self.notice(f"Raggiunto il limite di {self.cfg['max_auto_turns']} turni automatici. "
                                      "Scrivi un messaggio per continuare.", "warn")
                    break
                nxt = self.other(speaker)
                for a in self.cfg["agents"]:  # menzione esplicita @Nome
                    if a["name"] != speaker and f"@{a['name'].lower()}" in text.lower():
                        nxt = a["name"]
                speaker = nxt
        except asyncio.CancelledError:
            await self.notice("Conversazione interrotta dal Moderatore.", "warn")
        except Exception as e:  # noqa: BLE001
            await self.notice(f"Errore: {type(e).__name__}: {e}", "error")
        finally:
            for ap in list(self.approvals.values()):
                if not ap["future"].done():
                    ap["future"].set_result((False, "interrotto"))
            self.current_agent = None
            self.run_task = None
            self.resume_event.set()
            await self.set_state("idle", "")

    async def run_bus(self, text: str, user_entry: dict | None = None):
        """Un compito sul motore per aree: percept al Talamo, poi i messaggi seguono il connettoma."""
        t0 = time.time()
        env = None
        esito = None
        self.task_gate = None
        self.swaps.reset()
        self.task_res = {"ram_min_gb": None, "swap_max_pct": None}
        try:
            await self.inter_quiet()     # FA-10: una risposta dell'Intermediario in corso finisce prima del compito
            await self.set_state("running", "")
            # F2-05/F2-12: fondo della GPU prima del compito (nessuna chiamata al modello in questa finestra)
            base_s = float(self.cfg.get("energy_baseline_s", 5))
            if base_s > 0:
                await self.set_state(detail=f"Misuro il consumo a riposo della GPU ({base_s:.0f} s)...")
            self.energy.begin(await energy.baseline_w(monitor.energy_j, base_s))
            t0 = time.time()
            self.brain.max_turns = self.stage_turns or self.cfg["max_auto_turns"]   # FA-06: limite della tappa
            self.brain.reserve = int(self.cfg.get("verify_reserve_turns", 1))
            self.gate = TestGate(Path(self.cfg["workspace"]), timeout=self.cfg.get("command_timeout_s", 120))
            await asyncio.to_thread(self.gate.begin)
            self.task_gate, self.task_gate_why, self.gate_refused, self.task_bad = None, None, False, []
            await self.make_advisor()
            if self.advisor:
                self.advisor.begin()
            env = self.brain.start(text)
            self.current_trace = env["trace_id"]
            if user_entry is not None:
                user_entry["trace_id"] = env["trace_id"]
                self.save()
            self.events.emit("note", env["trace_id"], text="compito ricevuto", session=self.session_file.name)
            await asyncio.to_thread(self.replay_start, env["trace_id"])
            while True:
                await self.checkpoint()
                if not await self.brain.bus.dispatch():
                    break
            out = self.brain.outcome
            frm = out["from"].split("/")[0] if out else None
            # I-49: compito fermato senza [FATTO], per limite di turni o dalla Selezione. Il controllo dei test parte
            # lo stesso sullo stato lasciato nella cartella: non riparte nessun agente, cambia solo il verdetto
            # registrato (e, per un progetto a tappe, se i test di accettazione vengono eseguiti).
            halted = (out is None and self.brain.stopped) or (
                out is not None and out["type"] == "signal" and frm == "Selezione")
            if halted and "test_gate" in self.brain.services and not self.gate_refused:
                await self.test_gate(env["trace_id"], "Controllo finale", GATE_END)
            if out and out["type"] == "result" and frm in ("Memoria", "Amigdala", "Omeostasi"):
                await self.add_entry({"kind": "system", "text": out["content"], "level": "info",
                                      "trace_id": env["trace_id"], "area": frm})
            elif out and out["type"] == "result":
                await self.notice("Compito completato e verificato dal Revisore. In attesa del Moderatore.", "ok")
            elif out and out["type"] == "signal" and frm != "Selezione":
                await self.notice(f"{out['from'].split('/')[-1]} chiede l'intervento del Moderatore.", "warn")
            esito = (f"{out['type']} da {frm}" if out else ("limite turni" if self.brain.stopped else "nessun esito"))
            self.energy.stop()
            rep = self.swaps.report()
            self.events.emit("note", env["trace_id"], text="fine compito", esito=esito, talamo=self.brain.last_label,
                             omeostasi=dict(rep, **self.task_res), secondi=round(time.time() - t0))
            self.events.add_metric("Omeostasi", scambi=rep["scambi"], caricamenti=rep["caricamenti"],
                                   turni=rep["turni"])
            if out is None or frm not in ("Memoria", "Amigdala", "Omeostasi"):
                entries = [e for e in self.transcript if e.get("trace_id") == env["trace_id"]]
                self.memory.record(env["trace_id"], text, esito, entries, time.time() - t0)
                # F2-11: domanda di turni per tipo di compito (solo indicazione, il limite non cambia)
                dem = TurnDemand(DEMAND_PATH).update(self.brain.last_label, self.brain.turns, esito == "limite turni")
                self.events.emit("turn_demand", env["trace_id"], riserva=self.brain.reserve_used, **dem)
                if dem["n"] >= 3 and dem["D"] > self.cfg["max_auto_turns"]:
                    await self.notice(f"I compiti di tipo {dem['label']} usano in media {dem['D']:.1f} turni, piu' del "
                                      f"limite di {self.cfg['max_auto_turns']}: valuta di alzarlo nelle impostazioni.",
                                      "info")
            if self.advisor:
                # verdetto per CPM01: controllo dei test se c'e' stato; limite di turni o stop della Selezione = fallito;
                # domande al Moderatore e risposte delle aree deterministiche = nessun verdetto
                verified = self.task_gate
                if verified is None and (esito == "limite turni" or frm == "Selezione"):
                    verified = False
                learned = self.advisor.finish(verified)
                self.events.emit("cpm_learn", env["trace_id"], verified=verified, learned=learned)
            await asyncio.to_thread(self.replay_finish, env["trace_id"], text)
            # F2-05/F2-12: fondo dopo il compito, poi energia lorda e netta del compito e degli scambi
            if base_s > 0:
                await self.set_state(detail=f"Misuro il consumo a riposo della GPU dopo il compito ({base_s:.0f} s)...")
            en = self.energy.finish(await energy.baseline_w(monitor.energy_j, base_s))
            self.events.emit("energia", env["trace_id"], esito=esito, talamo=self.brain.last_label,
                             turni=rep["turni"], **en)
            self.events.add_metric("Omeostasi", gpu_j=en["gross_j"], gpu_net_j=en["net_j"],
                                   swap_net_j=en["swap_net_j"])
        except asyncio.CancelledError:
            esito = esito or "interrotto"
            self.brain.stopped = True
            self.brain.bus.queue.clear()
            if not self.shutting_down:
                await self.notice("Conversazione interrotta dal Moderatore.", "warn")
        except Exception as e:  # noqa: BLE001
            esito = esito or "errore"
            self.brain.bus.queue.clear()
            await self.notice(f"Errore: {type(e).__name__}: {e}", "error")
        finally:
            self.events.save_metrics(self.metrics_file)
            for ap in list(self.approvals.values()):
                if not ap["future"].done():
                    ap["future"].set_result((False, "interrotto"))
            had_project = self.run_project is not None
            self.project_done(env["trace_id"] if env else None, esito, time.time() - t0)   # F2-04
            self.current_agent = None
            self.current_trace = None
            self.run_task = None
            self.resume_event.set()
            await self.set_state("idle", "")
            if had_project:
                await self.broadcast_projects()

    # ------------------------------------------------------ F2-09: registri di prova
    def replay_start(self, trace_id: str):
        """Copia del workspace all'inizio del compito (pochi KB: solo file del progetto, niente cartelle nascoste)."""
        if not self.cfg.get("replay_records", True):
            return
        try:
            explore.copy_workspace(Path(self.cfg["workspace"]), REPLAY_DIR / trace_id / "start",
                                   EXCLUDE_DIRS | {explore.REPLAY_DIRNAME})
        except OSError as e:
            self.events.emit("note", trace_id, text="registro di prova non salvato", error=str(e)[:200])

    def replay_finish(self, trace_id: str, task: str):
        """Con un verdetto del controllo dei test salva il registro; senza verdetto la copia iniziale si toglie."""
        d = REPLAY_DIR / trace_id
        if not (d / "start").exists():
            return
        if self.task_gate is None:
            shutil.rmtree(d, ignore_errors=True)     # copia temporanea creata dal server, non dati dell'utente
            return
        try:
            explore.copy_workspace(Path(self.cfg["workspace"]), d / "end", EXCLUDE_DIRS | {explore.REPLAY_DIRNAME})
            turns = [{"agent": e["agent"], "area": e.get("area"), "model": e.get("model"), "text": e.get("text", "")}
                     for e in self.transcript if e.get("trace_id") == trace_id and e["kind"] == "agent"]
            agents = [{k: a.get(k) for k in ("name", "area", "model", "role", "tools", "num_ctx", "num_predict",
                                              "temperature", "think")} for a in self.brain.agents()]
            rec = {"trace_id": trace_id, "task": task, "label": self.brain.last_label, "verified": self.task_gate,
                   "ts": time.time(), "turns": turns, "agents": agents}
            (d / "record.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            explore.prune_records(REPLAY_DIR, REPLAY_ARCHIVE)
            self.events.emit("replay_record", trace_id, turns=len(turns), verified=self.task_gate)
        except OSError as e:
            self.events.emit("note", trace_id, text="registro di prova non salvato", error=str(e)[:200])

    async def run_agent_bus(self, agent: dict, env: dict) -> str:
        """Turno di un agente per il Brain: stesso ciclo con strumenti del motore classico, piu' eventi e metriche."""
        t0 = time.time()
        e0 = monitor.energy_j()
        self.turn_tokens = 0
        try:
            text = await self.run_turn(agent["name"], a=agent, env=env)
        except Exception:
            self.events.add_metric(agent["name"], errors=1)
            raise
        e1 = monitor.energy_j()
        joules = round(e1 - e0, 1) if e0 is not None and e1 is not None and e1 >= e0 else None
        secs = time.time() - t0
        self.swaps.turn()
        net_j = energy.net(joules, self.energy.base_before, secs)
        self.events.add_metric(agent["name"], turns=1, wall_s=round(secs, 1))
        self.events.emit("turn", env["trace_id"], agent=agent["address"], model=agent["model"],
                         in_reply_to=env["id"], chars=len(text), seconds=round(secs, 1), tokens=self.turn_tokens,
                         gpu_j=joules, gpu_net_j=net_j)
        if self.advisor:
            # F2-10: CPM01 impara l'energia netta (fondo GPU tolto)
            self.advisor.turn(agent["area"], agent["model"], secs, self.turn_tokens, net_j)
        # FH-01: a turno finito le misure si confrontano con il bilancio del contratto dell'area
        await self.brain.account(env, agent["area"], secs, self.turn_tokens, net_j)
        return text

    async def run_turn(self, name: str, a: dict | None = None, env: dict | None = None,
                       channel: str | None = None) -> str:
        """channel = nome dell'agente per una chat diretta (F2-04): prompt e storia propri, sola lettura."""
        a = a or self.agent(name)
        self.current_agent = name
        upto = len(self.transcript)
        system = self.direct_prompt(a) if channel else self.system_prompt(a)
        turn: list[dict] = []
        eid = uuid.uuid4().hex[:10]
        entry = {"id": eid, "kind": "agent", "agent": name, "model": a["model"], "text": "",
                 "thinking": "", "tools": [], "ts": time.time()}
        if env is not None:
            entry.update(area=a.get("area"), trace_id=env["trace_id"])
        if channel:
            entry.update(area=a.get("area"), channel=channel)
        await self.broadcast({"type": "stream_start", "entry": entry})
        final_text = ""
        completed = False
        force_final = False
        cuts = 0                                  # I-51: chiamate troncate dal limite di uscita in questo turno
        halted = False                            # FH-01: operazione fuori contratto in un'area con reazione "ferma"
        sel = self.brain.selection if env is not None else None
        try:
            for step in range(self.cfg["max_tool_steps"] + 1):
                await self.checkpoint()
                # messaggi del moderatore arrivati durante il turno
                while self.inbox:
                    turn.append({"role": "user", "content": f"[Moderatore]: {self.inbox.pop(0)}"})
                await self.ensure_model(a["model"])
                await self.set_state("running", f"{name} sta pensando..." if step == 0 else f"{name}: passo {step + 1}")
                hist = (self.direct_history(name, upto) if channel
                        else self.history_for(name, upto, env["trace_id"] if env is not None else None))
                msgs = self.fit_context(a, system, hist, turn)
                use_tools = step < self.cfg["max_tool_steps"] and not force_final
                if not use_tools:
                    why = ("la Selezione ha fermato una ripetizione di strumenti" if force_final
                           else "limite di passi raggiunto")
                    msgs.append({"role": "user", "content": f"[Sistema]: {why}. "
                                 "Rispondi ora con un riepilogo per il team, senza strumenti."})
                think = a.get("think")
                if think == "first":  # ragiona solo al primo passo del turno (pianificazione/revisione)
                    think = step == 0
                ce0, ct0 = monitor.energy_j(), time.monotonic()
                content, thinking, calls = await self.chat(a, msgs, eid, use_tools, think)
                ls = self.last_stats.get("load_s") if self.last_stats.get("model") == a["model"] else 0
                self.swap_energy(a["model"], ce0, ct0, float(ls or 0))
                entry["thinking"] += thinking
                if env is not None:
                    s = self.last_stats
                    self.events.add_metric(name, prompt_tokens=s.get("prompt_tokens"), gen_tokens=s.get("gen_tokens"),
                                           load_s=s.get("load_s"))
                # I-51: risposta fermata dal limite di uscita. Una chiamata rimasta nel testo non e' mai partita:
                # l'agente lo deve sapere, e chi legge dopo di lui non deve credere che il file sia cambiato.
                cut = self.last_stats.get("done_reason") == "length"
                leak = cut_call(content) if cut else None
                if cut:
                    self.events.emit("cut", env["trace_id"] if env is not None else None, agent=name,
                                     tool=leak[1] if leak else None, gen_tokens=self.last_stats.get("gen_tokens"),
                                     retry=bool(leak and use_tools and cuts < MAX_CUT_RETRIES))
                if leak:
                    lost = f"(chiamata a {leak[1]} troncata dal limite di uscita: NON eseguita, nessun file modificato)"
                    content = (leak[0] + "\n" + lost).strip()
                    again = CUT_NOTE.format(n=self.last_stats.get("gen_tokens"), tool=leak[1])
                if not calls:
                    if leak and use_tools and cuts < MAX_CUT_RETRIES:     # glielo si dice e riprova nello stesso turno
                        cuts += 1
                        entry["text"] += content + "\n"
                        turn += [{"role": "assistant", "content": content}, {"role": "user", "content": again}]
                        if env is not None:
                            await self.notice(f"{name}: chiamata a {leak[1]} troncata dal limite di uscita, non "
                                              f"eseguita. Avvisato: riprova a piccoli pezzi ({cuts} di "
                                              f"{MAX_CUT_RETRIES}).", "warn")
                        continue
                    final_text = content.strip()
                    if cut and not leak:
                        final_text = squeeze(final_text) + "\n(risposta troncata dal limite di uscita)"
                    break
                turn.append({"role": "assistant", "content": content, "tool_calls": calls})
                if content.strip():
                    entry["text"] += content.strip() + "\n"
                for c in calls:
                    fn = c["function"]
                    tname, args = fn.get("name", "?"), fn.get("arguments") or {}
                    if isinstance(args, str):
                        try:
                            args = json.loads(args)
                        except json.JSONDecodeError:
                            args = {}
                    brief = ", ".join(f"{k}={str(v)[:60]!r}" for k, v in args.items() if k not in ("content", "new_text", "old_text"))
                    await self.checkpoint()
                    await self.broadcast({"type": "tool_call", "id": eid, "name": tname, "args": args})
                    await self.set_state(detail=f"{name} esegue {tname}")
                    if channel and tname not in a["tools"]:
                        result = (f"ERRORE: {tname} non e' disponibile nella chat diretta (sola lettura). "
                                  f"Strumenti permessi qui: {', '.join(a['tools']) or 'nessuno'}. "
                                  "Il lavoro sui file parte dalla chat di gruppo.")
                    elif a.get("tools") is not None and tname not in a["tools"]:
                        result = (f"ERRORE: {tname} non e' tra le operazioni dell'area {a.get('area')}. "
                                  f"Strumenti permessi: {', '.join(a['tools']) or 'nessuno'}."
                                  + (" Il lavoro sui file spetta al Coder."
                                     if tname in ("write_file", "edit_file", "run_command") else ""))
                        if env is not None:       # FH-01: fuori contratto. Non eseguita, registrata, segnalata
                            halted = self.brain.refuse_operation(env, a["area"], tname) == "ferma"
                            await self.notice(f"Contratto: {name} ha chiesto {tname}, che il contratto dell'area "
                                              f"{a['area']} non prevede. Non eseguito.", "warn")
                    else:
                        result = await self.tools.call(name, tname, args)
                    if env is not None:
                        self.events.add_metric(name, tool_calls=1)
                        self.events.emit("tool", env["trace_id"], agent=a.get("address", name), tool=tname,
                                         args=brief[:300], result=(result or "")[:300])
                    entry["tools"].append({"name": tname, "args": args, "brief": brief, "result": result})
                    await self.broadcast({"type": "tool_result", "id": eid, "name": tname, "result": result})
                    turn.append({"role": "tool", "content": result, "tool_name": tname})
                    if halted:
                        break
                    verdict = sel.tool_call(tname, args, result) if sel else None
                    if verdict == WARN:
                        turn.append({"role": "user", "content": "[Selezione]: stai ripetendo la stessa azione con "
                                     "lo stesso risultato. Cambia approccio oppure chiudi il turno con un riepilogo."})
                        self.events.emit("selection", env["trace_id"], agent=name, tool_loop="avviso", tool=tname)
                    elif verdict == STOP:
                        force_final = True
                        self.events.emit("selection", env["trace_id"], agent=name, tool_loop="stop", tool=tname)
                        await self.notice(f"Selezione: {name} ripete {tname} con lo stesso risultato: turno chiuso.", "warn")
                        break
                if halted:
                    final_text = "(turno chiuso: operazione fuori dal contratto dell'area)"
                    break
                if leak and not force_final:      # le chiamate complete sono partite, l'ultima e' rimasta a meta'
                    turn.append({"role": "user", "content": again})
            entry["text"] = (entry["text"] + final_text).strip()
            completed = True
            return entry["text"]
        finally:
            entry["stats"] = self.last_stats
            if not completed:
                entry["text"] = (entry["text"] + "\n(turno interrotto)").strip()
            elif not entry["text"]:
                entry["text"] = "(nessun messaggio)"
            self.transcript.append(entry)
            self.save()
            await self.broadcast({"type": "entry", "entry": entry})

    async def chat(self, a: dict, msgs: list[dict], eid: str, use_tools: bool, think=None):
        body = {"model": a["model"], "messages": msgs, "stream": True, "keep_alive": "15m",
                "options": {"num_ctx": a["num_ctx"], "num_predict": a["num_predict"],
                            "temperature": a["temperature"]}}
        if use_tools:
            allowed = a.get("tools")  # strumenti dell'area (brain.json); assente = tutti
            # FA-10: un agente fuori dal bus porta le sue specifiche (l'Intermediario ha lo strumento `istruzione`)
            body["tools"] = a.get("specs") or [t for t in TOOL_SPECS
                                               if allowed is None or t["function"]["name"] in allowed]
        if think is not None:
            body["think"] = think
        content, thinking, calls = [], [], []
        t0 = time.time()
        if providers.is_cloud(a["model"]):      # I-66: risposta intera, non a pezzi
            r = await self.cloud_call(a["model"], msgs, body.get("tools"), a["num_predict"], a["temperature"])
            if r["content"]:
                await self.broadcast({"type": "delta", "id": eid, "field": "content", "text": r["content"]})
            st, wall = r["stats"], max(time.time() - t0, 1e-9)
            self.turn_tokens = getattr(self, "turn_tokens", 0) + st["gen_tokens"]
            self.last_stats = {"model": a["model"], "load_s": 0, "prompt_tokens": st["prompt_tokens"],
                               "gen_tokens": st["gen_tokens"], "gen_tps": round(st["gen_tokens"] / wall, 1),
                               "wall_s": round(wall, 1),
                               "ctx_pct": round(100 * (st["prompt_tokens"] + st["gen_tokens"]) / a["num_ctx"]),
                               "done_reason": st["done_reason"]}
            await self.broadcast({"type": "llm_stats", "stats": self.last_stats})
            return r["content"], "", r["calls"]
        async with self.http.stream("POST", self.cfg["ollama_host"] + "/api/chat", json=body) as r:
            if r.status_code != 200:
                raise RuntimeError(f"Ollama {r.status_code}: {(await r.aread()).decode()[:300]}")
            async for line in r.aiter_lines():
                if not line.strip():
                    continue
                ch = json.loads(line)
                if "error" in ch:
                    raise RuntimeError(f"Ollama: {ch['error']}")
                m = ch.get("message", {})
                if m.get("thinking"):
                    thinking.append(m["thinking"])
                    await self.broadcast({"type": "delta", "id": eid, "field": "thinking", "text": m["thinking"]})
                if m.get("content"):
                    content.append(m["content"])
                    await self.broadcast({"type": "delta", "id": eid, "field": "content", "text": m["content"]})
                if m.get("tool_calls"):
                    calls.extend(m["tool_calls"])
                if ch.get("done"):
                    ev = ch.get("eval_count", 0)
                    self.turn_tokens = getattr(self, "turn_tokens", 0) + ev
                    self.last_stats = {
                        "model": a["model"],
                        "load_s": round(ch.get("load_duration", 0) / 1e9, 1),
                        "prompt_tokens": ch.get("prompt_eval_count", 0),
                        "gen_tokens": ev,
                        "gen_tps": round(ev / max(ch.get("eval_duration", 1) / 1e9, 1e-9), 1),
                        "wall_s": round(time.time() - t0, 1),
                        "ctx_pct": round(100 * (ch.get("prompt_eval_count", 0) + ev) / a["num_ctx"]),
                        "done_reason": ch.get("done_reason"),      # "length" = fermata dal limite di uscita
                    }
                    await self.broadcast({"type": "llm_stats", "stats": self.last_stats})
        return "".join(content), "".join(thinking), calls

    # ------------------------------------------------------ moderator API
    async def busy(self, ws: WebSocket | None, text: str, channel: str | None, why: str):
        """Messaggio non accettato: lo si dice a chi l'ha scritto, che ritrova il testo nella casella."""
        if ws is None:
            await self.notice(why, "warn")
            return
        try:
            await ws.send_text(json.dumps({"type": "busy", "text": text, "channel": channel or "", "why": why},
                                          ensure_ascii=False))
        except Exception:  # noqa: BLE001
            pass

    async def user_message(self, text: str, target: str = "auto", channel: str | None = None,
                           project: str | None = None, ws: WebSocket | None = None, via: str | None = None,
                           analysis: bool = False):
        """via = nome dell'area che ha scritto il testo per conto del Moderatore (FA-10: l'Intermediario).
        analysis = domanda di sola analisi per l'Intermediario."""
        text = text.strip()
        if not text:
            return
        area = self.inter_area()
        if channel and area is not None and channel == area["name"]:   # FA-10: non occupa lo swarm
            await self.inter_message(text, ws, analysis)
            return
        if channel:   # F2-04: chat diretta con un agente, fuori dal bus
            agent = self.direct_agent(channel)
            if agent is None:
                await self.busy(ws, text, channel, f"Nessun agente con il nome {channel}.")
                return
            if self.run_task and self.run_channel != channel:
                await self.busy(ws, text, channel, "Lo swarm sta lavorando: la chat diretta usa lo stesso modello "
                                "in memoria, quindi aspetta la fine del turno oppure premi Stop.")
                return
            await self.add_entry({"kind": "user", "text": text, "channel": channel})
            if self.run_task:          # la stessa chat diretta sta ancora rispondendo: entra nel turno in corso
                self.inbox.append(text)
                return
            self.run_channel = channel
            self.run_task = asyncio.create_task(self.run_direct(agent))
            return
        if self.run_task and self.run_channel:
            await self.busy(ws, text, None, f"E' in corso una chat diretta con {self.run_channel}: aspetta la "
                            "risposta oppure premi Stop, poi scrivi al gruppo.")
            return
        if self.run_task and self.run_kind == "collaudo":     # FA-16
            await self.busy(ws, text, None, "Il Collaudatore sta scrivendo il criterio di accettazione di una tappa: "
                            "aspetta che finisca oppure premi Stop, poi scrivi al gruppo.")
            return
        if self.run_task and self.run_kind == "ciclo":
            if project:      # la coda aspetta: il progetto torna in testa e riparte a ciclo finito
                self.queue.insert(0, project)
                self.run_project = None
                self.save_state()
                return
            await self.busy(ws, text, None, "La Rete di default sta scrivendo proposte: aspetta la fine del ciclo "
                            "oppure premi Stop, poi scrivi al gruppo.")
            return
        ent = {"kind": "user", "text": text, "to": target}
        if project:
            ent["project"] = project
        if via:
            ent["via"] = via
        if self.run_task and self.current_trace:
            ent["trace_id"] = self.current_trace
        await self.add_entry(ent)
        if self.run_task:
            self.inbox.append(text)
            if not self.resume_event.is_set():
                self.resume_event.set()
            return
        if self.bus_engine:
            # ogni ingresso passa dal Talamo (regola strutturale); la destinazione la decide il connettoma
            self.run_task = asyncio.create_task(self.run_bus(text, ent))
            return
        names = [a["name"] for a in self.cfg["agents"]]
        start = target if target in names else None
        if start is None:
            for n in names:
                if f"@{n.lower()}" in text.lower():
                    start = n
        if start is None:
            last = next((e["agent"] for e in reversed(self.transcript) if e["kind"] == "agent"), None)
            start = last or self.cfg["first_speaker"]
        self.run_task = asyncio.create_task(self.run_conversation(start))

    async def stop(self):
        if self.run_task:
            self.run_task.cancel()

    async def stop_all(self):
        """Stop del Moderatore: ferma tutto. Turno in corso, ciclo di proposte, progetti in attesa e lavoro
        autonomo (FA-01): dopo Stop lo swarm non avvia nulla da solo finche' l'autonomia non viene riaccesa."""
        self.stops += 1               # FA-06: la catena delle tappe non prosegue dopo uno Stop
        if self.queue:
            n = len(self.queue)
            self.queue.clear()
            await self.notice(f"Coda dei progetti svuotata ({n} in attesa).", "warn")
        self.queue_hold = False
        if self.autonomy:
            await self.set_autonomy(False, "Stop del Moderatore")
            await self.notice("Autonomia spenta con Stop: lo swarm non avvia nulla da solo finche' non la "
                              "riaccendi.", "warn")
        self.save_state()
        self.inter_todo = False        # FA-10: Stop ferma anche una risposta dell'Intermediario, in corso o in attesa
        if self.inter_task is not None and not self.inter_task.done():
            self.inter_task.cancel()
        await self.stop()
        await self.broadcast_projects()
        await self.broadcast_auto(force=True)
        await self.broadcast_inter()

    async def guard_loop(self):
        g_warned = False
        while True:
            try:
                s = monitor.snapshot()
                await self.broadcast({"type": "stats", "stats": s})
                g = self.cfg["guard"]
                if self.run_task:  # RNF-01: minimo di RAM libera e massimo di paging durante il compito
                    r = self.task_res
                    r["ram_min_gb"] = min(r["ram_min_gb"] or 99, s["ram_free_gb"])
                    r["swap_max_pct"] = max(r["swap_max_pct"] or 0, s["swap_pct"])
                acts = dict(homeostasis.check(s, g))   # Omeostasi: guardie
                if self.run_task and "abort" in acts:
                    await self.notice(acts["abort"] + ". Chiudi altre app e riprova.", "error")
                    await self.stop()
                elif "warn" in acts and not g_warned:
                    g_warned = True
                    await self.notice("Attenzione: " + acts["warn"] + ".", "warn")
                elif s["ram_free_gb"] >= g["min_free_ram_gb"] + 1:
                    g_warned = False
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(2)


swarm: Swarm | None = None


@asynccontextmanager
async def lifespan(_app):
    global swarm
    swarm = Swarm()
    guard = asyncio.create_task(swarm.guard_loop())
    pump = asyncio.create_task(swarm.event_pump())
    auto = asyncio.create_task(swarm.autonomy_loop())
    inter = asyncio.create_task(swarm.inter_loop())
    sik_api.stato_swarm = lambda: swarm.state          # sezione «Nodo SIK»: propone solo a swarm fermo
    sik_api.origine_locale = local_origin
    sik = asyncio.create_task(sik_api.giro())
    await swarm.after_start()
    yield
    # FA-01: in chiusura lo stato salvato non si tocca piu': al riavvio coda e progetto in corso riprendono
    swarm.shutting_down = True
    for t in (guard, pump, auto, inter, sik, swarm.inter_task, swarm.queue_task):
        if t is not None:
            t.cancel()
    await swarm.stop()


app = FastAPI(lifespan=lifespan)
app.include_router(sik_api.router)


@app.get("/")
async def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/provider/stato")
async def provider_stato(req: Request):
    """I-66: provider in cloud e modelli disponibili. Dice se una chiave c'e', mai quale."""
    if not local_origin(req.headers.get("origin"), req.headers.get("host")):
        return JSONResponse({"errore": "origine non ammessa"}, status_code=403)
    return await swarm.models_payload()


@app.post("/provider/chiave")
async def provider_chiave(req: Request):
    """Salva (o toglie, con testo vuoto) la chiave API di un provider in swarm/.env. La chiave non torna indietro,
    non va nei registri e non viene trasmessa alle altre pagine: si dice solo che c'e'."""
    if not local_origin(req.headers.get("origin"), req.headers.get("host")):
        return JSONResponse({"errore": "origine non ammessa"}, status_code=403)
    try:
        d = await req.json()
        pid, value = str(d.get("provider", "")), d.get("chiave")
        await asyncio.to_thread(providers.set_key, pid, value if isinstance(value, str) else None)
    except (providers.ProviderError, ValueError, AttributeError, OSError) as e:
        return JSONResponse({"errore": str(e)[:300]}, status_code=400)
    swarm.events.emit("provider_key", None, provider=pid, presente=bool(providers.key(pid)[0]))
    mp = await swarm.models_payload()
    await swarm.broadcast(mp)
    return mp


EDITABLE = {"workspace", "read_roots", "write_roots", "auto_approve_commands", "max_auto_turns",
            "max_tool_steps", "command_timeout_s", "first_speaker", "engine", "amigdala_llm"}
AGENT_EDITABLE = {"model", "num_ctx", "num_predict", "temperature", "think", "role", "can_finish"}


def public_cfg(cfg: dict) -> dict:
    return {k: v for k, v in cfg.items() if not k.startswith("_")}


LOCAL_HOSTS = ("127.0.0.1", "localhost")


def local_origin(origin: str | None, host: str | None) -> bool:
    """FA-14: la pagina che si collega e' quella di questo server? Un browser lascia che qualunque sito apra una
    connessione verso 127.0.0.1: senza controllo potrebbe approvare comandi e cambiare le impostazioni. Il browser
    dichiara sempre l'origine; un programma locale senza browser non la manda e passa."""
    try:
        h = urlsplit("//" + (host or ""))
        if h.hostname not in LOCAL_HOSTS:       # nome che punta a 127.0.0.1 (DNS rebinding)
            return False
        if origin is None:
            return True
        o = urlsplit(origin)
        return o.scheme == "http" and o.hostname in LOCAL_HOSTS and (o.port or 80) == (h.port or 80)
    except ValueError:
        return False


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    if not local_origin(ws.headers.get("origin"), ws.headers.get("host")):
        await ws.close(code=1008)
        return
    await ws.accept()
    s = swarm
    s.clients.add(ws)
    mp = await s.models_payload()
    await ws.send_text(json.dumps({
        "type": "init", "cfg": public_cfg(s.cfg), "transcript": s.transcript, "models": mp["models"],
        "providers": mp["providers"], "areas": mp["areas"],
        "state": s.state, "detail": s.detail, "agent": s.current_agent, "loaded_model": s.loaded_model,
        "channel": s.run_channel, "project": s.run_project,
        "bus_agents": [{"name": a["name"], "color": a.get("color"), "area": a["area"], "model": a["model"]}
                       for a in s.brain.agents()],
        "brain": s.brain_structure(), "brain_state": s.view.snapshot(), "projects": await s.projects_payload(),
        "auto": s.auto_payload(), "proposals": s.proposals_payload(), "inter": s.inter_payload(),
        "genome": s.genome_rec, "snapshots": s.snaps.list()[-20:],
        "approvals": [{"id": k, "agent": v["agent"], "command": v["command"], "cwd": v["cwd"], "risk": v.get("risk")}
                      for k, v in s.approvals.items()]}, ensure_ascii=False))
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            t = msg.get("type")
            if t == "message":
                ch = msg.get("channel") or None
                await s.user_message(str(msg.get("text", "")), msg.get("target", "auto"),
                                     channel=ch if isinstance(ch, str) else None, ws=ws,
                                     analysis=msg.get("solo_analisi") is True)
            elif t == "pause":
                s.resume_event.clear()
                await s.set_state(detail="Pausa richiesta (al prossimo passo)")
            elif t == "resume":
                s.resume_event.set()
            elif t == "stop":
                await s.stop_all()
            elif t == "autonomy":
                on = msg.get("on") is True
                await s.set_autonomy(on, "Moderatore")
                await s.notice("Autonomia accesa: a PC libero lo swarm riprende la coda ripristinata e scrive "
                               "proposte. Non avvia compiti nuovi." if on else "Autonomia spenta.", "ok" if on else "info")
            elif t == "auto_approve":
                on = msg.get("on") is True
                await s.set_auto_approve(on, "Moderatore")
                await s.notice("Approvazione automatica accesa: il server approva da solo i test del server e i "
                               "comandi python semplici dentro il workspace (python -m unittest, python script.py) "
                               "e rifiuta gli altri con una nota per l'agente. I blocchi dell'Amigdala restano."
                               if on else "Approvazione automatica spenta: ogni comando torna a chiedere la tua "
                               "approvazione.", "warn" if on else "info")
            elif t == "queue_resume":
                if await s.queue_resume():
                    await s.notice("Coda dei progetti ripresa dal Moderatore.", "ok")
                s.save_state()
                await s.broadcast_projects()
                await s.broadcast_auto(force=True)
            elif t == "inter_send":          # FA-10: il Moderatore conferma un'istruzione dell'Intermediario
                try:
                    edit = msg.get("text")
                    await s.inter_send(str(msg.get("id", "")), edit if isinstance(edit, str) else None)
                except intermediary.InstructionError as e:
                    await s.busy(ws, "", None, f"Istruzione non inviata: {e}")
            elif t == "inter_drop":
                try:
                    await s.inter_drop(str(msg.get("id", "")))
                except intermediary.InstructionError as e:
                    await s.busy(ws, "", None, f"Istruzione non scartata: {e}")
            elif t == "inter_direct":
                await s.inter_set_direct(msg.get("on") is True)
            elif t == "proposals":
                await ws.send_text(json.dumps(s.proposals_payload(), ensure_ascii=False))
            elif t == "propose":
                if not s.bus_engine or s.pro_area() is None:
                    await s.busy(ws, "", None, "La Rete di default non e' configurata in brain.json.")
                elif s.run_task or s.queue_task:
                    await s.busy(ws, "", None, "Lo swarm sta lavorando: le proposte si scrivono a swarm fermo.")
                else:
                    s.start_cycle("moderatore")
                    await s.broadcast_proposals()
            elif t == "proposal_decide":
                try:
                    rec = await s.decide_proposal(str(msg.get("id", "")), str(msg.get("action", "")),
                                                  str(msg.get("note", "")), msg.get("edit"), msg.get("queue") is True)
                    if rec["stato"] == "rifiutata":
                        await s.notice(f"Proposta {rec['id']} rifiutata.", "info")
                    elif rec.get("project"):
                        await s.notice(f"Proposta {rec['id']} approvata: progetto {rec['project']} creato nella "
                                       "cartella condivisa" + (" e messo in coda." if msg.get("queue") is True
                                                               else ". Parte quando lo metti in coda."), "ok")
                    else:
                        await s.notice(f"Proposta {rec['id']} approvata e registrata. E' una modifica allo swarm: "
                                       "nessun agente la applica, va fatta e misurata fuori dallo swarm.", "ok")
                except (proactive.ProposalError, projects.ProjectError, OSError) as e:
                    await s.busy(ws, "", None, f"Decisione non registrata: {e}")
                await s.broadcast_proposals()
                await s.broadcast_projects()
            elif t == "projects":
                await ws.send_text(json.dumps(await s.projects_payload(), ensure_ascii=False))
            elif t == "project_new":
                try:
                    p = await asyncio.to_thread(projects.create, Path(s.cfg["workspace"]),
                                                str(msg.get("name", "")), str(msg.get("brief", "")))
                    await s.notice(f"Progetto {p.name} creato nella cartella condivisa.", "ok")
                except (projects.ProjectError, OSError) as e:
                    await s.busy(ws, "", None, f"Progetto non creato: {e}")
                await s.broadcast_projects()
            elif t == "queue_add":
                names = msg.get("names") if isinstance(msg.get("names"), list) else []
                if not s.bus_engine:
                    await s.busy(ws, "", None, "La coda dei progetti funziona con il motore per aree (bus).")
                else:
                    added, skipped = await s.queue_add(names[:50])
                    if added:
                        await s.notice(f"{added} progetti messi in coda: lo swarm li affronta uno alla volta.", "ok")
                    if skipped:
                        await s.busy(ws, "", None, "Non messi in coda: " + "; ".join(skipped))
                await s.broadcast_projects()
            elif t == "stage_unblock":       # FA-06: il Moderatore riapre una tappa bloccata
                if s.stages.unblock(str(msg.get("project") or ""), str(msg.get("id") or "")):
                    await s.notice(f"Tappa {msg.get('id')} di {msg.get('project')} riaperta dal Moderatore.", "ok")
                await s.broadcast_projects()
            elif t == "collaudo_reset":      # FA-16: il Moderatore fa riprovare il Collaudatore su una tappa
                if s.collaudo.reset(str(msg.get("project") or ""), str(msg.get("id") or "")):
                    await s.notice(f"Tappa {msg.get('id')} di {msg.get('project')}: il Collaudatore puo' riprovare a "
                                   f"scrivere il criterio di accettazione (al prossimo invio del progetto).", "ok")
                await s.broadcast_projects()
            elif t == "queue_clear":
                s.queue.clear()
                s.queue_hold = False
                s.save_state()
                await s.broadcast_projects()
                await s.broadcast_auto(force=True)
            elif t == "approve":
                ap = s.approvals.get(msg.get("id"))
                if ap and not ap["future"].done():
                    ap["future"].set_result((bool(msg.get("ok")), msg.get("note", "")))
            elif t == "unload":
                await s.unload()
                await s.set_state()  # la pagina mostra il modello in memoria: va avvisata che non c'e' piu'
                await s.notice("Modelli scaricati dalla memoria.", "ok")
            elif t == "snapshots":
                await ws.send_text(json.dumps({"type": "snapshots", "items": s.snaps.list()[-20:]}, ensure_ascii=False))
            elif t == "restore":
                if s.run_task:
                    await s.notice("Ferma lo swarm prima di ripristinare un'istantanea.", "warn")
                else:
                    try:
                        d = await asyncio.to_thread(s.snaps.restore, str(msg.get("id", "")))
                        s.events.emit("restore", None, id=msg.get("id"), **{k: len(v) for k, v in d.items()
                                                                           if isinstance(v, list)})
                        await s.notice(f"Workspace riportato all'istantanea {msg.get('id')}: "
                                       f"{len(d['modificati'])} file riportati indietro, {len(d['cancellati'])} "
                                       f"ricreati, {len(d['nuovi'])} rimossi. Per annullare: istantanea "
                                       f"{d['istantanea_di_sicurezza']}.", "ok")
                    except (SnapshotError, OSError) as e:
                        await s.notice(f"Ripristino non riuscito: {e}", "error")
                    await s.broadcast({"type": "snapshots", "items": s.snaps.list()[-20:]})
            elif t == "new_session":
                if s.queue or s.queue_task:
                    # una nuova sessione a coda attiva confonderebbe esiti e trascrizione: prima Stop
                    await s.busy(ws, "", None, "C'e' una coda di progetti attiva: premi Stop prima di aprire "
                                 "una nuova sessione.")
                    continue
                await s.stop()
                s.inter_todo = False
                if s.inter_task is not None and not s.inter_task.done():
                    s.inter_task.cancel()
                for it in list(s.inter.pending()):     # le schede stavano nella chat che si chiude
                    s.inter.close(it["id"], intermediary.DROPPED, "scartata: aperta una nuova sessione")
                s.transcript.clear()
                s.session_file = s._new_session_file()
                s.save_state()
                s._new_brain()
                await s.broadcast({"type": "reset", "brain": s.brain_structure(), "brain_state": s.view.snapshot(),
                                   "genome": s.genome_rec})
                await s.broadcast_inter()
                if s.genome_error:
                    await s.notice("Genoma non valido: brain.json di adesso NON e' stato caricato e resta il cervello "
                                   "di prima. Errori: " + s.genome_error[:700], "warn")
            elif t == "update_config":
                await s.update_settings(msg.get("cfg", {}))
    except WebSocketDisconnect:
        pass
    finally:
        s.clients.discard(ws)


if __name__ == "__main__":
    # solo localhost: gli agenti possono scrivere su disco, non va esposto in rete
    # sempre 127.0.0.1; porta da config.json ("port", predefinita 8765). Solo dentro un contenitore (FA-15) ascolta
    # sulla sua rete: li' 127.0.0.1 non e' raggiungibile, e verso l'esterno decide `ports` di compose.yml
    host = "0.0.0.0" if os.environ.get("SWARM_CONTENITORE") == "1" else "127.0.0.1"
    uvicorn.run(app, host=host, port=int(load_cfg().get("port", 8765)), log_level="warning")

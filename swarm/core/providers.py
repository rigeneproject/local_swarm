"""Modelli in cloud accanto a quelli locali di Ollama (I-66).

Un modello in cloud si scrive "@<provider>/<nome>", per esempio "@anthropic/claude-opus-5-6". Un nome senza "@" resta
un modello di Ollama. Questo modulo:
- tiene le chiavi API in swarm/.env (fuori dal workspace, ignorato da git, escluso dal pacchetto di release): le
  legge, le scrive e le toglie, e a chi chiede dice solo se una chiave c'e'. Una chiave non torna mai indietro, non
  entra nei registri e viene tolta dai messaggi di errore;
- traduce la conversazione dal formato di Ollama (quello che usa tutto lo swarm) a quello del provider e ritorno,
  strumenti compresi.

Anthropic si chiama con il suo SDK ufficiale; gli altri provider con l'interfaccia "chat completions" che espongono.
Le funzioni sono sincrone e usano solo la libreria standard (piu' l'SDK di Anthropic, importato quando serve): il
server le chiama in un thread, gli strumenti del nodo SIK direttamente. Nessuna dipendenza dal resto dello swarm.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
PREFIX = "@"
MIN_OUT_ANTHROPIC = 16000      # il ragionamento dei modelli Claude conta nel limite di uscita
PROVIDERS: dict[str, dict] = {
    "anthropic": {"nome": "Anthropic", "env": "ANTHROPIC_API_KEY", "tipo": "anthropic",
                  "base": "https://api.anthropic.com",
                  "predefiniti": ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5", "claude-fable-5-2"]},
    "openai": {"nome": "OpenAI", "env": "OPENAI_API_KEY", "tipo": "openai", "base": "https://api.openai.com/v1",
               "limite": "max_completion_tokens"},
    "google": {"nome": "Google Gemini", "env": "GEMINI_API_KEY", "tipo": "openai",
               "base": "https://generativelanguage.googleapis.com/v1beta/openai"},
    "mistral": {"nome": "Mistral", "env": "MISTRAL_API_KEY", "tipo": "openai", "base": "https://api.mistral.ai/v1"},
    "groq": {"nome": "Groq", "env": "GROQ_API_KEY", "tipo": "openai", "base": "https://api.groq.com/openai/v1"},
    "deepseek": {"nome": "DeepSeek", "env": "DEEPSEEK_API_KEY", "tipo": "openai", "base": "https://api.deepseek.com/v1"},
    "openrouter": {"nome": "OpenRouter", "env": "OPENROUTER_API_KEY", "tipo": "openai",
                   "base": "https://openrouter.ai/api/v1"},
}
_NON_CHAT = ("embed", "tts", "whisper", "dall-e", "image", "moderation", "audio", "realtime", "transcri", "rerank",
             "imagen", "veo", "aqa", "guard")
_KEY_OK = re.compile(r"[\x21-\x7e]{8,400}")
_lock = threading.Lock()
_models: dict[str, tuple[float, list[str], str]] = {}      # provider -> (quando, nomi, errore)
_raw: dict[str, list] = {}                                 # id della prima chiamata -> blocchi originali del turno


class ProviderError(RuntimeError):
    pass


# ----------------------------------------------------------------------------------------------- nomi
def split(model) -> tuple[str, str] | None:
    """("anthropic", "claude-opus-5-6") per "@anthropic/claude-opus-5-6"; None per un modello di Ollama."""
    if not isinstance(model, str) or not model.startswith(PREFIX) or "/" not in model:
        return None
    pid, name = model[1:].split("/", 1)
    return (pid, name) if pid in PROVIDERS and name.strip() else None


def is_cloud(model) -> bool:
    return split(model) is not None


def full(pid: str, name: str) -> str:
    return f"{PREFIX}{pid}/{name}"


# ----------------------------------------------------------------------------------------------- chiavi
def _env_lines() -> list[str]:
    try:
        return ENV_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


def _env_name(line: str) -> str | None:
    s = line.strip()
    if not s or s.startswith("#") or "=" not in s:
        return None
    return s.split("=", 1)[0].strip()


def key(pid: str) -> tuple[str, str]:
    """(chiave, origine): l'ambiente del processo vince sul file. ("", "") se non c'e'."""
    env = PROVIDERS[pid]["env"]
    v = os.environ.get(env, "").strip()
    if v:
        return v, "ambiente"
    for line in _env_lines():
        if _env_name(line) == env:
            v = line.split("=", 1)[1].strip().strip('"').strip("'")
            if v:
                return v, "file"
    return "", ""


def set_key(pid: str, value: str | None) -> None:
    """Scrive (o toglie, con None o testo vuoto) la chiave di un provider in swarm/.env. Le altre righe del file, la
    chiave del nodo SIK compresa, restano identiche. Scrittura atomica."""
    if pid not in PROVIDERS:
        raise ProviderError("provider sconosciuto")
    value = (value or "").strip()
    if value and not _KEY_OK.fullmatch(value):
        raise ProviderError("chiave non valida: servono da 8 a 400 caratteri senza spazi")
    env = PROVIDERS[pid]["env"]
    with _lock:
        lines = [ln for ln in _env_lines() if _env_name(ln) != env]
        if value:
            lines.append(f"{env}={value}")
        tmp = ENV_FILE.with_name(ENV_FILE.name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))
        os.replace(tmp, ENV_FILE)
        _models.pop(pid, None)


def status() -> list[dict]:
    """Per l'interfaccia: quali provider esistono e se hanno una chiave. Mai la chiave."""
    out = []
    for pid, p in PROVIDERS.items():
        k, src = key(pid)
        cached = _models.get(pid)
        out.append({"id": pid, "nome": p["nome"], "variabile": p["env"], "chiave": bool(k), "origine": src,
                    "modelli": len(cached[1]) if cached and k else 0, "errore": cached[2] if cached and k else ""})
    return out


def _clean(text: str, k: str) -> str:
    text = str(text)
    if k:
        text = text.replace(k, "<chiave>")
    return text[:400]


# ----------------------------------------------------------------------------------------------- elenco modelli
def _http(url: str, k: str, body: dict | None = None, timeout: float = 30) -> dict:
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode("utf-8"),
                                 headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"},
                                 method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ProviderError(f"HTTP {e.code}: {_clean(e.read().decode('utf-8', 'replace'), k)}") from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        raise ProviderError(f"non raggiungibile: {_clean(e, k)}") from None


def _anthropic_client(k: str, timeout: float):
    try:
        import anthropic
    except ImportError:
        raise ProviderError("manca la libreria di Anthropic: installala con  pip install anthropic") from None
    # indirizzo esplicito: una variabile ANTHROPIC_BASE_URL nell'ambiente non deve deviare le chiamate dello swarm
    return anthropic, anthropic.Anthropic(api_key=k, base_url=PROVIDERS["anthropic"]["base"], timeout=timeout,
                                          max_retries=2)


def _anthropic_error(anthropic, e: Exception, k: str) -> ProviderError:
    if isinstance(e, anthropic.AuthenticationError):
        return ProviderError("Anthropic: chiave non valida o scaduta")
    if isinstance(e, anthropic.PermissionDeniedError):
        return ProviderError("Anthropic: la chiave non ha il permesso per questa richiesta")
    if isinstance(e, anthropic.NotFoundError):
        return ProviderError("Anthropic: modello non trovato")
    if isinstance(e, anthropic.RateLimitError):
        return ProviderError("Anthropic: limite di richieste raggiunto, riprova tra poco")
    if isinstance(e, anthropic.APIStatusError):
        return ProviderError(f"Anthropic HTTP {e.status_code}: {_clean(e.message, k)}")
    if isinstance(e, anthropic.APIConnectionError):
        return ProviderError("Anthropic non raggiungibile: controlla la connessione")
    return ProviderError(f"Anthropic: {_clean(e, k)}")


def models(pid: str, ttl: float = 600) -> tuple[list[str], str]:
    """(nomi dei modelli del provider, errore). Senza chiave: elenco vuoto. L'elenco si chiede al provider e si tiene
    per dieci minuti; se la richiesta fallisce restano i nomi predefiniti, se ci sono."""
    p = PROVIDERS[pid]
    k, _ = key(pid)
    if not k:
        return [], ""
    cached = _models.get(pid)
    if cached and time.time() - cached[0] < ttl:
        return cached[1], cached[2]
    names, err = [], ""
    try:
        if p["tipo"] == "anthropic":
            anthropic, client = _anthropic_client(k, 30)
            try:
                names = [m.id for m in client.models.list(limit=100)]
            except anthropic.APIError as e:
                raise _anthropic_error(anthropic, e, k) from None
        else:
            data = _http(p["base"].rstrip("/") + "/models", k).get("data") or []
            names = [str(m.get("id", "")).removeprefix("models/") for m in data if isinstance(m, dict)]
            names = [n for n in names if n and not any(x in n.lower() for x in _NON_CHAT)]
    except ProviderError as e:
        err = str(e)
    names = sorted(set(names)) or list(p.get("predefiniti", []))
    _models[pid] = (time.time(), names, err)
    return names, err


def all_models() -> list[str]:
    """Tutti i modelli in cloud utilizzabili adesso (provider con una chiave), con il nome completo."""
    out = []
    for pid in PROVIDERS:
        out += [full(pid, n) for n in models(pid)[0]]
    return out


# ----------------------------------------------------------------------------------------------- conversazione
def _normalize(messages: list[dict]) -> list[dict]:
    """Dal formato di Ollama a uno intermedio in cui ogni chiamata a uno strumento ha un identificativo e ogni
    risultato dice a quale chiamata risponde. Ollama li abbina per posizione: qui si fa lo stesso. Una chiamata
    rimasta senza risultato ne riceve uno segnaposto (i provider in cloud rifiutano la conversazione altrimenti)."""
    out, pending, n = [], [], 0

    def flush():
        for cid in pending:
            out.append({"role": "tool", "id": cid, "content": "(non eseguita)"})
        pending.clear()

    for m in messages:
        role, text = m.get("role"), m.get("content")
        text = text if isinstance(text, str) else ("" if text is None else json.dumps(text, ensure_ascii=False))
        if role == "tool":
            if pending:
                out.append({"role": "tool", "id": pending.pop(0), "content": text or "(vuoto)"})
            else:
                out.append({"role": "user", "content": f"[risultato di {m.get('tool_name') or 'uno strumento'}]: {text}"})
            continue
        flush()
        if role == "assistant" and m.get("tool_calls"):
            calls = []
            for c in m["tool_calls"]:
                f = c.get("function") or {}
                args = f.get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                calls.append({"id": c.get("id") or f"call_{n}", "name": str(f.get("name") or "strumento"),
                              "args": args if isinstance(args, dict) else {}})
                n += 1
            pending.extend(c["id"] for c in calls)
            out.append({"role": "assistant", "content": text, "calls": calls})
        elif role in ("system", "user", "assistant"):
            out.append({"role": role, "content": text})
    flush()
    return out


def _to_anthropic(messages: list[dict]) -> tuple[str, list[dict]]:
    system, out = [], []

    def add(role: str, blocks: list[dict]):
        if not blocks:
            return
        if out and out[-1]["role"] == role:
            out[-1]["content"] += blocks
        else:
            out.append({"role": role, "content": list(blocks)})

    for m in _normalize(messages):
        text = m["content"]
        if m["role"] == "system":
            if text.strip():
                system.append(text)
        elif m["role"] == "tool":
            add("user", [{"type": "tool_result", "tool_use_id": m["id"], "content": text}])
        elif m.get("calls"):
            raw = _raw.get(m["calls"][0]["id"])     # stesso turno: i blocchi tornano com'erano, ragionamento compreso
            add("assistant", raw or ([{"type": "text", "text": text}] if text.strip() else [])
                + [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["args"]} for c in m["calls"]])
        elif text.strip():
            add(m["role"], [{"type": "text", "text": text}])
    if not out or out[0]["role"] != "user":
        out.insert(0, {"role": "user", "content": [{"type": "text", "text": "(inizio della conversazione)"}]})
    if out[-1]["role"] == "assistant":             # questi modelli non accettano una risposta gia' iniziata
        out.append({"role": "user", "content": [{"type": "text", "text": "Continua."}]})
    return "\n\n".join(system), out


def _to_openai(messages: list[dict]) -> list[dict]:
    out = []
    for m in _normalize(messages):
        if m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": m["id"], "content": m["content"]})
        elif m.get("calls"):
            out.append({"role": "assistant", "content": m["content"] or None, "tool_calls": [
                {"id": c["id"], "type": "function",
                 "function": {"name": c["name"], "arguments": json.dumps(c["args"], ensure_ascii=False)}}
                for c in m["calls"]]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def _result(content: str, calls: list[dict], prompt: int, gen: int, reason: str | None) -> dict:
    return {"content": content, "calls": calls,
            "stats": {"prompt_tokens": int(prompt or 0), "gen_tokens": int(gen or 0), "done_reason": reason}}


def _chat_anthropic(name: str, k: str, messages, tools, num_predict: int, json_mode: bool, timeout: float) -> dict:
    anthropic, client = _anthropic_client(k, timeout)
    system, msgs = _to_anthropic(messages)
    if json_mode:
        system = (system + "\n\n" if system else "") + "Rispondi solo con un oggetto JSON valido, senza altro testo."
    kw = {"model": name, "max_tokens": max(int(num_predict), MIN_OUT_ANTHROPIC), "messages": msgs}
    if system:
        kw["system"] = system
    if tools:
        kw["tools"] = [{"name": t["function"]["name"], "description": t["function"].get("description", ""),
                        "input_schema": t["function"].get("parameters") or {"type": "object", "properties": {}}}
                       for t in tools]
    try:
        r = client.messages.create(**kw)
    except anthropic.APIError as e:
        raise _anthropic_error(anthropic, e, k) from None
    text, calls = [], []
    for b in r.content:
        if b.type == "text":
            text.append(b.text)
        elif b.type == "tool_use":
            calls.append({"id": b.id, "function": {"name": b.name, "arguments": dict(b.input or {})}})
    reason = r.stop_reason
    if reason == "refusal":
        text.append("(il modello ha rifiutato la richiesta)")
    if reason != "tool_use":          # le chiamate valgono solo se il modello si e' fermato per usarle
        calls = []
    if calls:
        with _lock:
            if len(_raw) > 400:
                for old in list(_raw)[:200]:
                    _raw.pop(old, None)
            _raw[calls[0]["id"]] = [b.model_dump(mode="json", exclude_none=True) for b in r.content]
    return _result("".join(text), calls, r.usage.input_tokens, r.usage.output_tokens,
                   "length" if reason == "max_tokens" else reason)


def _chat_openai(pid: str, name: str, k: str, messages, tools, num_predict: int, temperature, json_mode: bool,
                 timeout: float) -> dict:
    p = PROVIDERS[pid]
    limit = p.get("limite", "max_tokens")
    body = {"model": name, "messages": _to_openai(messages), limit: int(num_predict)}
    if temperature is not None:
        body["temperature"] = temperature
    if tools:
        body["tools"] = tools
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    url = p["base"].rstrip("/") + "/chat/completions"
    for _ in range(3):
        try:
            data = _http(url, k, body, timeout)
            break
        except ProviderError as e:        # alcuni modelli rifiutano la temperatura o il nome del limite di uscita
            msg = str(e)
            if msg.startswith("HTTP 400") and "temperature" in msg and "temperature" in body:
                body.pop("temperature")
            elif msg.startswith("HTTP 400") and limit in msg and limit in body:
                body.pop(limit)
                limit = "max_tokens" if limit == "max_completion_tokens" else "max_completion_tokens"
                body[limit] = int(num_predict)
            else:
                raise ProviderError(f"{p['nome']} {msg}") from None
    else:
        raise ProviderError(f"{p['nome']}: richiesta rifiutata")
    try:
        ch = data["choices"][0]
        m = ch.get("message") or {}
    except (KeyError, IndexError, TypeError):
        raise ProviderError(f"{p['nome']}: risposta senza contenuto") from None
    calls = []
    for c in m.get("tool_calls") or []:
        f = c.get("function") or {}
        try:
            args = json.loads(f.get("arguments") or "{}")
        except ValueError:
            args = {}
        calls.append({"id": c.get("id") or f"call_{len(calls)}",
                      "function": {"name": f.get("name", "?"), "arguments": args if isinstance(args, dict) else {}}})
    u = data.get("usage") or {}
    return _result(m.get("content") or "", calls, u.get("prompt_tokens"), u.get("completion_tokens"),
                   ch.get("finish_reason"))


def chat(model: str, messages: list[dict], tools: list[dict] | None = None, num_predict: int = 4096,
         temperature: float | None = None, json_mode: bool = False, timeout: float = 600) -> dict:
    """Una chiamata a un modello in cloud. Messaggi e strumenti nel formato di Ollama; ritorna
    {"content", "calls" (come i tool_calls di Ollama, con in piu' "id"), "stats"}. ProviderError se non riesce."""
    sp = split(model)
    if sp is None:
        raise ProviderError(f"'{model}' non e' un modello in cloud")
    pid, name = sp
    k, _ = key(pid)
    if not k:
        raise ProviderError(f"manca la chiave API di {PROVIDERS[pid]['nome']}: inseriscila in Impostazioni")
    if PROVIDERS[pid]["tipo"] == "anthropic":
        return _chat_anthropic(name, k, messages, tools, num_predict, json_mode, timeout)
    return _chat_openai(pid, name, k, messages, tools, num_predict, temperature, json_mode, timeout)

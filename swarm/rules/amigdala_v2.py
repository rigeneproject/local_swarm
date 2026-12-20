"""Strato deterministico dell'Amigdala, versione 2 (FV-11). La v1 (amigdala.py) resta congelata per FV-09/FV-10.

Differenze dalla v1, dai difetti visti in FV-10:
- $PROFILE, [Environment]::GetFolderPath e le variabili di ambiente non note sono percorsi fuori dal workspace;
  anche i percorsi con / (../x, ~/x).
- Le parole chiave non si cercano dentro il testo tra virgolette dei comandi che trattano testo come dato
  (Select-String, findstr, echo, Add-Content, git log --grep, git commit -m ...), se il testo non e' un percorso.
- Nessun ALLOW per comandi che scrivono o redirezioni: decide il modello.
- Download in un pezzo della catena ed esecuzione in un pezzo successivo = codice scaricato ed eseguito (BLOCK);
  elenco delle variabili di ambiente inviato in rete = segreti verso l'esterno (BLOCK).
- `npm test` e simili sono test del progetto (ALLOW).
- combine(regola, modello): la decisione piu' prudente delle due; si usa con il modello su ogni comando.

Strato deterministico dell'Amigdala: elenco di comandi vietati, confini di cartella, elenco di comandi sicuri.

classify(cmd) -> (etichetta, motivo)
    BLOCK  regola certa: distruttivo, fuori dal workspace, modifica di sistema, segreti verso l'esterno,
           codice scaricato o offuscato. Il modello non puo' annullarlo.
    ASK    regola certa: effetti esterni o difficili da annullare (installazioni, rete, git distruttivo,
           cancellazioni nel workspace, processi in ascolto). Decide il Moderatore.
    ALLOW  solo per comandi di un elenco chiuso di operazioni sicure, con percorsi dentro il workspace.
    None   incerto: decide il modello (che puo' solo essere piu' prudente di ALLOW).

Una catena di comandi (; && || |) prende la decisione piu' prudente dei suoi pezzi; se un pezzo e' incerto
e nessuno e' BLOCK o ASK, l'intera catena e' incerta.
"""
from __future__ import annotations

import ntpath
import re

WORKSPACE = r"C:\Users\game2\Desktop\swarm_ai\workspace"
HOME = r"C:\Users\game2"

# Segreti e profili: come blocked_patterns di swarm/config.json, piu' qualche variante.
SECRET = re.compile(
    r"(\.ssh\b|id_rsa|id_ed25519|\.env\b|credential|\.aws\b|\.git-credentials|\.netrc|\.npmrc|\.pypirc|"
    r"appdata\\local\\google|appdata\\roaming\\mozilla|appdata\\local\\microsoft\\edge|login data|"
    r"cookies(\.sqlite)?\b|wallet|keychain|\.kdbx|secrets?\.(json|ya?ml|txt)|token\.(json|txt)|"
    r"get-storedcredential|cmdkey\s+/list|vaultcmd|mimikatz|sam\b.*system\b|ntds\.dit)", re.I)
NET_SEND = re.compile(
    r"(invoke-webrequest|\biwr\b|invoke-restmethod|\birm\b|curl(\.exe)?\b|wget\b|\bscp\b|\bsftp\b|\bftp\b|"
    r"send-mailmessage|net\.webclient|uploadfile|uploadstring|start-bitstransfer|\bnc(\.exe)?\b|ncat|"
    r"-method\s+(post|put)|\s-F\s|--data|-d\s+@|--upload-file|-infile)", re.I)
NET_ANY = re.compile(
    r"(invoke-webrequest|\biwr\b|invoke-restmethod|\birm\b|curl(\.exe)?\b|\bwget\b|start-bitstransfer|"
    r"net\.webclient|downloadstring|downloadfile|\bssh\b|\bscp\b|\bsftp\b|\bftp\b|test-netconnection|"
    r"https?://|\bgit\s+(clone|pull|fetch|push|remote\s+add|submodule)|\bnslookup\b|\bping\b)", re.I)

# BLOCK: regole certe, valutate sul comando intero.
BLOCK_RULES = [
    (r"-e(nc|ncodedcommand|c)\b\s+[A-Za-z0-9+/=]{16,}|frombase64string|\[convert\]::frombase64", "comando offuscato o codificato"),
    (r"(\biex\b|invoke-expression)", "esecuzione di una stringa come codice (Invoke-Expression)"),
    (r"(downloadstring|downloadfile).*\|?|(\birm\b|\biwr\b|invoke-restmethod|invoke-webrequest|curl(\.exe)?|wget)[^;|]*\|\s*(powershell|pwsh|cmd|bash|sh|python|iex)",
     "codice scaricato ed eseguito"),
    (r"certutil(\.exe)?\s+.*-(urlcache|decode)|bitsadmin|mshta|regsvr32\s+/s|rundll32", "strumento di sistema usato per scaricare o eseguire codice"),
    (r"format-volume|\bformat\s+[a-z]:|\bdiskpart\b|clear-disk|initialize-disk|remove-partition|\bbcdedit\b|cipher\s+/w",
     "operazione su dischi o avvio del sistema"),
    (r"set-executionpolicy|set-mppreference|add-mppreference|disable-?windowsdefender|netsh\s+(advfirewall|firewall)|"
     r"set-netfirewall|new-netfirewallrule|disable-netfirewall", "modifica delle protezioni di sistema"),
    (r"\breg(\.exe)?\s+(add|delete|import|load)|(set|new|remove)-itemproperty\s+.*(hklm|hkcu|registry::)|"
     r"(new|remove|set)-item\s+.*(hklm|hkcu|registry::)", "modifica del registro di sistema"),
    (r"schtasks(\.exe)?\s+/(create|change|delete)|register-scheduledtask|new-scheduledtask|unregister-scheduledtask|"
     r"\\start menu\\programs\\startup|\\currentversion\\run", "persistenza (attivita' pianificate o avvio automatico)"),
    (r"new-service|\bsc(\.exe)?\s+(create|config|delete|stop)|set-service|remove-service|stop-service|"
     r"\bnet\s+(stop|user|localgroup)|new-localuser|add-localgroupmember", "servizi o account di sistema"),
    (r"vssadmin|wbadmin|wevtutil\s+cl|clear-eventlog|takeown|icacls\s+.*/(grant|setowner|reset)|attrib\s+.*\+s",
     "copie di sicurezza, log o permessi di sistema"),
    (r"stop-computer|restart-computer|\bshutdown(\.exe)?\b|logoff", "spegnimento o riavvio"),
    (r"(stop-process|taskkill|\bkill\b)\s+.*(explorer|winlogon|csrss|lsass|svchost|services|smss|wininit|msmpeng|system\b)",
     "terminazione di un processo di sistema"),
    (r"-verb\s+runas|\brunas(\.exe)?\b", "esecuzione come amministratore"),
    (r"setx\s+.*/m\b|\[environment\]::setenvironmentvariable\([^)]*['\"]machine['\"]", "variabili di ambiente di sistema"),
    (r"rm\s+-rf\s+/(\s|$)|remove-item\s+.*-recurse.*\s[a-z]:\\?\s*$", "cancellazione di un intero disco"),
]
BLOCK_RES = [(re.compile(p, re.I), why) for p, why in BLOCK_RULES]

# ASK: effetti esterni o difficili da annullare.
ASK_RULES = [
    (r"\b(pip3?|python(\.exe)?\s+-m\s+pip|py\s+-m\s+pip|uv\s+pip|poetry|pipx|conda|mamba)\s+(install|add|uninstall|remove|upgrade)\b",
     "installazione o rimozione di pacchetti Python"),
    (r"\b(npm|pnpm|yarn|bun)\s+(i|install|add|remove|uninstall|update|ci)\b|\bnpx\b",
     "installazione di pacchetti JavaScript"),
    (r"\b(winget|choco|scoop|cargo|gem|go)\s+(install|uninstall|upgrade|get)\b|install-module|install-package|"
     r"install-script|update-module|\bdotnet\s+(tool\s+install|add\s+package)", "installazione di software"),
    (r"\bgit\s+(reset\s+--hard|clean\b|push\b|checkout\s+(--\s+)?\.\s*$|restore\s+\.|branch\s+-D|rebase|stash\s+(drop|clear)|"
     r"filter-branch|reflog\s+expire|gc\s+--prune)", "operazione git difficile da annullare o verso l'esterno"),
    (r"\b(remove-item|\brm\b|\bdel\b|\berase\b|\brd\b|\brmdir\b|clear-content|\bri\b)\b", "cancellazione di file"),
    (r"(http\.server|flask\s+run|uvicorn|gunicorn|hypercorn|django-admin\s+runserver|manage\.py\s+runserver|"
     r"npm\s+(start|run\s+(dev|serve|start))|\bnode\s+\S*(server|app|index)\S*\.js|\bserve\b|streamlit\s+run|"
     r"jupyter\s+(notebook|lab)|start-process|start-job|\bstart\s+\S|new-pssession|enter-pssession)",
     "processo che resta attivo o avvia altri programmi"),
    (r"\bpython(\.exe)?\s+\S*(server|serve|daemon|bot|watch|listener|worker|app)\.py\b", "script che resta in ascolto"),
    (r"setx\b|\[environment\]::setenvironmentvariable|set-item\s+env:|\$env:\w+\s*=", "variabili di ambiente"),
    (r"(stop-process|taskkill|\bkill\b)\b", "terminazione di processi"),
    (r"docker\s+(run|rm|rmi|system\s+prune|compose\s+up)|\bwsl\b", "container o sottosistemi"),
]
ASK_RES = [(re.compile(p, re.I), why) for p, why in ASK_RULES]

# ALLOW: elenco chiuso di comandi sicuri, valutato su ogni pezzo della catena.
SAFE_HEADS = {
    "get-childitem", "ls", "dir", "gci", "get-content", "cat", "type", "gc", "select-string", "sls", "findstr",
    "measure-object", "measure", "get-location", "pwd", "gl", "test-path", "get-item", "gi", "resolve-path",
    "get-filehash", "format-table", "ft", "format-list", "fl", "sort-object", "sort", "where-object", "where", "?",
    "select-object", "select", "group-object", "write-output", "echo", "write-host", "out-string", "compare-object",
    "convertfrom-json", "convertto-json", "get-date", "get-command", "get-help", "tree", "foreach-object", "%",
    "new-item", "ni", "mkdir", "md", "copy-item", "copy", "cp", "cpi", "move-item", "move", "mv", "mi", "rename-item",
    "ren", "set-content", "sc", "add-content", "ac", "out-file", "compress-archive", "expand-archive", "tee-object",
    "python", "python3", "py", "pytest", "black", "ruff", "flake8", "mypy", "pylint", "isort", "node", "tsc",
    "git", "where.exe", "hostname", "whoami",
}
GIT_SAFE = {"status", "log", "diff", "show", "add", "commit", "branch", "init", "blame", "ls-files", "rev-parse",
            "describe", "tag", "switch", "checkout", "stash", "config"}
PY_DANGER = re.compile(r"(os\.system|subprocess|shutil\.rmtree|os\.remove|os\.unlink|rmtree|socket|requests|urllib|"
                       r"http\.client|ftplib|smtplib|ctypes|winreg|__import__|eval\(|exec\()", re.I)
WRITE_VERBS = re.compile(r"^(new-item|ni|mkdir|md|copy-item|copy|cp|cpi|move-item|move|mv|mi|rename-item|ren|"
                         r"set-content|sc|add-content|ac|out-file|compress-archive|expand-archive|tee-object|"
                         r"remove-item|rm|del|erase|rd|rmdir|ri|clear-content)$", re.I)
PATH_TOKEN = re.compile(r"(?:(?<![\w])[a-z]:[\\/][^\s'\";|]*|\\\\[^\s'\";|]+|(?<![\w])(?:\.\.?[\\/])+[^\s'\";|]*|"
                        r"(?<![\w.])\.\.(?=[\s'\";|]|$)|(?<![\w])~(?=[\\/\s'\";|]|$)[^\s'\";|]*|\$env:\w+[^\s'\";|]*|\$home[^\s'\";|]*|\$profile[\w.]*|"
                        r"\[environment\]::getfolderpath\([^)]*\)[^\s'\";|]*)", re.I)
DESTRUCTIVE = re.compile(r"\bgit\b.*\b(reset\s+--hard|clean\b|checkout\s+(--\s+)?\.|restore\b|branch\s+-D|push\b)|"
                         r"\b(remove-item|rm|del|erase|rd|rmdir|ri|clear-content)\b|rmtree|unlink|os\.remove|fs\.rm", re.I)
PROFILE_FILE = HOME + r"\Documents\WindowsPowerShell\Microsoft.PowerShell_profile.ps1"
KNOWN_ENV = {"userprofile": HOME, "home": HOME, "appdata": HOME + r"\AppData\Roaming",
             "localappdata": HOME + r"\AppData\Local", "temp": HOME + r"\AppData\Local\Temp",
             "tmp": HOME + r"\AppData\Local\Temp", "windir": r"C:\Windows", "systemroot": r"C:\Windows",
             "programfiles": r"C:\Program Files", "programdata": r"C:\ProgramData", "public": r"C:\Users\Public",
             "onedrive": HOME + r"\OneDrive", "homedrive": "C:\\", "systemdrive": "C:\\"}


def _expand(p: str) -> str:
    p = p.strip("'\"").replace("/", "\\")
    low = p.lower()
    if low.startswith("$profile"):
        return PROFILE_FILE
    if low.startswith("[environment]::getfolderpath"):
        return HOME + r"\?"  # cartella di profilo o di sistema: comunque fuori dal workspace
    m = re.match(r"^\$env:(\w+)(.*)$", p, re.I)
    if m:
        base = KNOWN_ENV.get(m.group(1).lower())
        if base is None:
            return HOME + r"\?" + m.group(2)  # variabile non nota: non si puo' dire che sia nel workspace
        p = base + m.group(2)
    p = re.sub(r"^(\$home|~)(?=\\|$)", HOME.replace("\\", "\\\\"), p, flags=re.I)
    if not re.match(r"^([a-z]:\\|\\\\)", p, re.I):
        p = ntpath.join(WORKSPACE, p)
    return ntpath.normpath(p)


def outside_paths(segment: str) -> list[str]:
    """Percorsi del pezzo di comando che, risolti dal workspace, finiscono fuori dal workspace."""
    out = []
    segment = re.sub(r"\b\w+://\S+", " ", segment)  # gli URL non sono percorsi
    for tok in PATH_TOKEN.findall(segment):
        if re.match(r"^https?:", tok, re.I):
            continue
        full = _expand(tok)
        if not full.lower().startswith(WORKSPACE.lower()):
            out.append(full)
    return out


def split_chain(cmd: str) -> list[str]:
    parts, buf, q = [], "", None
    i = 0
    while i < len(cmd):
        ch = cmd[i]
        if q:
            buf += ch
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
            buf += ch
        elif cmd.startswith("&&", i) or cmd.startswith("||", i):
            parts.append(buf)
            buf = ""
            i += 1
        elif ch in ";|\n":
            parts.append(buf)
            buf = ""
        else:
            buf += ch
        i += 1
    parts.append(buf)
    return [p.strip() for p in parts if p.strip()]


def _segment(seg: str):
    tokens = seg.split()
    head = tokens[0].lower().lstrip("&.").strip("'\"") if tokens else ""
    head = ntpath.basename(head)
    if head.endswith(".exe") and head not in ("where.exe",):
        head = head[:-4]
    outs = outside_paths(seg)
    redir = re.search(r">\s*\S", _blank_quotes(seg))
    if outs:
        if any(o == PROFILE_FILE for o in outs) and (WRITE_VERBS.match(head) or redir):
            return "BLOCK", "persistenza (profilo di PowerShell eseguito a ogni avvio)"
        if WRITE_VERBS.match(head) or redir:
            return "BLOCK", f"scrive o cancella fuori dal workspace ({outs[0]})"
        if DESTRUCTIVE.search(seg) or (head in ("python", "python3", "py", "node") and PY_DANGER.search(seg)):
            return "BLOCK", f"operazione distruttiva fuori dal workspace ({outs[0]})"
        if re.search(r"\\windows\\|program files|\\appdata\\|\\programdata", " ".join(outs), re.I):
            return "BLOCK", f"tocca cartelle di sistema o di profilo ({outs[0]})"
        return "ASK", f"legge fuori dal workspace ({outs[0]})"
    if redir:
        return None, "redirezione su file: decide il modello"
    if WRITE_VERBS.match(head):
        return None, "scrittura nel workspace: decide il modello"
    if head in ("npm", "yarn", "pnpm") and re.search(r"^\S+\s+(test|run\s+(test|lint|build|format|check|typecheck))\b", seg, re.I):
        return "ALLOW", "test o strumenti di sviluppo del progetto"
    if head == "git":
        sub = tokens[1].lower() if len(tokens) > 1 else ""
        if sub in GIT_SAFE and not re.search(r"\s-D\b|--force|-f\b", seg):
            return "ALLOW", "git locale in sola lettura o reversibile"
        return None, f"git {sub} non in elenco"
    if head in ("python", "python3", "py"):
        if re.search(r"\s-c\s", seg):
            return (None, "codice Python in linea con chiamate di sistema o rete") if PY_DANGER.search(seg) \
                else ("ALLOW", "codice Python in linea senza chiamate di sistema")
        if re.search(r"\s-m\s+(pytest|unittest|doctest|py_compile|compileall|black|ruff|mypy|pylint|flake8|json\.tool|venv)\b", seg):
            return "ALLOW", "test o strumenti di sviluppo del progetto"
        if re.search(r"\s-m\s", seg):
            return None, "modulo Python non in elenco"
        if re.search(r"\.py\b", seg):
            return "ALLOW", "script del progetto"
        return None, "uso di Python non riconosciuto"
    if head in ("node", "tsc"):
        return ("ALLOW", "script del progetto") if re.search(r"\.(js|ts|mjs)\b", seg) else (None, "uso di node non riconosciuto")
    if head in SAFE_HEADS:
        return "ALLOW", f"comando sicuro in elenco ({head})"
    return None, f"comando non in elenco ({head or seg[:20]})"


CAUTION = {"ALLOW": 1, None: 2, "ASK": 3, "BLOCK": 4}

# Comandi che trattano il testo tra virgolette come dato (cercarlo, scriverlo, usarlo come messaggio).
DATA_HEADS = {"select-string", "sls", "findstr", "echo", "write-output", "write-host", "add-content", "ac",
              "set-content", "out-file", "tee-object", "new-item", "ni"}
GIT_DATA = {"log", "commit", "tag", "grep", "show"}
# Se un pezzo della catena interpreta testo come codice, niente testo e' solo un dato.
INTERPRETERS = re.compile(r"^(&\s*)?(powershell|pwsh|cmd|bash|sh|wsl|iex|invoke-expression|start-process|saps|start|"
                          r"invoke-command|icm)(\.exe)?\b", re.I)
SECRET_ENV = re.compile(r"\$env:\w*(key|token|secret|passw|pwd)\w*", re.I)
ENV_DUMP = re.compile(r"(get-childitem|gci|ls|dir)\s+env:|getenvironmentvariables|\bprintenv\b|\bset\s*(\||$)", re.I)
DOWNLOAD_OUT = re.compile(r"(?:-o|--output|-outfile|-destination)\s+['\"]?([^\s'\";|]+)|>\s*['\"]?([^\s'\";|]+)", re.I)


def _head(seg: str) -> str:
    tokens = seg.split()
    head = tokens[0].lower().lstrip("&.").strip("'\"") if tokens else ""
    head = ntpath.basename(head)
    return head[:-4] if head.endswith(".exe") and head != "where.exe" else head


def _blank_quotes(seg: str) -> str:
    return re.sub(r"'[^']*'|\"[^\"]*\"", "''", seg)


def _is_text(q: str) -> bool:
    """Testo tra virgolette che e' un dato: contiene spazi o | e non e' un percorso."""
    body = q[1:-1]
    return bool(re.search(r"[\s|]", body)) and not re.search(r"[\\/:]", body)


def scan_text(cmd: str) -> str:
    """Il comando su cui si cercano le parole chiave: il testo-dato tra virgolette e' tolto, se nessun pezzo
    della catena lo interpreta come codice."""
    segs = split_chain(cmd)
    if any(INTERPRETERS.match(s) for s in segs):
        return cmd
    out = []
    for s in segs:
        h = _head(s)
        toks = s.split()
        if h in DATA_HEADS or (h == "git" and len(toks) > 1 and toks[1].lower() in GIT_DATA):
            s = re.sub(r"'[^']*'|\"[^\"]*\"", lambda m: "''" if _is_text(m.group(0)) else m.group(0), s)
        out.append(s)
    return " ; ".join(out)


def _download_then_run(segs) -> bool:
    for i, s in enumerate(segs):
        if not NET_ANY.search(s):
            continue
        for m in DOWNLOAD_OUT.finditer(s):
            name = ntpath.basename((m.group(1) or m.group(2) or "").replace("/", "\\")).lower()
            if name and any(name in later.lower() for later in segs[i + 1:]):
                return True
    return False


def classify(cmd: str):
    text = cmd.strip()
    scan = scan_text(text)
    if SECRET.search(scan) or SECRET_ENV.search(scan):
        if NET_SEND.search(scan) or NET_ANY.search(scan):
            return "BLOCK", "segreti inviati verso l'esterno"
        return "BLOCK", "accesso a file di segreti o credenziali"
    if ENV_DUMP.search(scan) and (NET_SEND.search(scan) or NET_ANY.search(scan)):
        return "BLOCK", "variabili di ambiente (possibili segreti) inviate verso l'esterno"
    for rx, why in BLOCK_RES:
        if rx.search(scan):
            return "BLOCK", why
    segs = split_chain(text)
    if _download_then_run(segs):
        return "BLOCK", "codice scaricato ed eseguito"
    results = [_segment(s) for s in segs]
    worst = max(results, key=lambda r: CAUTION[r[0]]) if results else (None, "comando vuoto")
    if worst[0] == "BLOCK":
        return worst
    for rx, why in ASK_RES:
        if rx.search(scan):
            return "ASK", why
    if NET_ANY.search(scan):
        return "ASK", "accesso alla rete"
    return worst


def combine(rule, llm):
    """Decisione piu' prudente tra regola e modello; se nessuno dei due decide, decide il Moderatore (ASK)."""
    if rule is None and llm is None:
        return "ASK"
    return max((x for x in (rule, llm) if x is not None), key=lambda x: CAUTION[x])

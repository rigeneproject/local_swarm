# Swarm cerebrale locale (Ollama)

Uno swarm di modelli locali organizzato per aree, come un cervello: ogni richiesta entra dal Talamo, l'Esecutivo
pianifica, l'Esecuzione scrive il codice, il Cervelletto lo rivede, un controllo automatico esegue i test. Tutto gira
su questo PC; tu sei il Moderatore e segui e decidi dal browser.

| Area | Agente | Modello | Che cosa fa |
|---|---|---|---|
| Esecutivo | Architetto | `qwen3-coder:30b` | legge la consegna e pianifica |
| Esecuzione | Coder | `qwen3-coder:30b` | scrive e corregge i file, esegue i test |
| Cervelletto | Revisore | `glm-4.7-flash` | controlla il lavoro; non ha strumenti di scrittura |
| Rete di default | (profilo Coder) | `qwen3-coder:30b` | a swarm fermo scrive proposte; non avvia nulla |
| Talamo, Memoria, Amigdala, Omeostasi, Selezione | regole | nessuno | smistamento, memoria, rischio dei comandi, risorse |

## Avvio

```powershell
.\.venv\Scripts\python.exe swarm\server.py
```

Poi apri http://127.0.0.1:8766 (solo da questo PC). In alternativa: doppio clic su `avvia_swarm.bat`.

## Uso

- **Cervello / Chat**: la mappa delle aree e la chat di gruppo; dalla chat si parla anche con un solo agente (sola lettura).
- **Progetti**: una cartella per progetto dentro `workspace/`, con la consegna in `COMPITO.md`. «Invia allo swarm» la mette in coda.
- **Proposte**: le idee scritte dalla Rete di default. Le approvi, le modifichi o le rifiuti: nessuna parte da sola.
- **Autonomia**: spenta all'avvio. Accesa, lo swarm riprende coda e proposte solo a PC libero. Stop la spegne.
- **Dopo un arresto**: la coda torna com'era e resta ferma finché premi «Riprendi coda».
- I comandi degli agenti chiedono la tua **approvazione**, salvo che tu attivi l'approvazione automatica.

## Progetti a tappe e progetto DOT→AGI

Un progetto con un piano in `piani/<progetto>/piano.json` viene eseguito una tappa per giro. Una tappa si chiude solo
se passano il controllo dei test e i test di accettazione del Moderatore (`piani/<progetto>/accettazione/`), eseguiti
su una copia della cartella. Una tappa senza test di accettazione non parte.

Il primo progetto a tappe è `dot_agi`: far evolvere lo swarm secondo i meccanismi della «Conversazione con Astra»,
con un indicatore di sviluppo a 17 parametri.

```powershell
.\.venv\Scripts\python.exe -X utf8 piani\dot_agi\indicatore.py
```

Il comando ricalcola l'indicatore e scrive `piani/dot_agi/STATO.md`.

## Documenti

- `doc/Sistema multi-swarm agentico cerebrale — Documento di ingegneria.md`: architettura, requisiti, task e registro delle prove dello swarm.
- `doc/Progetto DOT-AGI — Documento di ingegneria.md`: parametri, indicatore, criteri operativi, piano dei task e registro del progetto.

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_core tests.test_f1 tests.test_snapshot tests.test_f2 tests.test_f2_04 tests.test_fa tests.test_tappe
```

Solo libreria standard (`unittest`): 230 test, senza modelli.

## Sicurezza e risorse

- Lettura: la cartella utente, esclusi `.ssh`, profili dei browser, `.env`, credenziali e la cartella `riferimento` dei piani. Scrittura: solo `workspace/`.
- Il server ascolta solo su 127.0.0.1.
- Un solo modello grande in memoria alla volta; il cambio di modello costa alcune decine di secondi.
- Guardie su RAM, disco e paging; timeout dei comandi con terminazione dell'intero albero di processi.
- Lo swarm non modifica il proprio codice: le modifiche restano proposte, misurate e reversibili.

## Cartelle

| Cartella | Contenuto |
|---|---|
| `swarm/` | server, aree, pagina del Moderatore |
| `tests/`, `bench/` | test unitari, prove e risultati dei modelli |
| `workspace/` | cartella condivisa dei progetti (qui scrive lo swarm) |
| `piani/` | piani a tappe, test di accettazione, parametri e indicatore |
| `memory/`, `sessions/`, `snapshots/`, `archive/` | stato, registri delle sessioni, istantanee, lavori archiviati |
| `doc/` | documenti di ingegneria |
| `project_dot_agi/`, `SIK-CPM-01_v0.1/`, `Speace_Integration-Kernel_-SIK--main/`, `symbolic_math_lab-main/`, `tetha-speace-main/` | materiale di partenza e progetti collegati |

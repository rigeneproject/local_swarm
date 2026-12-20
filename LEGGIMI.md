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
- **Autonomia**: spenta finché non la accendi; poi resta com'è anche dopo un riavvio. Accesa, lo swarm riprende coda e proposte solo a PC libero. Stop la spegne.
- **Dopo un arresto**: la coda torna com'era e resta ferma finché premi «Riprendi coda».
- I comandi degli agenti chiedono la tua **approvazione**. Il tasto in alto «✋ Approvazione manuale / ⚡ Approvazione automatica» accende o spegne l'approvazione automatica (resta salvata in `swarm/config.json`):
  - accesa, il server approva da solo i controlli dei test e un solo comando python dentro il workspace (`python -m unittest`, `pytest`, `doctest`, `py_compile` oppure `python script.py`), anche con `cd <cartella>;` davanti;
  - tutto il resto è rifiutato con una nota per l'agente, senza aspettarti: niente `python -c`, niente `pip`, niente concatenazioni o redirezioni, niente script o cartelle fuori dal workspace;
  - un BLOCK dell'Amigdala non passa mai. Ogni decisione compare nella scheda Attività; i rifiuti anche nella chat;
  - uno script python approvato esegue comunque codice scritto dai modelli: la regola è in `swarm/core/approval.py`.
- **Chiusura di un compito**: conta la prova, non la parola. Il controllo dei test parte quando il Revisore scrive `[FATTO]`, ma anche dopo una sua revisione senza `[FATTO]` (se i test passano, il sistema gli chiede di scegliere tra `[FATTO]` e correzioni precise) e alla fine di un compito fermato dal limite di turni o dalla Selezione. I messaggi del sistema, come il motivo di un `[FATTO]` respinto, arrivano anche agli agenti. Quando un controllo non passa, gli agenti ricevono l'esito con i nomi di tutti i test non superati; lo stesso elenco apre il tentativo successivo di una tappa.

## Progetti a tappe e progetto DOT→AGI

Un progetto con un piano in `piani/<progetto>/piano.json` viene eseguito una tappa per giro. Una tappa si chiude solo
se passano il controllo dei test e i test di accettazione del Moderatore (`piani/<progetto>/accettazione/`), eseguiti
su una copia della cartella. Una tappa senza test di accettazione non parte.

Se rinforzi i test di accettazione di una tappa già chiusa, puoi riaprirla. A server spento:

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\riapri_tappa.py dot_agi DA-10 --motivo "Aggiunto il caso dei limiti mancanti."
```

Lo strumento esegue i test di oggi sul lavoro che c'è nella cartella: se li supera la tappa resta chiusa, altrimenti
torna da fare e gli agenti ricevono il motivo e i nomi dei test non superati. La chiusura di prima resta in
`memory/tappe.json`, sotto `riaperte`.

Una tappa bloccata dopo i tentativi previsti si sblocca dalla scheda Progetti (tasto Riapri). Se vuoi che gli agenti
ricevano anche una tua nota e i nomi dei test che ancora non passano, usa lo stesso strumento, a server spento:

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\riapri_tappa.py dot_agi DA-12 --sblocca --motivo "Correggi solo i casi che mancano."
```

Il primo progetto a tappe è `dot_agi`: far evolvere lo swarm secondo i meccanismi della «Conversazione con Astra»,
con un indicatore di sviluppo a 17 parametri.

```powershell
.\.venv\Scripts\python.exe -X utf8 piani\dot_agi\indicatore.py
```

Il comando ricalcola l'indicatore e scrive `piani/dot_agi/STATO.md`.

## Documenti

- `doc/Sistema multi-swarm agentico cerebrale — Documento di ingegneria.md`: architettura, requisiti, task e registro delle prove dello swarm.
- `doc/Progetto DOT-AGI — Documento di ingegneria.md`: parametri, indicatore, criteri operativi, piano dei task e registro del progetto.

## Monitoraggio

Due volte al giorno, alle 9 e alle 21, un'attività pianificata di Claude («Monitoraggio dello swarm», nella sezione delle attività pianificate dell'app) osserva lo swarm e scrive un report in `report/`: attività, file e processi, analisi del codice scritto dai modelli, comportamento degli agenti, problemi, successi, proprietà emergenti e suggerimenti. L'elenco dei report è in `report/INDICE.md`; ogni report viene pubblicato nel repository.

- L'attività gira solo con l'app Claude aperta e il PC acceso; se l'app è chiusa all'ora prevista, parte alla riapertura.
- È un osservatore: non modifica lo swarm, non ferma processi, non esegue il codice dei modelli. I suggerimenti restano proposte.
- I fatti li raccoglie `monitor/raccogli.py`, in sola lettura. Si può lanciare anche a mano:

```powershell
.\.venv\Scripts\python.exe -X utf8 monitor\raccogli.py --ore 12
```

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_core tests.test_f1 tests.test_snapshot tests.test_f2 tests.test_f2_04 tests.test_fa tests.test_tappe tests.test_approva tests.test_monitor tests.test_chiusura
```

I test usano `unittest` della libreria standard (niente pytest): 290 test, senza modelli.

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
| `monitor/`, `report/` | raccoglitore del monitoraggio e report periodici |
| `project_dot_agi/`, `SIK-CPM-01_v0.1/`, `Speace_Integration-Kernel_-SIK--main/`, `symbolic_math_lab-main/`, `tetha-speace-main/` | materiale di partenza e progetti collegati |

## Repository

La cartella è pubblicata su https://github.com/rigeneproject/local_swarm (pubblico, ramo `main`) e viene aggiornata a ogni sviluppo significativo dello swarm e dei progetti.

- Non entrano nel repository: `.venv/`, cache Python, file locali dell'app, file di credenziali (vedi `.gitignore`).
- Per ricreare l'ambiente dopo un clone: `python -m venv .venv`, poi `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Servono anche Ollama in locale e i modelli indicati sopra.

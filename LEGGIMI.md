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
| Intermediario | (profilo Coder) | `qwen3-coder:30b` | parla con te, analizza l'attività dello swarm e scrive le istruzioni tecniche; non modifica file e non esegue comandi |
| Talamo, Memoria, Amigdala, Omeostasi, Selezione | regole | nessuno | smistamento, memoria, rischio dei comandi, risorse |

## Avvio

```powershell
.\.venv\Scripts\python.exe swarm\server.py
```

Poi apri http://127.0.0.1:8766 (solo da questo PC). In alternativa: doppio clic su `avvia_swarm.bat`.

Per usare lo swarm su un altro PC (Windows, Linux o macOS) c'è un pacchetto pronto nella pagina delle [release](https://github.com/rigeneproject/local_swarm/releases): vedi «Release» più sotto.

## Uso

- **Cervello / Chat**: la mappa delle aree e la chat di gruppo; dalla chat si parla anche con un solo agente (sola lettura).
- **Progetti**: una cartella per progetto dentro `workspace/`, con la consegna in `COMPITO.md`. «Invia allo swarm» la mette in coda.
- **Intermediario** (scheda «🧭 Intermediario» nella chat): gli chiedi che cosa sta facendo lo swarm e come vanno i compiti, oppure gli dici a parole tue che cosa vuoi. A ogni domanda riceve dal server un quadro dei fatti (stato, compito in corso, tappe, esiti dei test, tagli, comandi rifiutati, ultimi messaggi) e può leggere i file di `workspace/`, `piani/` e `report/`.
  - Quando serve scrive un'**istruzione tecnica**, che compare come scheda nella chat: un messaggio per la chat di gruppo, una nota per la tappa aperta di un progetto, la messa in coda di un progetto, oppure un progetto nuovo con la sua consegna.
  - L'istruzione parte solo quando premi «Invia allo swarm»; prima puoi correggerne il testo, oppure scartarla. L'interruttore «Invio diretto» (spento all'avvio, lo accendi solo tu) le fa partire senza conferma.
  - Un messaggio inviato entra nella chat di gruppo a tuo nome, con l'etichetta «tramite Intermediario».
  - Non approva comandi, non cambia interruttori, non riapre né sblocca tappe, non tocca piani e test di accettazione: restano decisioni tue.
  - A swarm fermo risponde subito. Se lo swarm lavora, risponde tra un passo e l'altro quando in memoria c'è già il suo modello, altrimenti appena il modello torna o il compito finisce: nessun cambio di modello in più.
  - Il tasto «📊 Analizza l'attività» chiede una sola analisi: in quella risposta non prepara istruzioni.
  - Sotto ogni risposta, «📋 quadro dei fatti ricevuto dal server» mostra i dati su cui ha risposto: è un modello locale e può sbagliare, quindi i numeri che contano vanno letti lì.
  - Le istruzioni e l'interruttore sono salvati in `memory/intermediario.json`.
- **Proposte**: le idee scritte dalla Rete di default. Le approvi, le modifichi o le rifiuti: nessuna parte da sola.
- **Autonomia**: spenta finché non la accendi; poi resta com'è anche dopo un riavvio. Accesa, lo swarm riprende coda e proposte solo a PC libero. Stop la spegne.
- **Dopo un arresto**: la coda torna com'era e resta ferma finché premi «Riprendi coda».
- I comandi degli agenti chiedono la tua **approvazione**. Il tasto in alto «✋ Approvazione manuale / ⚡ Approvazione automatica» accende o spegne l'approvazione automatica (resta salvata in `swarm/config.json`):
  - accesa, il server approva da solo i controlli dei test e un solo comando python dentro il workspace (`python -m unittest`, `pytest`, `doctest`, `py_compile` oppure `python script.py`), anche con `cd <cartella>;` davanti;
  - tutto il resto è rifiutato con una nota per l'agente, senza aspettarti: niente `python -c`, niente `pip`, niente concatenazioni o redirezioni, niente script o cartelle fuori dal workspace;
  - un BLOCK dell'Amigdala non passa mai. Ogni decisione compare nella scheda Attività; i rifiuti anche nella chat;
  - uno script python approvato esegue comunque codice scritto dai modelli: la regola è in `swarm/core/approval.py`.
- **Chiusura di un compito**: conta la prova, non la parola. Il controllo dei test parte quando il Revisore scrive `[FATTO]`, ma anche dopo una sua revisione senza `[FATTO]` (se i test passano, il sistema gli chiede di scegliere tra `[FATTO]` e correzioni precise) e alla fine di un compito fermato dal limite di turni o dalla Selezione. I messaggi del sistema, come il motivo di un `[FATTO]` respinto, arrivano anche agli agenti. Quando un controllo non passa, gli agenti ricevono l'esito con i nomi di tutti i test non superati; lo stesso elenco apre il tentativo successivo di una tappa.
- **Chiamate troncate**: se il limite di uscita taglia a metà una chiamata a uno strumento, la chiamata non viene eseguita, l'agente viene avvisato e riprova nello stesso turno con modifiche più piccole (al massimo due volte). Il taglio compare nella chat e nella scheda Attività.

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

Con `--nota` al posto di `--sblocca` lo strumento scrive solo la nota, senza toccare i tentativi. La nota resta nella
consegna della tappa finché la tappa non si chiude. Dall'interfaccia, la stessa nota si scrive tramite l'Intermediario,
anche a server acceso.

Il primo progetto a tappe è `dot_agi`: far evolvere lo swarm secondo i meccanismi della «Conversazione con Astra»,
con un indicatore di sviluppo a 17 parametri.

```powershell
.\.venv\Scripts\python.exe -X utf8 piani\dot_agi\indicatore.py
```

Il comando ricalcola l'indicatore e scrive `piani/dot_agi/STATO.md`.

## Genoma e contratti

Il **genoma** dice come è fatto e come funziona il cervello: `swarm/brain.json` (aree, agenti, connessioni,
contratti) e la parte di `swarm/config.json` che non riguarda la sicurezza (profili dei modelli, turni, passi, CPM01,
prove). In alto nella pagina c'è la versione in vigore, per esempio «genoma v3 · a1b2c3d4».

- Ogni chiave ha un tipo e, dove serve, un intervallo; una chiave sconosciuta è un errore. Con un genoma non valido il
  server non parte, e le Impostazioni non salvano una modifica non valida.
- Ogni genoma diverso visto all'avvio o salvato finisce in `memory/genoma/registro.jsonl`, con impronta SHA-256,
  origine (avvio, moderatore, promozione, ripristino), motivo e cambi; le versioni complete sono in
  `memory/genoma/versioni/`.
- Workspace, cartelle leggibili e scrivibili, percorsi bloccati, approvazione dei comandi, guardie e autonomia sono
  impostazioni tue di sicurezza: se ne controlla il tipo, ma non entrano nell'impronta e nessun comando del genoma le
  scrive.

Ogni area ha un **contratto** (campo `contract` in `brain.json`): che cosa riceve, che cosa manda e a chi, quali
operazioni può fare, il bilancio di un turno (secondi, token, joule), se dichiara esiti e che cosa succede se esce dal
contratto. Lo vedi cliccando un'area nella mappa.

- Un'area senza contratto, o con un contratto incoerente con il resto del file, non parte.
- Un messaggio fuori contratto viene scartato; uno strumento fuori contratto non viene eseguito; un turno oltre il
  bilancio viene registrato. In tutti i casi ricevi un avviso in chat e nel registro eventi resta `contract_violation`.
- Reazione `segnala`: solo l'avviso. Reazione `ferma`: in più il compito si ferma. Oggi tutte le aree sono su `segnala`.

A server spento, il genoma si controlla e si cambia da riga di comando:

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\genoma.py stato
```

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\genoma.py verifica
```

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\genoma.py parametri
```

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\genoma.py promuovi --prova --campagna p02_cpm01_contro_caso --motivo "..." config.max_auto_turns=8
```

```powershell
.\.venv\Scripts\python.exe -X utf8 bench\genoma.py ripristina
```

- `promuovi` cambia solo i parametri elencati da `parametri` e solo citando una campagna registrata che ha un'analisi
  con una decisione; `--prova` controlla tutto e non scrive. Un modello si promuove solo nell'area e tra i modelli che
  la campagna ha misurato, e mai se lo hai escluso per quell'area.
- `ripristina` torna alla versione precedente (o a quella indicata con `--impronta`), senza toccare le impostazioni di
  sicurezza.
- Le modifiche fatte da te, dalle Impostazioni o nei file, restano nel registro con origine «moderatore» o «avvio» e
  senza campagna.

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
.\.venv\Scripts\python.exe -m unittest tests.test_core tests.test_f1 tests.test_snapshot tests.test_f2 tests.test_f2_04 tests.test_fa tests.test_tappe tests.test_approva tests.test_monitor tests.test_chiusura tests.test_intermediario tests.test_verificatore tests.test_contratti tests.test_genoma tests.test_pubblicazione tests.test_portabile
```

I test usano `unittest` della libreria standard (niente pytest): 486 test, senza modelli. Quelli del controllo di pubblicazione usano git su cartelle temporanee.

## Sicurezza e risorse

- Lettura: la cartella utente, esclusi `.ssh`, profili dei browser, `.env`, credenziali e la cartella `riferimento` dei piani. Scrittura: solo `workspace/`.
- Il server ascolta solo su 127.0.0.1 (nel contenitore Docker è `compose.yml` ad aprire la porta solo su questo PC) e accetta collegamenti solo dalla propria pagina: un sito aperto nel browser non può comandare lo swarm.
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
| `release/`, `.github/` | avvio per altri PC, costruzione e prova del pacchetto, pubblicazione della release |
| `pubblicazione/`, `.githooks/` | controllo di ciò che entra nel repository pubblico e ganci di git che lo chiamano |
| `project_dot_agi/`, `SIK-CPM-01_v0.1/`, `Speace_Integration-Kernel_-SIK--main/`, `symbolic_math_lab-main/`, `tetha-speace-main/` | materiale di partenza e progetti collegati |

## Repository

La cartella è pubblicata su https://github.com/rigeneproject/local_swarm (pubblico, ramo `main`) e viene aggiornata a ogni sviluppo significativo dello swarm e dei progetti.

- Non entrano nel repository: `.venv/`, cache Python, file locali dell'app, file di credenziali (vedi `.gitignore`).
- Per ricreare l'ambiente dopo un clone: `python -m venv .venv`, poi `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Servono anche Ollama in locale e i modelli indicati sopra.

### Release

Il pacchetto contiene solo il server, la pagina e l'avvio: niente sessioni, memoria, progetti o percorsi di questo PC. Approvazione automatica e autonomia sono spente. La guida per chi lo scarica è `release/LEGGIMI.md`.

```powershell
.\.venv\Scripts\python.exe release\costruisci.py
```

```powershell
.\.venv\Scripts\python.exe -X utf8 release\prova.py
```

Il primo comando crea lo zip in `dist/`, il secondo lo prova da una cartella nuova con un servizio finto al posto di Ollama. Per pubblicare: aggiornare `release/VERSIONE` e `release/NOTE.md`, commit e invio, poi un'etichetta `vX.Y.Z` uguale alla versione. GitHub ripete la prova su Windows, Linux e macOS e pubblica solo se passa ovunque.

La stessa etichetta pubblica l'immagine Docker `ghcr.io/rigeneproject/swarm-cerebrale` (amd64 e arm64), dopo averla provata su Linux con `release/prova_docker.py`. Nel contenitore il codice è in sola lettura e tutto ciò che cambia sta in `/dati`. I file sono in `release/docker/`.

### Controllo di pubblicazione

Il repository è pubblico e i registri delle sessioni ne fanno parte. Prima di ogni commit e di ogni invio, `pubblicazione/controllo.py` guarda ciò che sta per entrare e si ferma se trova:

| Regola | Che cosa ferma |
|---|---|
| `credenziale` | forme di token e di chiavi, o una password dentro un indirizzo web |
| `posta` | indirizzi di posta che non sono di esempio |
| `percorso` | cartelle dell'utente del PC che stanno fuori dal progetto |
| `lettura` | chiamate degli agenti a file fuori dal progetto, nei registri `sessions/events_*.jsonl` |
| `account` | identificativi di account lasciati dai quaderni Colab |
| `autore` | indirizzo dell'autore di un commit diverso da quelli ammessi (quello «noreply» di GitHub) |

- **Guarda solo ciò che è nuovo.** Un valore già presente nella versione precedente dello stesso file non ferma nulla.
- **Guarda dentro gli archivi zip**, quindi anche dentro xlsx e docx. Immagini, PDF e altri file binari li segnala soltanto, come gli indirizzi di rete privata.
- **Non mostra i valori trovati**, solo il file, la riga e una forma mascherata. Per vederli sul PC: `--chiaro`.
- **Le eccezioni si dichiarano** in `pubblicazione/eccezioni.json`, ognuna con il motivo. Un file di eccezioni scritto male ferma il commit.
- **Al momento dell'invio ricontrolla ogni commit**, uno per uno, con messaggio e autore: copre i commit fatti prima dell'attivazione o saltando il controllo.

Il controllo si attiva una volta per ogni copia del repository:

```powershell
git config core.hooksPath .githooks
```

Si può anche chiamare a mano:

```powershell
.\.venv\Scripts\python.exe pubblicazione\controllo.py --stage
```

```powershell
.\.venv\Scripts\python.exe pubblicazione\controllo.py --tutto
```

Il primo guarda ciò che è pronto per il commit, il secondo tutti i file dell'ultimo commit (circa un minuto e mezzo).

Limiti: cerca per forma, quindi non riconosce un fatto personale scritto a parole. Chi fa il commit può saltare i ganci con un'opzione di git: è una scelta del Moderatore, non di un agente o di un'attività pianificata.

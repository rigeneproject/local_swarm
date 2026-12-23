# Swarm organismo — Schema guida di implementazione

23 dicembre 2026 · copia locale del documento su Claude Docs

## Obiettivo e regole

Lo swarm organismo è un prototipo parallelo allo swarm principale: due soli modelli piccoli e addestrabili, che migliorano a cicli consumando meno. Sta in `swarm_organismo/`, non modifica nulla in `swarm/` e si osserva su http://127.0.0.1:9093. Lo schema rielabora le idee del file `doc/swarm genAI agentico locale con mod.txt`.

Migliorare vuol dire una di queste due cose, misurate su compiti mai visti:

- più compiti risolti;
- gli stessi compiti risolti con meno energia, VRAM e RAM.

### Regole fisse

1. I pesi base restano congelati. Si aggiungono solo adattatori LoRA, separati e disattivabili.
2. Il giudice è un verificatore con test nascosti, mai un modello.
3. I modelli non hanno strumenti: ricevono testo e restituiscono testo. Il loro codice gira solo nel verificatore, senza file né rete, con tempo e memoria limitati.
4. Una modifica entra in vigore solo se supera le sentinelle. La versione precedente resta ripristinabile.
5. Sentinelle e prova finale non entrano mai nella memoria né nell’addestramento.
6. Lo swarm principale ha la precedenza: se Ollama ha un modello in memoria, l’organismo aspetta.
7. Le soglie si fissano prima delle prove.
8. Nessun programma esterno si installa senza una valutazione scritta e il sì del Moderatore.

### Perché «ricorsivo», e con quale limite

Ogni ciclo usa ciò che il ciclo precedente ha prodotto: le soluzioni verificate diventano memoria, poi abilità, poi lezioni per i pesi. Il ciclo non può cambiare il verificatore, le soglie o le regole. Questo limite impedisce che il punteggio salga senza un miglioramento vero.

## Architettura

Un compito percorre i livelli dal più economico al più costoso e si ferma al primo che supera i casi visibili:

1. **Riflesso**: se esiste già un’abilità verificata per quel compito, si usa senza accendere modelli.
2. **Modello rapido**: qwen3:4b, con un ragionamento breve.
3. **Esperto**: qwen2.5-coder:14b, interviene solo sui compiti falliti dal rapido.
4. **Verificatore**: esegue il codice e dà il voto con i casi nascosti.
5. **Memoria**: conserva tentativi, errori e soluzioni dei soli compiti di esperienza.
6. **Sonno**: propone una modifica alla volta, la prova sulle sentinelle, la promuove o la scarta.

| Idea del testo | Realizzazione nel prototipo | Dove |
| --- | --- | --- |
| Genoma | Regole, limiti, modelli base e abilità verificate; ogni abilità ha un’impronta e non si riscrive | `genoma/` |
| Epigenoma | Fenotipo: percorso, tentativi, ragionamento, esempi, famiglie silenziate, adattatori attivi | `epigenoma/fenotipo.json` |
| Fattori di trascrizione | Scelta del livello per ogni compito | `nucleo/organismo.py` |
| Riparazione del DNA e sistema immunitario | Verificatore e sentinelle | `nucleo/verificatore.py`, `nucleo/sonno.py` |
| Router metabolico | Lavoro a lotti: un solo modello alla volta in VRAM, spento appena finisce | `nucleo/organismo.py`, `nucleo/metabolismo.py` |
| Scambio a caldo dei LoRA | `llama-server` incluso in Ollama, sui file già scaricati; adattatore scelto a ogni richiesta | `nucleo/modello.py` |

La catena LoRA è stata provata il 23 dicembre 2026 con due adattatori finti: quello con valori casuali cambia le risposte, quello nullo no. La guida attuale di Ollama non documenta più il comando `ADAPTER` citato nel testo di partenza, perciò il prototipo usa direttamente `llama-server`.

## Risorse citate nel testo: che cosa si usa

Quasi tutto il valore sta nelle idee; molti programmi citati non sono adatti a un PC Windows con 12 GB di VRAM.

| Risorsa | Fatto verificato il 23 dicembre 2026 | Decisione |
| --- | --- | --- |
| [OpenClaw-RL](https://github.com/Gen-Verse/OpenClaw-RL) | 8 GPU predefinite, script Linux; Windows non citato | Non si installa. Si riprende l’idea: esito dei test come ricompensa |
| [Unsloth](https://unsloth.ai/docs/get-started/install/windows-installation) | Funziona su Windows; `vLLM`, usato per GRPO, richiede WSL o Linux | Opzione per la tappa S4, dopo PEFT |
| [Edict](https://github.com/Sowiedu/Edict) | Programmi JSON verificati con Z3; progetto molto giovane (15 stelle) | Rinviato a S7. Per ora il verificatore Python dà la stessa ricompensa certa |
| [Strata](https://github.com/Niko1221/Strata) | Motore e app per modelli locali, anche Windows, licenza MIT | Non serve ora: `llama-server` è già presente |
| [SpikingBrain2.0](https://github.com/BICLab/SpikingBrain2.0) | Dipendenze Linux, esempio su 8 GPU | Solo osservazione. Si riprende l’idea: calcolare solo quando serve |
| [theta](https://weightspacelabs.ai/theta/) | Codifica i pesi di una rete; provato su una GPU H100 | Non adottato |
| [SIA](https://github.com/hexo-ai/sia) | Usa API a pagamento nel cloud | Non adottato. L’idea del ciclo di revisione è nel sonno |
| Mem0, Letta, Graphiti, Cognee | Non verificati in questa fase | Memoria su file semplici; si rivalutano in S5 se i file non bastano |
| DSPy, GEPA, EvoAgentX, TextGrad | Non verificati in questa fase | Si riprende l’idea: una modifica alla volta, misurata |
| OpenHands, E2B, Browser-Use | Non verificati in questa fase | Fuori ambito finché i modelli non hanno strumenti |

## Tappe

Si passa alla tappa seguente solo quando il criterio è misurato. Ogni tappa aggiunge un solo meccanismo, così il suo effetto si può attribuire.

| Tappa | Che cosa si aggiunge | Idea di partenza | Criterio di passaggio | Stato |
| --- | --- | --- | --- | --- |
| S0 Nucleo | Due modelli, verificatore chiuso, compiti con test nascosti, guardie sulle risorse | Cartelle genoma, epigenoma e nucleo | I test del nucleo passano; adattatore LoRA scambiato a caldo | Fatto |
| S1 Osservazione | Interfaccia sulla porta 9093, misura di energia, RAM, VRAM e CPU, punteggio di partenza | Osservabilità, router metabolico | Punteggio di partenza misurato sui 48 compiti di prova | Fatto |
| S2 Memoria e fenotipo | Episodi, esempi simili, abilità riflesse, ciclo di sonno | Sonno REM, silenziamento, cristallizzazione | Più compiti risolti sulla prova, oppure almeno 10% di energia in meno a parità di risolti | Fatto |
| S3 Officina LoRA | Ambiente di addestramento separato e convertitore degli adattatori | QLoRA su GPU domestica | Un adattatore addestrato si carica e risponde come nell’ambiente di addestramento; VRAM sotto 11 GB | In attesa del Moderatore |
| S4 Primo adattatore | Il modello rapido impara dalle soluzioni verificate, comprese quelle dell’esperto | Distillazione, SFT | Sulle sentinelle almeno 6 punti in più con p ≤ 0,10, oppure 10% di energia in meno senza perdite; poi conferma su compiti nuovi | Da fare |
| S5 Ciclo ricorsivo | Il modello migliorato genera nuova esperienza, che addestra il successivo; apprendimento da coppie giusto/sbagliato | SEAL, GRPO, OpenClaw-RL | Tre generazioni di fila senza perdite sulle sentinelle e con guadagno totale misurato su compiti nuovi | Da fare |
| S6 Specializzazione | Più adattatori sullo stesso modello base e scelta automatica; percorso modificabile | Differenziazione cellulare, EvoAgentX | Gli adattatori specializzati battono quello unico a parità di energia | Da fare |
| S7 Abilità verificate | Funzioni riusabili dentro altri compiti, con contratti controllati | Edict, Z3, abilità cristallizzate | Una stessa abilità risolve compiti diversi senza nuova generazione | Da fare |
| S8 Strumenti e proattività | Lavoro su progetti, attività programmate, avvisi e approvazioni | AutoGPT, Dots, Muse, Telegram | Valutazione scritta dei rischi approvata dal Moderatore prima di ogni strumento | Da fare |

### Officina LoRA: che cosa andrebbe scaricato

Servono circa 10 GB, tutti da fonti ufficiali e in un ambiente Python separato da quello dello swarm principale.

| Componente | Fonte | Dimensione | Licenza |
| --- | --- | --- | --- |
| PyTorch 2.14.1 per CUDA 13.0 | [pytorch.org](https://download.pytorch.org/whl/cu130) | 2,0 GB | BSD |
| Transformers, PEFT, bitsandbytes e dipendenze | [PyPI](https://pypi.org/project/peft/) | circa 0,3 GB (stima) | Apache 2.0 e MIT |
| Pesi originali di Qwen3-4B-Thinking-2507 | [Hugging Face, account Qwen](https://huggingface.co/Qwen/Qwen3-4B-Thinking-2507) | 8,0 GB | Apache 2.0 |

I pesi devono essere proprio questi: il file che Ollama chiama `qwen3:4b` dichiara al suo interno di derivare da Qwen3-4B-Thinking-2507, e un adattatore vale solo per il suo modello base. Il file di Ollama è già compresso a 4 bit e non è adatto all’addestramento con PEFT.

L’esperto da 14 miliardi di parametri si può addestrare in 12 GB solo al limite: resta congelato fino a S6.

## Risultati di S2: il primo ciclo di miglioramento

Con la memoria attiva il prototipo risolve l’86% dei compiti di prova invece del 65%, usando circa il 22% di energia in meno. I pesi dei modelli non sono cambiati.

| Misura sui 48 compiti di prova, 3 ripetizioni | Partenza | Dopo il ciclo |
| --- | --- | --- |
| Risolti | 94 su 144 | 124 su 144 |
| Risolti dal modello rapido | 48 | 109 |
| Risolti dall’esperto | 46 | 15 |
| Energia della GPU, tolto il consumo a riposo | 57,4 kJ | 45,0 kJ |
| Energia per compito risolto | 611 J | 363 J |
| Durata | 316 s | 265 s |

- **H1 confermata**: +21 punti, p = 0,0008. Le ipotesi e le soglie erano pubblicate prima della prova (commit `3186ae8`).
- **H2 confermata**: ripetendo l’esperienza, i 42 compiti già risolti passano tutti dal riflesso, senza accendere modelli.
- **Limite**: i compiti di prova sono nuovi, ma appartengono alle stesse 16 famiglie dell’esperienza. Il risultato mostra che la memoria aiuta su problemi simili, non su problemi di tipo nuovo.

### Che cosa ha provato il sonno

Una sola modifica su sette ha superato le soglie sulle sentinelle.

| Modifica | Risolti su 96 | Confronto | Esito |
| --- | --- | --- | --- |
| Un esempio simile dalla memoria | 78 | da 57 | Promossa |
| Due esempi simili | 69 | da 78 | Scartata |
| Rapido silenziato dove non riesce mai | 72 | da 78 | Scartata |
| Secondo tentativo del rapido | 78 | da 78, più energia | Scartata |
| Secondo tentativo dell’esperto | 80 | da 78, differenza compatibile con il caso | Scartata |
| Ragionamento breve (250 token) | 71 | da 78 | Scartata |
| Ragionamento lungo (1500 token) | 74 | da 78, energia più che doppia | Scartata |

### Scelta dei due modelli

I candidati erano modelli già presenti sul PC, provati su 32 compiti di esperienza con un solo tentativo. Il numero di risolti oscilla da una corsa all’altra, quindi conta solo per differenze grandi.

| Modello | Ragionamento | Risolti su 32 | Secondi | Picco di VRAM del PC |
| --- | --- | --- | --- | --- |
| `qwen3:4b` | 1500 token | 21 | 120 | 6,7 GB |
| `qwen2.5-coder:14b` | nessuno | 17 | 48 | 11,4 GB |
| `qwen3:4b` | 500 token | 13 | 52 | 6,4 GB |
| `mistral-nemo` | nessuno | 6 | 26 | 10,3 GB |
| `hermes3` | nessuno | 1 | 21 | 7,9 GB |

Il rapido è `qwen3:4b` con 500 token: ha licenza Apache 2.0 ed è il più facile da addestrare. L’esperto è `qwen2.5-coder:14b`.

### Consumi del server dei modelli

Con quattro opzioni di avvio (niente copia dei prompt in RAM, niente attesa attiva, 2 thread, modello non mappato in memoria) la RAM del server è scesa da 3,7 a 0,8 GB e i secondi di CPU da 44 a 25, sugli stessi 16 compiti. Vale per una sola corsa per configurazione.

## Problemi aperti

- **Pochi dati per S4**: il ciclo ha prodotto 56 lezioni verificate e 32 coppie sbagliato/giusto. Prima di addestrare servono alcune centinaia di esempi, quindi più famiglie e più varianti di compiti.
- **Trasferimento non misurato**: servono famiglie tenute del tutto fuori dall’esperienza.
- **La prova finale è già stata usata una volta**: per S4 vanno creati compiti nuovi.
- **VRAM dell’esperto al limite**: 11,7 GB di picco su 11,9.
- **Falsi successi**: alcune soluzioni superano i 4 casi visibili ma non quelli nascosti (6 su 144 dopo il ciclo, 23 prima) e non passano all’esperto.
- **Verificatore**: protegge con regole sul codice e un processo limitato, non con una macchina virtuale. Basta per funzioni pure, non per programmi qualunque.

## Registro

| Voce | Data | Intervento | Esito |
| --- | --- | --- | --- |
| O-05 | 23 dicembre 2026 | Convertitore degli adattatori da PEFT a GGUF, preparazione di S3 | Provato con adattatori sintetici; manca la prova con un adattatore addestrato |
| O-04 | 23 dicembre 2026 | Corretta la misura del consumo a riposo: 8 W a GPU fredda, 24–28 W subito dopo un lavoro | Il risparmio di energia era stimato al 31%, è il 22%; nessuna decisione del sonno cambia |
| O-03 | 23 dicembre 2026 | Primo ciclo di esperienza e sonno | Generazione 1: un esempio simile dalla memoria |
| O-02 | 23 dicembre 2026 | Soglie del sonno rese statistiche: la stessa configurazione dava 9, 9 e 12 risolti su 16 | Tre ripetizioni e confronto a coppie |
| O-01 | 23 dicembre 2026 | Nucleo, compiti, verificatore, interfaccia sulla porta 9093 | Corretti nei test: compiti duplicati tra esperienza e sentinelle, rifiuto errato di `datetime`, CPU sempre a 0% |

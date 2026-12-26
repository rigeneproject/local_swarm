# F2-20 — Il protocollo di Co-RSI a confronto con i nostri

Studio in sola lettura, 26 dicembre 2026. Nessun codice esterno installato o eseguito.

**Fonte.** Repository `openJiuwen-ai/co-rsi` su GitHub (licenza Apache 2.0, versione 0.1.0), al commit `07f4db7192e17ff3f0b8af0a7d7a20d678444bb6`. Letti: il README, le sei pagine di `docs/en/explanation` (architettura, valutazione e confronto, esecuzione e ripresa, ricette e bersagli, archivio e spazi di lavoro, sandbox) e tre file sorgente per controllare che il codice faccia ciò che le pagine dichiarano: `corsi/kernel/evaluation/outcomes.py`, `corsi/kernel/evaluation/regrade.py`, `corsi/substrate/storage/guardrail_check.py`. Sui tre punti controllati il codice corrisponde. Il resto è preso dalla documentazione e non è stato provato.

**Nostri protocolli riletti.** Campagne F2-12 e F2-14 (`swarm/core/campaign.py`, `bench/campaign.py`, `bench/explore.py`, i due protocolli registrati e i loro risultati), ciclo di miglioramento FV-10 (`bench/fv/improve.py`), genoma tipizzato F2-13 (`swarm/core/genome.py`), controllo dei test (`swarm/core/testgate.py`), sonno di swarm_organismo (`swarm_organismo/nucleo/sonno.py`, `epigenoma.py`, `organismo.py`, `verificatore.py`, `ipotesi_s2.md`).

## Esito in breve

- Co-RSI è un programma per far migliorare da soli prompt, strumenti, codice e pesi di un agente. La parte utile per noi non è il programma ma le sue regole di misura: dati separati in tre insiemi, verificatore che il candidato non vede, esiti che distinguono «sbagliato» da «non misurato», controllo di ciò che una modifica ha toccato, identità della corsa congelata, ripresa che non rifà né salta lavoro.
- Molte di queste regole le abbiamo già, a volte in forma più severa: protocollo registrato prima, soglie fissate prima, test esatti a coppie, braccio di controllo casuale, approvazione del Moderatore.
- Il confronto ha fatto emergere **due lacune importanti** nelle campagne e **cinque minori**. Diventano sette proposte al Moderatore (P1-P7). Otto idee di Co-RSI sono respinte con il motivo (R1-R8).
- Le due lacune importanti cambiano il modo di leggere un risultato già scritto: la campagna P02 («la scelta di CPM01 è meglio del caso») è stata misurata sugli stessi due compiti usati nelle prove di apprendimento, e il suo esito è «supera i test che il modello stesso ha scritto». Il calcolo è corretto; quello che il risultato non dice è se la scelta vale su compiti nuovi e con test indipendenti.

## Confronto punto per punto

### 1. Dati separati: allenamento, scelta, prova finale

- **Co-RSI.** Tre insiemi: allenamento (chi propone vede gli errori), validazione (decide la promozione), prova sigillata (si guarda solo per la versione di partenza e per quella scelta). I file della prova sigillata e gli script di valutazione non vengono nemmeno copiati nello spazio di lavoro di chi propone.
- **swarm_organismo.** Uguale: esperienza, sentinelle, prova finale, separate per numero di variante; la memoria rifiuta un compito che non è di esperienza; la prova finale si guarda solo per il fenotipo di partenza e per quello finale (`ipotesi_s2.md`).
- **FV-10.** Due insiemi soltanto: 85 casi di allenamento e i casi nascosti, misurati una volta alla fine. Manca l'insieme di scelta: un candidato è accettato se migliora sugli stessi casi di allenamento di cui chi propone ha visto gli errori. I casi nascosti proteggono la conclusione finale, non la scelta fra i candidati. → **P3**
- **Campagne F2-12 e F2-14.** Non ottimizzano niente, quindi in generale non serve dividere i dati. Fa eccezione il controllo casuale di F2-14, dove la politica di CPM01 nasce da prove di apprendimento. Nella campagna P02 i due compiti (`1fb7660a6ac5`, `51cc7a74dcb2`) sono gli stessi delle 9 prove di apprendimento del 18 dicembre (6 sul primo, 3 sul secondo; 3 delle 9 nell'area Esecuzione, quella della campagna). → **P1**

### 2. Contaminazione fra insiemi

- **Co-RSI.** Prima di addestrare un modello confronta i dati di addestramento con validazione e prova usando impronte non reversibili di sequenze di 13 parole: il testo sigillato non viene mai scritto dove chi propone può leggerlo.
- **FV-10.** Ha un controllo simile, più semplice: scarta un candidato che copia 7 parole di fila da un caso di allenamento. Sufficiente per un prompt.
- **swarm_organismo.** Gli esempi per LoRA vengono solo dall'esperienza e solo da codice che ha superato i test nascosti. Però sentinelle e prova sono varianti delle stesse 16 famiglie: con un addestramento dei pesi il guadagno sulle sentinelle può essere memoria della famiglia. Il documento dell'organismo lo scrive già come limite; manca una misura automatica. → **P7**

### 3. Verificatore separato dal candidato

- **Co-RSI.** Due pacchetti: quello del candidato (ciò che serve per eseguire) e quello del verificatore (script e dati di valutazione), che il candidato non può leggere né modificare. Il voto si calcola in un secondo ambiente, dopo.
- **swarm_organismo.** Uguale nello spirito: casi nascosti, al modello tornano solo i casi visibili.
- **Progetto DOT→AGI.** I test di accettazione delle tappe sono del Moderatore.
- **Campagne.** Nei due compiti di P01 e P02 la cartella di partenza non contiene i test del progetto: il modello li scrive durante la prova e il controllo esegue quelli. L'esito è quindi «il codice supera i test scritti dallo stesso modello». Il controllo impedisce di cancellare o ridurre i test, non di scriverli deboli. Il documento lo dice già per il lotto L1 («Verificato vale quanto i test»), non per le campagne. → **P2**

### 4. Esiti: sbagliato, non misurato, respinto

- **Co-RSI.** Tre stati: valutato, senza verdetto (sette cause di infrastruttura), respinto dalle guardie. Un guasto non diventa mai uno zero. I conteggi hanno denominatori fissi e accanto alla media compare sempre la quota dei senza verdetto.
- **Da noi.** Un errore di Ollama interrompe il blocco, che poi si ripete da capo: un guasto esterno non diventa un fallimento, ed è la regola giusta. Nella riga però c'è solo vero o falso: un test scaduto per tempo conta come un test fallito e il motivo si ricava a mano dal campo `controllo`. Nelle 68 righe di P01 e P02 non c'è nessun tempo scaduto, quindi i risultati scritti non cambiano. → **P4**
- **Non copiamo** la regola «tempo scaduto = senza verdetto». Da noi il tempo scaduto è quello dei test del codice appena scritto dal candidato: toglierlo dal conto premierebbe il modello che scrive codice che non termina. In `outcomes.py` la causa si deduce inoltre cercando parole come «timeout» o «deadline» nel testo dell'errore, e i senza verdetto escono da entrambe le medie. → **R4**

### 5. Condizioni per dire «è migliorato»

- **Co-RSI.** Quattro condizioni prima di riportare un miglioramento: risultati completi per entrambe le versioni; stessi compiti e stesso stato iniziale; stesso valutatore, stesse metriche, stesse ripetizioni; stesso modello realmente chiamato.
- **Da noi.** Tutte presenti nei protocolli con schema 2: solo blocchi completi; impronta delle cartelle dei compiti; sorgenti del banco congelati, controllo dei test compreso; impronta dei modelli letta da Ollama a ogni blocco. P01 (schema 1) congelava solo il protocollo ed è già superato. **Nessuna lacuna.**
- **In più da noi.** Soglie e regola di decisione scritte prima, test esatti a coppie, correzione di Holm, confronto con la scelta a caso a pari costo, energia netta in joule. Nelle pagine lette di Co-RSI non c'è un test statistico né una soglia fissata prima della misura.

### 6. Che cosa può toccare una modifica

- **Co-RSI.** Ogni percorso è modificabile, in sola lettura o invisibile. Il controllo si fa sul diff reale prima di salvare il candidato, non su ciò che l'agente dichiara. Una cartella di guardie non è mai modificabile e se ne confronta l'impronta prima e dopo. Una regola figlia non può allentare quella del genitore.
- **Da noi.** Stessa idea, applicata ai parametri invece che ai percorsi: la promozione del genoma cambia solo i parametri regolabili e mai ruoli, connettoma, contratti, controllo dei test o impostazioni di sicurezza; FV-10 riscrive solo la parte modificabile del prompt; il sonno cambia solo il fenotipo; gli agenti scrivono solo nel workspace e il codice dello swarm ne è fuori; le regole dell'Amigdala hanno l'impronta congelata.
- **Differenza.** Dentro il workspace una tappa può toccare qualunque file. Il controllo sui file toccati fuori consegna è già il task FH-02. Da Co-RSI si prende solo una precisazione per FH-02: il confronto va fatto sui file realmente cambiati, che il controllo dei test già conosce. **Nessun task nuovo.**

### 7. Identità congelata della corsa

- **Co-RSI.** Ricetta, componenti, impronte dei sorgenti e dello stato iniziale si congelano alla partenza. Se qualcosa cambia la ripresa è rifiutata: serve una cartella nuova o un ramo da un punto salvato.
- **Da noi.** Uguale: protocollo registrato una volta sola, impronta in ogni riga, rifiuto se protocollo, sorgenti, compiti, modelli o configurazione sono cambiati; per cambiare serve un protocollo con un altro nome. Controllato oggi: P02 non riparte più, perché 6 dei suoi 14 sorgenti sono cambiati dopo la registrazione. **Nessuna lacuna.** Co-RSI ammette invece un comando che cambia operatori e limiti fra un giro e l'altro. → **R7**

### 8. Genealogia delle versioni e catena delle prove

- **Co-RSI.** Ogni versione ha un genitore e un'impronta del contenuto. Quattro gradini distinti: il candidato esiste, ha un verdetto, è promosso, è la versione scelta nel rapporto. «Ha preso un voto» non vuol dire «è promosso», e «è promosso» non vuol dire «migliora sulla prova finale».
- **Genoma (F2-13).** Registro con numero, impronta, versione precedente, origine, motivo, campagna citata e cambi; ritorno a una versione registrata. La campagna citata porta nome, impronta del protocollo e decisione, ma non l'impronta dei file dei risultati e dell'analisi: se quei file cambiassero dopo, il registro non lo mostrerebbe. → **P6**
- **swarm_organismo.** Generazioni numerate con motivo e misure, ripristino, proposte scartate nel registro degli eventi. La distinzione fra «promosso sulle sentinelle» e «migliora sulla prova finale» è scritta nelle ipotesi S2. **Nessuna lacuna.**

### 9. Ripresa dopo un'interruzione

- **Co-RSI.** Ogni chiamata ha una chiave stabile: dopo un arresto riusa i risultati già registrati, ricontrolla quelli a metà e si ferma se non può dimostrare che un processo è terminato. Registro in sola aggiunta: ripara solo l'ultima riga troncata, un guasto in mezzo al file è un errore.
- **Campagne.** Ripresa per blocchi completi: le righe di un blocco a metà passano in un file a parte e il blocco si ripete. È più semplice e mantiene il disegno bilanciato. Se l'ultima riga del file dei risultati è troncata la ripresa si ferma con un errore di lettura: prudente, ma da sistemare a mano. → **P4**
- **Sonno.** L'elenco delle proposte già provate vive solo in memoria: dopo un'interruzione il sonno le riprova tutte, comprese quelle scartate, che così hanno una seconda possibilità. → **P7**

### 10. Conteggio dei costi

- **Co-RSI.** Un costo sconosciuto non vale mai zero; una risposta non valida si paga lo stesso; consumi di chi esegue e di chi modifica contati a parte.
- **Da noi.** Joule lordi e netti per riga; senza lettura il valore resta vuoto e il confronto di energia non si calcola. Un'eccezione: il costo dell'apprendimento somma le prove trattando un valore mancante come zero (`learning_cost` in `bench/campaign.py`). Oggi nessuna delle 9 prove ha il valore mancante, quindi il numero scritto è giusto. → **P5**

### 11. Chi decide

- **Co-RSI.** La promozione la decide un operatore del programma. Per i compiti aperti è previsto un giudizio alla cieca con ordine scambiato; le pagine lette non dicono chi giudica.
- **Da noi.** Decide un verificatore deterministico su casi che chi propone non vede, e ogni modifica resta una proposta che il Moderatore approva. Se il giudice di Co-RSI è un modello, per noi vale K1: l'accordo fra modelli non certifica niente. **Si tiene la nostra regola.**

## Proposte al Moderatore

| N. | Lacuna | Proposta | Dove | Peso |
| --- | --- | --- | --- | --- |
| P1 | I compiti di P02 sono gli stessi delle prove di apprendimento di CPM01 | Alla registrazione di un protocollo con controllo casuale il banco scrive nel registro quali compiti compaiono già in `memory/explore_trials.jsonl` e rifiuta di partire se ce ne sono, salvo dichiarazione nel protocollo. La banca DA-02 si divide per famiglie in tre insiemi fissati prima: apprendimento, scelta, prova finale | `bench/campaign.py`, F2-18, DA-02 | Importante |
| P2 | Nelle campagne il verdetto viene dai test scritti dal candidato | Il protocollo dichiara l'origine del verdetto («test del candidato» o «test indipendenti») e l'analisi la riporta. Le campagne che confrontano modelli o ruoli usano solo compiti con test indipendenti, tenuti fuori dalla copia isolata durante il turno e aggiunti per il controllo | `swarm/core/campaign.py`, `bench/explore.py`, F2-18, DA-02 | Importante |
| P3 | FV-10 sceglie il candidato sui casi di cui chi propone ha visto gli errori | Dividere gli 85 casi in due metà fisse: chi propone vede gli errori della prima, la regola di accettazione usa la seconda. Scrivere nel registro del ciclo impronta e data d'uso dei casi nascosti; un secondo ciclo sulla stessa area chiede casi nascosti nuovi o dichiara il riuso | `bench/fv/improve.py` | Media |
| P4 | Nella riga c'è solo vero o falso; ultima riga troncata blocca la ripresa | Campo `motivo` con voci fisse (superata, test falliti, test mancanti o ridotti, nessun progetto, tempo scaduto nei test) e conteggi per motivo nell'analisi; impronta della cartella archiviata della prova, per poter ricalcolare un verdetto; alla ripresa una sola ultima riga illeggibile passa nel file degli incompleti, una riga illeggibile altrove ferma tutto con un messaggio chiaro | `bench/campaign.py`, `swarm/core/campaign.py` | Piccola |
| P5 | Un costo mancante entra come zero nel costo dell'apprendimento | Se manca un valore il costo resta vuoto, con il numero di prove senza misura, e il punto di pareggio non si calcola | `bench/campaign.py` | Piccola |
| P6 | La promozione del genoma non fissa i file dei risultati | Aggiungere alla prova registrata l'impronta dei file dei risultati e dell'analisi, i blocchi completi e il numero di coppie | `swarm/core/genome.py` | Piccola |
| P7 | swarm_organismo: nessuna misura della sovrapposizione fra esempi di addestramento e sentinelle; il sonno ricomincia da capo | Prima della tappa S4: misura automatica della sovrapposizione (sequenze di parole in comune, solo impronte) riportata con i dati LoRA, e almeno alcune famiglie tenute del tutto fuori dall'esperienza per la conferma. Il sonno rilegge dal registro degli eventi le proposte già provate nella generazione in corso | progetto swarm_organismo | Media, prima di S4 |

Nessuna proposta è stata applicata. P1, P2 e P4-P6 valgono per i protocolli nuovi. Non tolgono niente a P02: 6 dei suoi 14 sorgenti congelati sono già cambiati dopo la registrazione per le correzioni successive (`bench/explore.py`, `swarm/core/advisor.py`, `swarm/core/explore.py`, `swarm/core/testgate.py`, `swarm/monitor.py`, `swarm/tools.py`), quindi con il codice di oggi il banco rifiuta già di rieseguirla o rianalizzarla, com'è giusto. Di P02 fa fede l'analisi salvata; per questo P6 chiede di fissarne l'impronta.

## Idee respinte

| N. | Idea di Co-RSI | Motivo |
| --- | --- | --- |
| R1 | Archivio a due linee indirizzato per contenuto, con registro dei riferimenti in uso | Serve a molti candidati in parallelo e a pesi di gigabyte. Noi abbiamo un genoma in vigore alla volta, già salvato per impronta, e i pesi li gestisce Ollama |
| R2 | Registro SQLite con prenotazioni e gettoni, quattro quote, due orologi | Una macchina, una campagna alla volta, e il banco parte solo a swarm fermo. Sarebbe codice in più da mantenere senza un guasto che lo richieda |
| R3 | Sandbox a tre confini (bubblewrap, Docker, gVisor, proxy per le credenziali) | Solo Linux e macOS. La macchina isolata è il task FA-12; da qui si prende solo il principio «se l'isolamento richiesto manca ci si ferma, non si scende di livello», da scrivere nella valutazione di FA-12 |
| R4 | Tempo scaduto contato come «senza verdetto» | Da noi il tempo scaduto è del codice del candidato: escluderlo dal conto premierebbe chi scrive codice che non termina (punto 4) |
| R5 | Rivalutazione da un manifesto con impronte, in un secondo ambiente | Le cartelle delle prove sono già archiviate; basta l'impronta nella riga (P4). Un secondo ambiente ha senso solo dopo FA-12 |
| R6 | Ricerca con più candidati, alberi e gruppi; 18 algoritmi | Con modelli locali ogni candidato costa minuti e chilojoule. Prima serve l'insieme di scelta (P3); senza, più candidati vogliono dire più promozioni dovute al caso |
| R7 | Cambio di operatori e limiti fra un giro e l'altro | Contrario alla nostra regola: il protocollo non cambia dopo la registrazione |
| R8 | Promozione decisa dal programma senza una persona | Resta la regola: ogni modifica è una proposta che il Moderatore approva |

## Che cosa cambia nella lettura dei risultati già scritti

- **P02** («politica primo turno: meglio del caso», 14 esiti positivi su 24 contro 8,5 attesi dal caso). Resta vero per i due compiti misurati. Va letto con due limiti che il documento non riportava: i compiti erano già stati usati nelle prove di apprendimento, e l'esito è il superamento di test scritti dal modello stesso. Si aggiungono al limite già scritto in F2-18 (due soli compiti, politica uguale alla scelta fissa). CPM01 resta in osservazione.
- **P01** («nessuna differenza dimostrata»). Stesso limite sull'origine dei test; la conclusione non cambia.
- **FV-10.** I casi nascosti sono stati usati una volta, il 16 dicembre: la conclusione resta valida. Un nuovo ciclo sulla stessa area non può riusarli come prova finale.

## Limiti di questo studio

- Co-RSI è alla versione 0.1.0 e non è stato eseguito: ciò che dichiara sulla ripresa, sulle prenotazioni e sul sandbox non è stato provato. Il codice è stato letto solo per tre file.
- Windows non è supportato in modo nativo (servono WSL2 e Docker): anche per questo non è un candidato all'installazione.
- Il confronto riguarda le regole di misura. Non dice se gli algoritmi di Co-RSI migliorano davvero un agente.

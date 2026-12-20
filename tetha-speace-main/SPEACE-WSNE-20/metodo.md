# Procedura sperimentale

## Misura per ciclo

La singola esecuzione comprende i 37 cicli, dalla costruzione di FG al test dell’ultimo ciclo. Lo script sincronizza CUDA e legge il contatore cumulativo NVML in millijoule all’inizio e a ogni fine ciclo. La differenza fra due letture dà il consumo della GPU durante l’intervallo. Include il consumo di fondo della scheda e le attese della CPU. Il primo ciclo contiene anche l’inizializzazione della rete e la preparazione dei test. La somma dei 37 intervalli coincide con la differenza tra ultima e prima lettura. Il tempo è rilevato con perf_counter.

La misura comprende generazione dei lotti, trasferimenti, gestione dell’archivio, controlli, SI, E2, aggiornamenti Adam, predizioni e letture di test. META consulta CPM01 all’inizio della traiettoria, entro la finestra misurata. Tutti generano gli stessi campioni di controllo su CPU per rendere confrontabili gli ingressi. Solo le visite ammesse trasferiscono i controlli alla GPU e li valutano. Il costo di reperire etichette reali resta sconosciuto. Il riscaldamento di otto cicli su un altro seme, i salvataggi, l’esame bilanciato successivo e la consultazione aggregata finale sono esterni. Il sensore riguarda la GPU, senza misura alla presa, della CPU o del consumo esclusivo del processo.

## Politiche

Le cinque strategie usano la rete modulare FG, le medesime funzioni sintetiche e l’archivio a due posti di [WSNE-19](../SPEACE-WSNE-19/README.md). Ciascun seme determina anche la rotazione dei compiti e una delle tre politiche E2. Un seme e una politica non si possono quindi isolare statisticamente. Per ogni coppia seme e flusso si confrontano tutte le strategie in ordine randomizzato con inizializzazione, calendario, supporti, controlli ed esempi appaiati. I due flussi usano gli stessi primi sette cicli. Nei successivi trenta cambia una delle tre funzioni a ogni ciclo. STR alterna sequenza di periodo tre, persistenza e ritorno della sequenza. IID estrae a caso. Il simulatore possiede il calendario. Il controllore riceve esempi, errori e storia delle osservazioni.

- **REG24** riconosce le ricorrenze e compie sempre 24 aggiornamenti.
- **REG-A** mantiene il riconoscitore e applica l’arresto di WSNE-19 ai recuperi.
- **CAL-A** regola la fiducia in base agli esiti precedenti e usa lo stesso arresto.
- **ARB** confronta REG e CAL prima del ciclo sulle ultime sei osservazioni disponibili. Servono due osservazioni e un vantaggio Brier medio di REG superiore a 0,005 per preferirlo. Entrambi continuano a produrre previsioni. In una contesa di archivio si usa lo stesso esperto per proiettare la richiesta corrente sul ciclo successivo.
- **META** aggiunge ad ARB due proposte CPM01 sui profili di calibrazione FULL e AUTO di WSNE-19. Se il profilo AUTO rispetta i margini di qualità, il risparmio relativo previsto attiva l’arresto sui recuperi quando è positivo. Nelle visite ordinarie serve anche una maturità di almeno due, meno di due arresti ordinari consecutivi per quella funzione e un risparmio previsto moltiplicato per la probabilità di stabilità almeno pari a 0,20. La probabilità di stabilità è uno meno la probabilità prevista di cambiamento, oppure uno per le due funzioni fisse. La regola di estensione è un’ipotesi del controllore. CPM01 fornisce stime consultive da un singolo nodo locale.

Le visite di recupero richiedono esperienza precedente e segnale attivo oltre 0,08 oppure riattivazione di una copia. Quando ammesso, il controllo prima di ogni finestra di otto passi usa 64 esempi freschi e richiede MSE più due errori standard entro 0,01. A zero passi si aggiorna la memoria senza produrre una nuova mappa SI. Una finestra saltata non avanza E2.

## Lettura dei risultati

La MSE globale media i cicli 5–37 su cinque funzioni. La MSE al ritorno usa i cambiamenti dei cicli 8–37 dopo l’instradamento con 16 esempi e prima dell’aggiornamento. Il successo usa gli stessi ritorni dopo la visita e richiede MSE entro 0,05. La conservazione bilanciata usa 96 episodi finali a pesi congelati sulle due regole di ciascuna delle prime tre funzioni. Il Brier delle previsioni a inizio ciclo usa la media dei tre errori quadratici rispetto alla funzione che cambia. Valori inferiori indicano previsioni migliori. Il riferimento uniforme vale 0,22222.

[Analisi](analisi.py) ricostruisce calendario, osservazioni, arbitraggio, decisioni dell’archivio, controlli, SI, E2 e telemetria. In [risultati.json](risultati.json) gli intervalli contengono stima, limite inferiore e superiore. I ricampionamenti usano il seme come unità, mantenendo appaiati metodi e flussi. Il criterio energetico usa la media sui due flussi. La [consultazione finale](consultazione.py) assegna a ciascuna strategia i joule e secondi medi per traiettoria e la frazione di ritorni riusciti. Il filtro sui margini si applica esternamente. Questa graduatoria descrive il campione misurato e richiede validazione indipendente prima di usarla su altri carichi.

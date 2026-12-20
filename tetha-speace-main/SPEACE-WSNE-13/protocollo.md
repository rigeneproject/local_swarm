# WSNE-13 · Protocollo precedente alle prove

Ripetere WSNE-12 con semi 1601–1610 (cinque rotazioni e inverse), tre politiche E2 51–53, dodici cicli. Riferimenti DA senza intervento aggiuntivo e FG a instradamento fisso. Confrontare sulla rete DA quattro strategie autonomamente attivate. Nessun accesso a test, calendario o cambi reali per decidere.

Dopo ogni allarme M3-D con errore finale di addestramento ≤ 0,04 conservare una mappa SI provvisoria del percorso degli ultimi 24 passi, normalizzata a media uno e ancorata ai pesi finali. Aggiungere al gradiente SI ordinario un richiamo di forza 0,02 per mappa moltiplicata per un fattore q. Durata fino alla visita successiva della stessa funzione esclusa. Cancellare la mappa provvisoria se vengono eliminati i suoi esempi. Nessun esempio extra. Il consolidamento ordinario rimane indipendente.

- RI immediato. q = 1 dalla prima visita interposta.
- RP progressivo. q = min(1, età / 3), età in visite interposte da uno.
- RD differito. Attivare q = 1 dalla seconda visita interposta o successiva quando due misure consecutive sulle quattro sonde della competenza risultano ≤ 0,04 e differiscono al massimo di 0,01. Una volta attivato mantenere fino a scadenza.
- RA adattivo. q = clip(0,10 + 0,20 H + 0,40 I + 0,60 D). H è la stabilità storica della competenza protetta, I il massimo conflitto per blocco fra esempi correnti e sue sonde, D la crescita della MSE sulle sonde rispetto al riferimento divisa per 0,05, limitata a [0,1].

Primario per ciascuna strategia contro DA. Richiedere incremento ≥ 10 punti percentuali di cambi persistenti sui 90 eventi, miglioramento in almeno sette semi, perdita di successi immediati ≤ 5 punti, aumento MSE globale ≤ 0,002 e al rientro ≤ 0,005. Usare definizioni di WSNE-12. Secondari confronti diretti, esiti per cambio, perdita tra 24 passi e visita successiva, errore esterno, copertura degli allarmi e uso delle protezioni. Media delle tre politiche entro seme, intervalli bootstrap descrittivi 95% con 10000 ricampionamenti appaiati dei dieci semi e seme 2026. Esplorativo senza correzioni multiple.

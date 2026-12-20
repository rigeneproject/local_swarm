# SIK-ECR-01 · Registro evolutivo delle capacità

Specifica sperimentale 0.1 per SPEACE Macro, base SIK `77971ec`. Stato proposto, uso locale. Il registro risponde a una domanda concreta. Quali prove può valutare una persona con le risorse dichiarate oggi, e che cosa manca per le altre?

## Riproduzione

Dalla radice della copia locale con Python 3.10 o successivo, senza dipendenze aggiuntive per ECR.

```powershell
python -m spece_macro.ecr
python -m spece_macro.ecr examples/ecr.json
python -m unittest tests.test_ecr -v
python -m unittest discover -s tests -t .
```

[Scenario modificabile](../../examples/ecr.json) · [Simulatore](../../spece_macro/ecr.py) · [Test](../../tests/test_ecr.py) · [Risultato di riferimento](../../reports/ecr-01.json)

## Decisione di progetto

Il [genoma progettuale](genome-pack.md) descrive possibilità e vincoli. L'inventario descrive una singola situazione locale. Cambiando inventario si ricalcola il piano senza riscrivere il genoma. ECR opera fuori da `sik/` e non produce token, messaggi, scritture nel ledger o modifiche ai profili. L'attuazione efferente resta a d0. Il risultato è materiale preparatorio per la [fase 3](phase25-3.md), senza valore di autorizzazione.

Il ciclo operativo raccoglie osservazioni locali, integra un modello delle risorse, formula ipotesi e simula costi. Il ciclo cognitivo confronta previsioni ed esiti verificati. Il ciclo evolutivo sottopone modifiche a revisione umana secondo la [Charter §19](../charter.md). Ogni cellula ha tempi propri e comunica in modo asincrono. La versione 0.1 si ferma alla simulazione di fattibilità.

| Sistema | Funzione nel disegno | Confine della prova |
|---|---|---|
| Sensoriale | Acquisire osservazioni con provenienza | Solo metadati sintetici |
| Nervoso | Trasferire messaggi | Stima della prova di comunicazione |
| Cerebrale | Proporre la ripartizione dei compiti | Verifica dei prerequisiti |
| Mnemonico | Conservare la storia | Stima della prova append-only |
| Metabolico | Modellare risorse e costi | Sottrazione di budget simulati |
| Immunitario | Verificare identità, sospensioni e revoche | Stati dichiarati, identità non autenticate |
| Motorio | Interazione fisica | Esclusa |

Il livello genetico ed epigenetico è trasversale. La visione a lungo termine conserva come temi di ricerca materia programmabile, IoNT, interfacce neurali e interventi ambientali ad alto impatto. La loro presenza nel disegno non apre percorsi esecutivi.

## Contratto e regole

Il file JSON contiene un esperimento, tre ruoli distinti, un budget, un inventario, un ordine esplicito e cinque descrittori. Gli identificativi seguono `[a-z][a-z0-9-]{0,63}`. Campi inattesi, chiavi duplicate, ordine incompleto, costi negativi o frazionari e ruoli coincidenti invalidano lo scenario. I riferimenti alle evidenze sono segnaposto sintetici. L'hash SHA-256 identifica il contenuto JSON normalizzato e non autentica l'autore.

Ogni voce indica sistema, tecnologie candidate, prerequisiti, stima, controllo previsto, riferimento e maturità. C0 indica concetto, C1 evidenza scientifica, C2 fattibilità tecnica, C3 simulazione, C4 prototipo isolato, C5 validazione indipendente, C6 integrazione autorizzata documentata e C7 uso monitorato. Sono dichiarazioni di scenario indipendenti dai permessi d0–d2. Nessuna transizione automatica. Per una futura revisione servono prove riproducibili, un verificatore distinto e l'iter EGK applicabile.

1. Escludere dall'inventario le voci latenti, sospese o revocate. Riportarne lo stato anche se l'inventario è obsoleto.
2. Segnare come presenti le capacità già dichiarate disponibili. Le restanti C0–C1 richiedono ricerca. La soglia C2 è un'ipotesi locale per pianificare prove.
3. Per ogni altra voce confrontare dipendenze e budget residuo. Restituire i prerequisiti mancanti e il deficit per unità. Ogni proposta fattibile consuma solo budget simulato e non soddisfa nuove dipendenze.
4. Rispettare l'ordine della missione. L'indice proposto U·M·F·D·E/(1+C+R) resta un'ipotesi di ricerca da confrontare in futuro con l'ordine esplicito della fase 2.5. Nessun punteggio può compensare un vincolo mancante.
5. Restituire sempre verifica e revisione pendenti. Un eventuale passaggio operativo richiede separatamente autorizzazione, sicurezza, conformità, risorse e validazione attraverso i processi SIK. Il piano non verifica questi requisiti.

## Caso riproducibile

Budget iniziale di 10 secondi CPU, 16 MiB di spazio e 5 centesimi ipotetici. Le stime sono additive e non misurano il computer ospite.

| Capacità | Esito | Prova futura e criterio di arresto |
|---|---|---|
| messages | Proposta | Ripetere un messaggio e fermarsi se viene accettato due volte |
| memory | Proposta | Aggiungere una voce e fermarsi se il prefisso cambia |
| catalogue | Ricerca, manca open-terms | Rifiutare voci senza provenienza e condizioni di riuso verificate |
| twin | Proposta | Confrontare saldo previsto e osservato, fermarsi se si supera il budget |
| dispatch | Bloccata | Fermarsi se un compito supera la capacità del nodo |

Residuo di 1 secondo CPU, 4 MiB e 1 centesimo. Per dispatch mancano messages, twin e 2 secondi CPU. Aumentare il budget da solo non risolve le dipendenze. Inserendo invece messages e twin in `available` si evitano i costi delle rispettive prove e dispatch diventa proponibile. Il test `test_inventory_changes` riproduce questo scenario.

## Dalla simulazione all'esperimento

F0–F1 coprono questa specifica e il registro iniziale. F2–F3 richiedono la prova di messaggistica e inventari datati per cellula, con scadenza, RAM, GPU, energia, banda, competenze e limiti verificati. F4–F6 introducono ricerca, gemello digitale e simulazioni IoT. F7–F9 richiedono fonti autorizzate e validazione separata per q_speace e adattamento. F10–F12 restano prospettive di ricerca soggette a riesame.

Per F2 Muse potrebbe raccogliere evidenze, GPTdot formulare proposte e un agente locale indipendente riprodurre le prove. Se l'agente locale contribuisce alla proposta, occorre un altro verificatore. La persona responsabile decide separatamente. Nessuna istanza è stata contattata.

Prima della conferma registrare ipotesi, hash, commit, dati esplorativi separati, criterio di arresto e budget identici per agente singolo e swarm, includendo il coordinamento. Confrontare accuratezza su casi etichettati, falsi positivi, completezza delle proposte valutata alla cieca, tempo, richieste, token, energia ove misurata e costo. Arrestare in caso di violazione o superamento dei limiti. Per rivendicare un miglioramento applicare EGK-E5 con e-process e alfa 0,05. Conservare evidenze e prova di rollback secondo EGK. I test software attuali non misurano alcun vantaggio dello swarm.

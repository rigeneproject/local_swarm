# Come funziona il controllo energetico

## Cosa viene misurato

Si riprende la rete sintetica FG da 4.735 pesi con due posti di archivio, protezioni SI e regolazione E2 di [WSNE-20](../SPEACE-WSNE-20/README.md). Ciascuna delle cinque strategie esegue 37 cicli per dieci combinazioni di seme e flusso. Il seme determina anche l’ordine dei compiti e la politica E2. L’ordine delle strategie è randomizzato entro combinazione. Ogni combinazione è misurata una volta. Si usano cinque semi nuovi, due ambienti per seme e le medie appaiate per seme come unità del bootstrap descrittivo.

Il contatore cumulativo NVML viene letto a GPU sincronizzata prima della costruzione di FG e dopo ogni ciclo. Le differenze in millijoule includono l’attività di fondo dell’intera GPU e le attese. Rientrano nella finestra costruzione del modello, consultazione iniziale, generazione dei dati, trasferimenti, decisioni, aggiornamenti, archiviazione e test di ciclo. Si escludono riscaldamento, scrittura su disco, esame finale separato e consultazione aggregata. La misura riguarda la GPU, senza letture della CPU o alla presa. I controlli usano etichette sintetiche, il cui costo di acquisizione reale è sconosciuto.

Si applica la stessa curva di disponibilità a tutte le strategie entro seme. REG24 e META la ignorano nelle decisioni. CPM01 riceve i profili locali di WSNE-20 all’inizio di ogni sequenza e restituisce 296,142 J per REG24 e 166,7912 J per META. Per una visita il riferimento è 296,142/179 J. Il budget viene assegnato alla sequenza a rate, con riporto integrale del saldo positivo o negativo. Il budget totale resta identico anche se la GPU oggi consuma più o meno della sessione di calibrazione. Il risparmio percentuale è invece calcolato sul totale REG24 misurato durante WSNE-21.

## Come viene scelto lo sforzo

Nei cicli 1–4 si assegna il costo pieno di cinque visite, nei cicli 5–7 l’80% del costo di tre visite. Nei trenta successivi si alternano quote del 40%, 65% e 50% in blocchi da cinque cicli, ruotando la quota iniziale tra i semi. La quota rappresenta la frazione di costo pieno di cinque visite. Il software sceglie quanto lavoro eseguire senza modificare limiti elettrici, frequenze o impostazioni della scheda.

REG24 esegue 24 aggiornamenti per visita. META usa i profili di recupero della fase 19 e la fiducia predittiva come nella fase 20. OPEN, HOME e SEL riprendono da META la scelta tra REG e CAL per anticipare i cambiamenti e gestire le copie. Usano una regola distinta per autorizzare il controllo sulle visite ordinarie.

Per HOME e SEL, prima del ciclo, il saldo è la somma delle assegnazioni precedenti meno la spesa effettiva già misurata. Si divide il saldo per quattro volte il costo pieno del ciclo corrente e si limita la correzione a ±0,20. Il risultato si aggiunge alla quota corrente per guidare la decisione, lasciando invariata la quantità di energia assegnata. OPEN usa correzione zero. Il riferimento relativo è il rapporto fra stime CPM01 di META e REG24, circa 0,563.

| Quota corretta | Massimo di arresti ordinari consecutivi per funzione |
|---|---:|
| Sotto il riferimento meno 0,07 | 6 |
| Entro la fascia centrale | 2 |
| Sopra il riferimento più 0,07 | 1 |

Il controllo sulle visite ordinarie richiede almeno due conferme. I recuperi di competenze note sono riconosciuti da un errore della versione attiva superiore a 0,08 su 16 esempi o dal riuso di una copia. Quando autorizzato, il controllo può fermare la visita a 0, 8 o 16 passi se su 64 esempi freschi la MSE più due errori standard è al massimo 0,01. Altrimenti si arriva a 24 passi. A zero passi la memoria viene aggiornata senza creare una nuova mappa SI. E2 avanza soltanto nelle finestre eseguite.

SEL riserva 24 passi a una funzione già nota se è mancata per almeno un ciclo o se la migliore MSE di supporto supera 0,02 e il cambio aveva probabilità sotto 0,5. Alle due funzioni fisse viene assegnata probabilità di cambio zero. La priorità modifica il calcolo dedicato alla visita e lascia invariata la regola di protezione dei pesi SI. I controlli sulle altre funzioni tengono conto del nuovo consumo a partire dal ciclo successivo. Il segnale energetico è ritardato e il sistema può sforare.

## Criteri e verifiche

- Il debito a fine ciclo è la parte positiva della spesa cumulata meno il budget cumulato. Si media sui cicli 8–37. Il registro conserva anche lo scostamento assoluto dal saldo zero e gli sforamenti delle singole rate. Un credito accumulato consente di superare una rata senza debito.
- STR alterna una sequenza periodica di tre cambi, un tratto persistente e il ritorno della sequenza. IID estrae a caso. La MSE globale media le cinque funzioni ai cicli 5–37. La MSE al ritorno valuta i trenta cambi dei cicli 8–37 dopo la selezione della versione e prima dell’aggiornamento. Il successo dopo la visita richiede MSE entro 0,05. I cambi con probabilità prevista sotto 0,5 sono classificati come inattesi. Questo sottoinsieme può variare con la strategia.
- Le due funzioni sospese sono differenza assoluta e seno. Non vengono ripassate nei cicli 5–7. La misura al rientro nel ciclo 8 precede l’aggiornamento della funzione stessa. Una riserva di passi al rientro può incidere direttamente soltanto sulla misura successiva. L’esame bilanciato usa 96 episodi finali per sequenza a pesi congelati sulle due versioni di ciascuna delle tre funzioni variabili.
- [Analisi](analisi.py) ricostruisce calendario, segnali, quote, saldo precedente, arresti, archivio, SI ed E2. Le terne in [risultati.json](risultati.json) riportano stima, limite inferiore e superiore al 95%. I criteri usano stime puntuali fissate nel [protocollo](protocollo.md).
- La [consultazione finale](consultazione.py) presenta separatamente i cinque profili osservati a CPM01 su un unico nodo locale. Il punteggio usa la frazione di successi divisa per (1 + secondi/30 + joule/3000). Un [filtro esterno](filtro.py) descrittivo seleziona il minor consumo tra i metodi con almeno otto sequenze entro budget, MSE globale entro +0,002, MSE al ritorno entro +0,005 in ciascun ambiente e successo entro un punto percentuale da REG24. Questa graduatoria usa gli stessi dati raccolti, senza validazione prospettica.

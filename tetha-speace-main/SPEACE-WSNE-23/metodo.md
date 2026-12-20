# Come leggere l’esperimento

## Che cosa cambia rispetto a WSNE-22

Nella [fase 22](../SPEACE-WSNE-22/README.md) PLAN imponeva 24 passi e aggiungeva un’ancora sinaptica. L’errore maggiore rispetto a SEL era già presente all’uscita, prima dell’assenza. In questa fase separiamo i due interventi e verifichiamo se è utile provarli su una copia prima di decidere.

Si usano cinque nuovi semi, 2601–2605. Per ciascuno, due ambienti e sei sequenze GPU in ordine casuale entro blocco. Le cinque strategie richieste sono affiancate da REG24, un controllo strumentale a 24 passi per visita. Si misurano il costo corrente e la qualità su dati appaiati per seme e flusso. Il seme determina anche l’ordine delle funzioni e la politica E2. Una sola sessione fisica per combinazione.

| Strategia | Azione su una visita candidata |
|---|---|
| SEL | Conserva la regola di WSNE-21 senza intervento preventivo. |
| STEP | Riserva 24 passi, senza ancora supplementare. |
| LOCK | Mantiene il numero di passi della politica ordinaria e crea un’ancora. |
| REV | Prova i quattro rami. Può adottare entrambi gli interventi insieme oppure mantenere SEL. |
| AUTO | Decide se sostenere il costo della prova. Può scegliere qualsiasi ramo che superi i controlli. |

### Disponibilità, competenze e quote

La rete FG ha 4.735 pesi attivi, due posti di archivio, protezioni SI e regolazione E2. Nei cicli 8–37 una delle tre funzioni variabili (semisomma, prodotto, media quadratica) cambia versione a ogni ciclo. STR alterna sequenza di periodo tre, tratto persistente e ritorno della sequenza. IID estrae a caso. Le altre due funzioni, differenza assoluta e seno, alternano indipendentemente da quattro a sette cicli attivi e tre assenti. All’inizio di un’assenza gli esempi della funzione vengono esclusi dal ripasso e dalla prova di interferenza. Rimangono le protezioni parametriche.

Il [metodo della fase 22](../SPEACE-WSNE-22/metodo.md) definisce l’indice di fragilità, il rischio online di assenza e la soglia per candidare una visita. Dalla seconda visita attiva consecutiva, STEP, LOCK, REV e AUTO usano lo stesso punteggio PLAN. Pesa 40% fragilità, 40% rischio di assenza e 20% probabilità massima prevista di cambiamento delle altre competenze. La soglia è 0,40 + 0,35 × (r − q), dove r è il costo relativo META/REG24 previsto da CPM01 sui profili di WSNE-20 e q è la quota effettiva. Ciascuna strategia ha la propria storia, quindi le candidature possono divergere.

Il budget energetico è morbido. La quota per visita usa il costo pieno CPM01 diviso per le 179 visite di riferimento, al 100% nei cicli 1–4, 80% nei cicli 5–7 e poi 40%, 65%, 50% in blocchi da cinque ruotati per seme. Si moltiplica per le visite presenti. Il saldo accumulato fino al ciclo precedente, diviso per quattro volte il costo pieno del ciclo corrente e limitato a ±0,20, corregge la quota decisionale. Il controller osserva la spesa tramite NVML.

SEL riserva 24 passi al rientro e quando la MSE minima sul supporto supera 0,02 e il cambio ha probabilità inferiore a 0,5. Altrimenti, sulle visite ammesse secondo [WSNE-21](../SPEACE-WSNE-21/metodo.md), può fermarsi a 0, 8 o 16 passi se la MSE su 64 esempi freschi più due errori standard è al massimo 0,01. Una nuova ancora viene creata dopo la visita e scade prima della successiva visita della stessa funzione. L’importanza è la media dei gradienti quadratici su quattro parti del lotto, normalizzata e limitata a 30. La penalità aggiunge al gradiente 0,15 × importanza × scostamento dal peso salvato.

## Diagnosi fattoriale locale

Ogni prova confronta quattro possibilità a partire dagli stessi parametri, dati, indici, memorie e regolatori. Il ramo SEL esegue la visita ordinaria, STEP impone 24 passi, LOCK aggiunge l’ancora a una copia di SEL e BOTH la aggiunge a una copia di STEP. Se SEL esegue già 24 passi, STEP riutilizza lo stesso risultato. L’analisi mostra separatamente le prove nelle quali il numero di passi differisce. La creazione dell’ancora da sola non cambia immediatamente le uscite.

Per misurare l’interferenza si eseguono su copie sacrificabili quattro passi Adam con tasso 0,01 sui sei ricordi recenti per ciascuna altra funzione presente nella memoria di ripasso. Si usano le penalità parametriche del ramo e lo stesso lotto per tutti i passi. Si valutano la funzione corrente su 64 nuovi esempi e ciascuna altra funzione sui quattro campioni di sorveglianza, distinti dai sei ricordi recenti. Le versioni delle altre funzioni sono le ultime note in memoria. I campioni di sorveglianza servono anche alla normale regolazione E2. La prova non legge il calendario futuro, i test di ciclo o l’esame finale.

A ogni lettura si attribuisce metà peso alla MSE corrente e metà alla media delle altre MSE. La perdita diagnostica è la media delle letture prima e dopo i quattro passi. In [diagnosi.csv](diagnosi.csv) le colonne SEL, STEP, LOCK e BOTH sono queste perdite. Valori negativi dei contrasti indicano una riduzione dell’errore locale.

- Effetto dei passi = [(STEP − SEL) + (BOTH − LOCK)] / 2.
- Effetto dell’ancora = [(LOCK − SEL) + (BOTH − STEP)] / 2.
- Interazione = BOTH − STEP − LOCK + SEL.
- La colonna chosen misura la differenza tra il ramo scelto e SEL sulla stessa prova. La colonna worst misura la massima differenza per singola competenza dopo la perturbazione.

Le differenze locali isolano le azioni in questi stati e per questa perturbazione. Il miglioramento selezionato sulla prova è ottimistico per costruzione. Le conclusioni sul lungo periodo usano i test separati delle sequenze. Il confronto tra configurazioni complete include anche l’effetto delle loro decisioni sul saldo successivo.

### Accettazione e ripristino

REV richiede una riduzione di almeno 0,0001 e un peggioramento dopo la perturbazione non superiore a 0,001 su ciascuna competenza rispetto a SEL. AUTO avvia la prova soltanto se q ≥ r − 0,05 e se la priorità supera o raggiunge la soglia PLAN più 0,025. Altrimenti mantiene SEL. Nella prova AUTO applica lo stesso limite per competenza e aumenta il beneficio minimo del costo convenzionale seguente.

~~~text
(0,0002 × frazione di passi aggiunti + 0,00004 × indicatore di ancora) × (1 + max(0, r − q))
~~~

La frazione è calcolata sui 24 passi massimi. Sono coefficienti euristici in unità di perdita, senza conversione fisica da joule. Tra i rami ammessi AUTO sceglie il maggior miglioramento netto. I costi energetici effettivi vengono misurati sull’intera sequenza.

Si conserva il ramo SEL e si modificano copie separate. In caso di rifiuto si eliminano le copie e si mantiene la normale visita SEL. Non si annulla l’apprendimento ordinario. La simulazione di interferenza non entra mai nella rete operativa. A ogni prova si confronta il ramo SEL con la sua istantanea, inclusi pesi, memorie, mappe, ancore e regolatori. Archivio esterno e fiducia sono aggiornati una volta sola. Il consumo dei tentativi scartati resta contabilizzato. [Verifica separata](verifica_rifiuto.py) forza un rifiuto e confronta lo stato dopo la visita con SEL diretto.

## Misure e limiti

Il contatore cumulativo NVML sincronizzato misura l’energia GPU dalla costruzione del modello fino ai test dell’ultimo ciclo, incluse le copie e le consulenze iniziali. Si escludono riscaldamento, esame finale separato, scrittura dei registri e consultazione aggregata. Il sensore riguarda la scheda intera con i consumi di fondo. Non misura la CPU o il consumo alla presa. I passi operativi non includono il lavoro delle copie. La voce discarded_steps conta passi di addestramento scartati oltre a quelli della perturbazione, riportati in stress_steps.

La MSE prima del rientro è rilevata alla fine del terzo ciclo assente, prima di ogni aggiornamento nel ciclo di ritorno. Si contano solo assenze con rientro osservato entro il ciclo 37. La MSE globale media le cinque funzioni ai cicli 5–37. La MSE al cambio usa i trenta cambi delle tre funzioni variabili dopo la selezione della versione e prima dei passi di ottimizzazione. Il successo dopo la visita richiede MSE entro 0,05. L’esame finale a pesi congelati comprende 96 episodi bilanciati per sequenza.

Le medie danno pari peso alle traiettorie e poi ai semi. Il risparmio è calcolato sul rapporto dei totali in joule. Gli intervalli descrittivi al 95% usano 10.000 ricampionamenti appaiati di cinque semi, senza correzioni multiple. Per i sottogruppi diagnostici si usano solo le traiettorie con prove pertinenti. Il [filtro descrittivo CPM01](filtro.py) è quello della fase 21 rispetto a REG24. Il [criterio primario](protocollo.md) confronta invece AUTO con SEL per conservazione e precisione, e con REG24 per l’energia.

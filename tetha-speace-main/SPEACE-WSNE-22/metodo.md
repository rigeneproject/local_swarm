# Come distinguere conservazione e riapprendimento

## Disegno sperimentale

WSNE-21 aveva una sola sospensione a data fissa. In questa fase il simulatore alterna per differenza assoluta e seno periodi attivi indipendenti di 4–7 cicli estratti uniformemente e assenze di tre cicli. Ogni seme usa lo stesso calendario di assenze nei due ambienti e in tutte le strategie. Il codice genera i lotti in ordine deterministico e le diverse strategie ricevono gli stessi esempi entro blocco. Il controllore conosce le identità delle funzioni sospendibili e le richieste del ciclo corrente, senza accesso alle richieste future. La prova riguarda la previsione del momento di assenza di due competenze note.

Le altre tre funzioni, semisomma, prodotto e media quadratica, passano alla regola complementare tra i cicli 5 e 7. Nei successivi trenta cambia una delle tre a ogni ciclo. STR alterna sequenza di periodo tre, tratto persistente e ritorno della sequenza. IID estrae la funzione casualmente. I segnali per selezionare la versione provengono da 16 esempi. Si mantengono il nucleo condiviso FG, i cinque moduli, due posti di archivio, SI ed E2 della [fase 21](../SPEACE-WSNE-21/README.md).

Sono previsti cinque semi 2501–2505, due flussi, cinque strategie e un controllo a budget pieno. L’ordine dei blocchi e dei sei metodi in ogni blocco è casuale. Il seme determina anche l’ordine dei compiti e la politica E2 a rotazione fra 51–53. Durante l’avvio un generatore ereditato estraeva solo cinque metodi su sei. La raccolta incompleta è stata interrotta e separata. Il registro pubblicato riparte dal riscaldamento con tutti i metodi. Generatore e analisi controllano le 60 combinazioni. Il protocollo e le soglie restano quelli fissati prima della prima esecuzione.

## Segnali e decisioni

All’inizio del ciclo le funzioni assenti vengono rimosse dalla memoria di ripasso prima di qualsiasi aggiornamento. Restano le protezioni parametriche già consolidate. Non vengono memorizzati esempi aggiuntivi per la sospensione. La previsione di assenza si aggiorna solo quando il nuovo ciclo rende osservabile l’esito precedente. Le due funzioni condividono i conteggi. Per una durata attiva di d cicli consecutivi il rischio è (1 + precedenti assenze dopo d)/(5 + precedenti esiti dopo d). Il confronto usa la stessa formula con tutte le durate insieme. Brier binario e allarmi si calcolano sulle funzioni attive ai cicli 8–36, una sola volta per seme perché le assenze si ripetono identiche tra strategie e ambienti.

| Metodo | Decisione aggiuntiva |
|---|---|
| REG24 | Controllo con 24 passi a ogni visita. Fornisce il riferimento fisico nella sessione corrente. |
| META | Arresto sui recuperi e sulle visite stabili secondo il risparmio CPM01 previsto dai profili della fase 19 e la probabilità di cambio. |
| SEL | Feedback sul saldo NVML. Riserva 24 passi al rientro e quando la MSE minima di supporto supera 0,02 e il cambio ha probabilità inferiore a 0,5. |
| FRAG | A SEL aggiunge una protezione preventiva se la fragilità raggiunge 0,40. |
| ANT | A SEL aggiunge la protezione se il rischio di sospensione raggiunge 0,25. |
| PLAN | A SEL aggiunge una priorità composta e una soglia adattata alle risorse disponibili. |

La fragilità è la media fra due componenti saturate a uno. La prima è l’errore minimo sui 16 esempi diviso 0,04. La seconda è la distanza quadratica media dei parametri dall’ancora SI, pesata per importanza e divisa per 0,001. In assenza di mappa il secondo termine vale 0,5. È un indicatore euristico di vulnerabilità.

PLAN pesa al 40% la fragilità, al 40% il rischio di sospensione e al 20% la massima probabilità prevista di cambio fra le tre funzioni variabili. Quest’ultima rappresenta la concentrazione della domanda di adattamento concorrente, senza stimare direttamente la durata dell’assenza. REG e CAL sono scelti usando i risultati delle ultime sei osservazioni disponibili secondo WSNE-20. La soglia PLAN è 0,40 + 0,35 × (rapporto di costo META/REG24 previsto da CPM01 − quota effettiva). Il credito la abbassa, il debito la alza entro il limite della correzione.

Dalla seconda visita attiva consecutiva, raggiungere la soglia riserva 24 passi e salva una nuova ancora dopo la visita. Per ciascuno dei quattro sottoinsiemi da 128 esempi del lotto si calcola il quadrato del gradiente della perdita media. L’importanza media è normalizzata per la sua media sui parametri e limitata a 30. Si aggiunge al gradiente ordinario una penalità pari a 0,15 × importanza × scostamento dal peso salvato. L’ancora opera sugli aggiornamenti successivi e scade prima dell’addestramento seguente della stessa funzione. Può essere creata anche quando l’assenza prevista non si verifica. Copre al massimo due funzioni. Ciascuna richiede due vettori FP32 da 4.735 elementi, circa 37 KiB. La prova confronta l’effetto congiunto della riserva di passi e della penalità. Non separa il loro contributo.

## Misure

- La MSE di uscita si registra alla fine dell’ultimo ciclo attivo. La MSE prima del rientro si registra alla fine del terzo ciclo assente, prima di ogni aggiornamento nel ciclo di ritorno. L’oblio è la differenza tra queste misure. La MSE dopo il rientro segue l’aggiornamento della funzione. Si contano solo assenze con rientro entro il ciclo 37.
- La MSE globale media le cinque funzioni ai cicli 5–37, incluse le sospese. La MSE al cambio delle tre funzioni variabili si rileva sui trenta cambi dei cicli 8–37 dopo l’instradamento e prima dell’aggiornamento. Il successo dopo la visita richiede MSE entro 0,05. L’esame bilanciato usa 96 episodi per sequenza a pesi congelati sulle due regole di ciascuna funzione variabile.
- Il costo pieno per visita assegnato dall’esperimento deriva dal profilo REG24 della fase 20 diviso per le sue 179 visite. CPM01 in modalità adaptive restituisce i costi della sequenza di riferimento e di META. Le assegnazioni valgono il 100% ai cicli 1–4, 80% ai cicli 5–7 e poi 40%, 65%, 50% a rotazione in blocchi da cinque, secondo il seme. Si moltiplicano per le visite effettive del ciclo. Il budget totale può variare tra semi. È un vincolo morbido.
- SEL e le varianti preventive correggono la quota con il saldo cumulato precedente diviso quattro volte il costo pieno del ciclo, entro ±0,20. Si applicano i limiti di [WSNE-21](../SPEACE-WSNE-21/metodo.md) agli arresti ordinari. Si può terminare a 0, 8 o 16 passi quando la MSE su 64 esempi freschi più due errori standard è al massimo 0,01. Gli altri casi arrivano a 24 passi.
- Il contatore cumulativo NVML viene letto a GPU sincronizzata prima della costruzione e dopo ogni ciclo. Include consumi di fondo, trasferimenti, attese, consultazioni online, inferenze, calcolo delle protezioni e test di ciclo. Si escludono importazioni, riscaldamento, esame finale, log e consultazione aggregata. Il sensore riguarda la GPU intera. Il costo della CPU, delle etichette reali e dell’intero computer resta fuori.
- La consultazione finale dei profili osservati restituisce punteggi per un nodo locale. Il [filtro descrittivo ereditato](filtro.py) richiede rispetto del budget in almeno otto sequenze, MSE globale entro +0,002, MSE ai cambi entro +0,005 per ambiente e perdita di successi entro un punto rispetto a REG24. Il filtro non comprende la conservazione delle sospese e non sostituisce il criterio primario.

Gli intervalli sono descrittivi al 95% con 10.000 ricampionamenti appaiati per seme dopo la media sui due flussi. Il rapporto delle energie usa i totali misurati. Le altre statistiche pesano ogni sequenza allo stesso modo. Le soglie si applicano alle medie osservate. Cinque semi e una sola esecuzione fisica per combinazione limitano la generalizzabilità.

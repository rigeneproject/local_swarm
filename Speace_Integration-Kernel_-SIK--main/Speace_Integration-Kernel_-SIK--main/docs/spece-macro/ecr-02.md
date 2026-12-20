# SIK-ECR-02 · Grafo evolutivo delle dipendenze

Esperimento offline proposto per SPEACE Macro. Le istanze possono leggere [il registro](../../examples/ecr.json), [il modello](../../examples/ecr_graph.json) e [il rapporto JSON](../../reports/ecr-02.json) come dati sintetici. Il rapporto non è un messaggio di controllo, un permesso o una prova di adozione. Nessun collegamento a SIK-SYNC-MEMORY, q_speace o altre istanze.

## Risultato da esaminare

Con 10 secondi CPU, 16 MiB e 5 centesimi ipotetici si possono simulare due sequenze massimali distinte per insieme di prove.

| Sequenza | CPU residua | MiB residui | Centesimi residui | Utilità ipotetica |
|---|---:|---:|---:|---:|
| messages → twin → dispatch | 0 | 8 | 1 | 2,2 |
| messages → memory → twin | 1 | 4 | 1 | 2,0 |

La prima rinvia la memoria. La seconda lascia 1 secondo CPU per dispatch, che ne richiede 3. In [ECR-01](ecr-01.md) una proposta non soddisfa prerequisiti. Qui ogni passo di una roadmap ipotizza il successo dei precedenti solo nella stessa simulazione. Nessun risultato modifica l'inventario iniziale.

## Proprietà implementate

Il [modulo](../../spece_macro/ecr_graph.py) costruisce archi da prerequisito a dipendente fra le cinque capacità. Le risorse esterne restano nell'inventario. I nodi in ciclo bloccano la pianificazione e i riferimenti a sé stessi sono rifiutati da ECR-01. Per ogni scenario il rapporto elenca prerequisiti soddisfatti, mancanti, carenze iniziali per unità e dipendenti bloccati per prerequisito. I discendenti indicano possibilità, senza garantire fattibilità.

Gli stati dichiarati sono latent, proposable, experimental, authorized, suspended e revoked. Solo proposable ed experimental da C2 in poi sono candidati a nuove prove. Una voce authorized richiede comunque presenza nell'inventario per soddisfare una dipendenza. Gli stati inattivi del registro prevalgono sul modello. Nessuna voce concede autorità.

Il simulatore esplora tutti gli ordini ammissibili, conserva una sequenza per insieme massimale e ordina per numero di passi realizzabili, poi utilità cumulata e ordine lessicografico. Il costo combinatorio limita questa versione al caso di cinque capacità. Le alternative rappresentano piani diversi, senza postulare tecnologie sostitutive equivalenti.

## Proprietà simulate

Ogni perdita rimuove le risorse e i servizi del nodo. Si scala il saldo aggregato arrotondando per difetto. Tre strategie scelgono di volta in volta il primo passo fattibile con priorità massima, risolvendo le parità in ordine di missione.

- Statica segue l'ordine dichiarato.
- Formula ECR-01 usa U·M·F·D·E/(1+C+R). Utilità, maturità normalizzata, fattibilità, evidenza, costo e rischio sono ipotesi tra 0 e 1. D è la quota iniziale di prerequisiti soddisfatti, pari a 1 se assenti. I punteggi restano fissi nel caso.
- Dipendenze usa Aᵢ = Σⱼ Uⱼ pᵢⱼ sui dipendenti diretti. Per messages vale 0,9 e per twin 0,8. La stima è strutturale e non tiene conto dei blocchi degli altri prerequisiti.

| Scenario | Statica | Formula | Dipendenze |
|---|---:|---:|---:|
| Base | 2,0 | 2,0 | 2,0 |
| Risorse al 60% | 1,3 | 1,3 | 1,3 |
| Risorse al 120% | 3,0 | 3,0 | 3,0 |
| Perdita relay | 0,7 | 0,7 | 0,7 |
| Perdita worker | 0,5 | 0,8 | 0,5 |

Le celle indicano la somma delle utilità sintetiche. In condizioni base tutte e tre le strategie locali mancano il piano da 2,2. Quando worker manca, la formula sceglie memory. Il valore abilitante di messages rimane alto anche se manca fixtures per twin. Questo caso mostra un limite della metrica.

## Ipotesi da dimostrare

Resta da verificare se una previsione condizionata alla disponibilità degli altri prerequisiti migliori le scelte su dati indipendenti. Servono pesi calibrati, confronto a budget uguale e verifica indipendente secondo EGK. Nessuna evidenza di apprendimento dello swarm, prestazioni reali o autorizzazione. La priorità operativa della [fase 2.5](phase25-3.md) resta invariata, così come kernel, Charter, profili e attuazione efferente d0.

## Riproduzione

Dalla radice della copia del repository con Python 3.10 o successivo.

```powershell
python -m spece_macro.ecr
python -m spece_macro.ecr_graph
python -m unittest tests.test_ecr tests.test_ecr_graph -v
python -m unittest discover -s tests -t .
```

I [test del grafo](../../tests/test_ecr_graph.py) confrontano entrambi i rapporti con i dati ricalcolati e controllano ogni piano per risorse e prerequisiti.

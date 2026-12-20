# SPEACE-WSNE-22 · Consolidamento preventivo e anticipazione dell’oblio

**SEL rimane il riferimento consigliato per questo carico.** Il sistema impara a prevedere meglio le assenze, ma usare il segnale insieme a fragilità e disponibilità energetica non migliora la conservazione. PLAN risparmia il 35,86% di energia GPU rispetto al controllo REG24 e rispetta il budget in tutte le dieci sequenze. Prima del rientro delle competenze sospese ha però un errore superiore del 30,74% a SEL. Il criterio primario congiunto fallisce.

[Protocollo](protocollo.md) · [Metodo e limiti](metodo.md) · [Statistiche appaiate](risultati.json) · [Assenze](assenze.csv) · [Previsioni](previsioni.csv) · [Costi per ciclo](cicli.csv) · [CPM01](cpm22.json)

![Conservazione prima del rientro e costo GPU delle sequenze](costi.svg)

## Dove nasce il divario

Ogni strategia affronta le stesse 76 sospensioni complete nelle dieci sequenze. Si sospendono indipendentemente differenza assoluta e seno per tre cicli, senza ripasso. La prima misura precede la sospensione. La seconda è presa a fine assenza, prima di qualsiasi aggiornamento nel ciclo di rientro. La terza segue la visita di recupero. Si riporta la MSE media per sequenza, dando pari peso alle dieci sequenze.

| Strategia | Ultimo ciclo attivo | Prima del rientro | Variazione durante l’assenza | Dopo il recupero | Assenze con protezione preventiva |
|---|---:|---:|---:|---:|---:|
| META · economia cognitiva | 0,013241 | 0,013018 | −0,000223 | 0,012863 | — |
| SEL · priorità selettiva | 0,011299 | **0,011218** | −0,000081 | 0,010982 | — |
| FRAG · fragilità sinaptica | 0,015266 | 0,015066 | −0,000200 | 0,014287 | 19/76 |
| ANT · rischio di sospensione | 0,011178 | 0,011326 | +0,000148 | 0,011098 | 28/76 |
| PLAN · regolazione congiunta | 0,014913 | 0,014666 | −0,000246 | 0,014082 | 26/76 |
| REG24 · controllo a sforzo fisso | 0,008765 | 0,008442 | −0,000323 | 0,008483 | — |

PLAN perde contro SEL in tutti e cinque i semi sulla MSE prima del rientro. La differenza è +0,003448 [0,002907, 0,004071]. **Lo svantaggio esiste già all’uscita**, +0,003614 [0,002970, 0,004327]. Durante l’assenza il divario si riduce leggermente, −0,000166 [−0,000952, 0,000592]. Il segno soddisfa il singolo criterio sulla variazione media, con incertezza compatibile anche con effetto nullo.

Il divario al rientro è maggiore sul seno (+0,005120) che sulla differenza assoluta (+0,001428). Il seno peggiora in tutti i semi. La MSE aumenta durante 30 assenze su 76 per PLAN e 35 per SEL. L’assenza non provoca un peggioramento medio sistematico di SEL in questa prova. Il protocollo verifica quindi soprattutto la qualità mantenuta attraverso interruzioni brevi. Non consente di isolare gli effetti dei 24 passi riservati da quelli della penalità aggiuntiva.

## Anticipare la sospensione

Le 186 previsioni distinte dei cicli 8–36 contengono 30 inizi di assenza. Ogni calendario è contato una sola volta per seme. Il rischio appreso in funzione della durata attiva riduce il Brier binario da 0,14059 a 0,11759 (−16,36%) e migliora in tutti i semi. A soglia 0,25 produce 38 allarmi, 14 corretti, 24 falsi e 16 assenze mancate. La copertura è 46,67% e la precisione degli allarmi 36,84%. La previsione riguarda la futura indisponibilità della funzione. Il rischio di perdere precisione durante l’assenza è una grandezza separata.

Le finestre di valutazione differiscono. La previsione include anche eventi senza rientro osservabile entro il ciclo 37. La tabella di conservazione include tutte le assenze complete, anche quelle iniziate prima del ciclo 8, nei due ambienti.

## Costo fisico e precisione generale

| Strategia | J GPU per sequenza | Risparmio su REG24 | Entro budget | MSE globale | MSE al cambio STR / IID |
|---|---:|---:|---:|---:|---:|
| META | 132,142 | 41,60% | 9/10 | 0,006610 | 0,05914 / 0,07178 |
| SEL | 148,408 | 34,42% | 10/10 | 0,005770 | 0,05819 / 0,07488 |
| FRAG | 148,836 | 34,23% | 9/10 | 0,007271 | 0,05842 / 0,07512 |
| ANT | 151,347 | 33,12% | 9/10 | 0,005816 | 0,06468 / 0,07242 |
| PLAN | 145,135 | 35,86% | 10/10 | 0,007221 | 0,05976 / 0,07659 |
| REG24 | 226,282 | — | 0/10 | 0,004178 | 0,05769 / 0,07662 |

Il budget medio è 159,569 J. La MSE globale comprende le cinque funzioni ai cicli 5–37. Al cambio si misurano le tre funzioni variabili dopo la scelta della versione e prima di aggiornare i pesi. Tutti i metodi ottengono 300 successi su 300 cambi dopo l’aggiornamento. Nell’esame bilanciato finale PLAN raggiunge 0,02864 contro 0,02875 di SEL.

PLAN supera la soglia energetica del 30% [risparmio stimato 31,40–40,16% al 95%], rispetta i margini al cambio nei due flussi e il budget. Fallisce il limite globale di +0,002 con +0,003043, oltre ai criteri di conservazione e numero di vittorie. Contro SEL la differenza di consumo è −3,27 J [−11,54, +3,92], insufficiente per sostenere un vantaggio energetico affidabile. META ottiene il miglior punteggio diretto CPM01. SEL è l’unico metodo che passa il filtro esterno di budget e qualità ereditato da WSNE-21.

## Portata e verifica

Sessanta sequenze complete su RTX 3060 Laptop da 6 GB, 2.220 cicli, 9.660 visite e 5.760 episodi finali. Le cinque strategie richieste sono affiancate dal controllo strumentale REG24. La prima raccolta incompleta è stata scartata dopo aver rilevato un errore nella selezione dei metodi. Tutti i risultati derivano dalla nuova esecuzione integrale. I controlli verificano le 60 combinazioni, l’assenza di ripasso, le previsioni, i saldi, le attivazioni delle protezioni e i profili CPM01. Gli intervalli sono descrittivi su cinque semi appaiati. I risultati riguardano il modello sintetico FG e l’energia GPU misurata con NVML. Non stimano il consumo alla presa o le prestazioni di Theta-200M.

Per rigenerare statistiche, tre CSV e grafico dai registri, confrontarli byte per byte e verificare i punteggi CPM01, eseguire dalla radice con Python 3.12 e NumPy 2.5.5.

~~~shell
python SPEACE-WSNE-22/replica.py
~~~

Una nuova raccolta richiede Windows, PyTorch 2.9.1+cu128, GPU CUDA con contatore NVML cumulativo e CPM01 con il digest in [hardware.json](hardware.json). Le misure e le decisioni basate sul saldo possono variare.

~~~powershell
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-22/replica.py --cpm (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
~~~

[Esperimento](esperimento22.py) · [Registro](sequenze.jsonl) · [Analisi](analisi.py) · [Consultazione](consultazione.py) · [Filtro](filtro.py) · [Grafico](grafico.py) · [Replica](replica.py)

# SPEACE-WSNE-21 · Omeostasi energetica adattiva e conservazione selettiva

**SEL risparmia il 35,97% dell’energia GPU e chiude entro budget in 8 sequenze su 10.** Dedicare più passi alle competenze a rischio migliora il recupero dopo l’aggiornamento. Resta aperto il problema della conservazione prima dell’aggiornamento. Entrambi i criteri primari fissati prima della raccolta falliscono.

[Protocollo](protocollo.md) · [Metodo](metodo.md) · [1.850 cicli](cicli.csv) · [Statistiche appaiate](risultati.json) · [CPM01](cpm21.json) · [Registri originali](sequenze.jsonl)

![Spesa media, rispetto del budget e andamento del saldo nel seme 2401, flusso strutturato](costi.svg)

## Quanto costa il controllo

La RTX 3060 Laptop da 6 GB ha eseguito 50 sequenze di 37 cicli, 8.950 visite, 1.500 ritorni valutati e 4.800 episodi finali. Le quote ammontano a **173,218 J per sequenza** e dipendono dai profili della fase 20 consultati tramite CPM01. Il riferimento corrente REG24 consuma 261,156 J contro i 296,142 J del profilo precedente. Il risparmio confronta le misure NVML della stessa campagna. Le strategie usano FG, una piccola rete modulare sintetica. Nessuna estrapolazione a Theta-200M o al consumo alla presa.

| Strategia | J GPU per sequenza | Risparmio | Entro budget | Debito medio, J | Cicli oltre la rata | MSE globale |
|---|---:|---:|---:|---:|---:|---:|
| REG24 · 24 passi fissi | 261,156 | — | 0/10 | 44,415 | 98,33% | 0,004808 |
| META · regolazione della fase 20 | 150,382 | 42,42% | 9/10 | 1,430 | 45% | 0,005877 |
| OPEN · sola quota corrente | 159,303 | 39,00% | 7/10 | 0,561 | 49% | 0,006393 |
| HOME · quota e saldo NVML | 164,353 | 37,07% | 6/10 | 1,043 | 51% | 0,006271 |
| SEL · saldo e priorità selettiva | 167,220 | 35,97% | 8/10 | 0,421 | 55% | 0,006063 |

Il debito è la parte positiva della spesa cumulata che eccede le assegnazioni cumulate, mediata sui cicli 8–37. Usare un credito precedente può far superare la rata corrente senza andare in debito. META ottiene il miglior punteggio CPM01 e la minore spesa media. Tuttavia, in IID la MSE al ritorno cresce di 0,00584, oltre il limite di 0,005. Nessuna strategia supera il filtro congiunto di spesa e qualità per ambiente.

## Il saldo migliora la regolazione?

**HOME non supera il criterio omeostatico.** Il saldo cambia il limite degli arresti ordinari in 19,1 cicli su 37. Lo scostamento assoluto medio dal saldo zero scende da 13,82 J con OPEN a 11,02 J con HOME. Il debito medio aumenta invece di 0,483 J [−0,151, +1,420]. HOME lo riduce soltanto in un seme su cinque. Il protocollo richiedeva una riduzione del 10% e almeno tre vittorie. Avvicinarsi allo zero consumando parte del credito può lasciare meno margine nelle successive fasi di scarsità.

| Rata per ciclo | Assegnati | OPEN | HOME | SEL |
|---|---:|---:|---:|---:|
| 40% | 3,309 J | 3,639 J | 4,077 J | 4,179 J |
| 50% | 4,136 J | 4,311 J | 4,397 J | 4,548 J |
| 65% | 5,377 J | 4,831 J | 4,659 J | 4,644 J |

## Conservazione e riapprendimento

| Strategia | MSE al ritorno STR | MSE al ritorno IID | Dopo la visita di ritorno | Sospese prima / dopo il rientro | Esame bilanciato |
|---|---:|---:|---:|---:|---:|
| REG24 | 0,05644 | 0,06279 | 0,00101 | 0,01904 / 0,01730 | 0,02819 |
| META | 0,05618 | 0,06863 | 0,00355 | 0,02133 / 0,01900 | 0,03001 |
| OPEN | 0,06144 | 0,05878 | 0,00348 | 0,02106 / 0,01781 | 0,02783 |
| HOME | 0,06032 | 0,05904 | 0,00363 | 0,02106 / 0,01781 | 0,03037 |
| SEL | 0,06369 | 0,06407 | 0,00276 | 0,02236 / 0,01752 | 0,02868 |

**SEL non supera il criterio congiunto.** Il risparmio del 35,97% [33,43%, 38,79%] supera il 30% richiesto. Rispetta anche la soglia di otto sequenze entro budget, l’aumento massimo della MSE globale e il margine in IID. Tutte le strategie raggiungono 300 successi su 300 ritorni dopo la visita, con MSE entro 0,05. Restano due limiti.

- In STR l’errore al ritorno prima dell’aggiornamento aumenta di 0,00724 rispetto a REG24, oltre il margine di 0,005.
- Al rientro delle due competenze sospese SEL migliora rispetto a HOME in quattro semi, ma la differenza media è +0,00130 [−0,00069, +0,00478]. Il criterio sulla media fallisce. Riservare lavoro al rientro è tardivo per prevenire una perdita già avvenuta.

SEL riserva 24 passi in media a 28,7 visite per sequenza. Dopo le visite di ritorno riduce la MSE rispetto a HOME in tutti i semi, con differenza media −0,00087 [−0,00137, −0,00042]. Nei cambi giudicati inattesi la MSE successiva scende da 0,00383 a 0,00267. Gli eventi classificati come inattesi possono differire tra strategie. Le due osservazioni sostengono un vantaggio nel riapprendimento. Per verificare la prevenzione dell’oblio servirebbe intervenire prima dell’assenza o durante la stabilizzazione, mantenendo separato il costo di tale intervento.

Gli intervalli sono descrittivi, con 10.000 ricampionamenti appaiati di cinque semi e i due flussi insieme. Un’unica sessione hardware e cinque semi limitano la generalizzabilità. Le soglie sono applicate alle stime puntuali.

## Replica

Dalla radice del repository con Python 3.12 e NumPy 2.5.5, il comando seguente rigenera le statistiche, il CSV e il grafico in una directory temporanea, confronta i file byte per byte e verifica i punteggi registrati.

~~~shell
python SPEACE-WSNE-21/replica.py
~~~

Per una nuova raccolta usare Windows, PyTorch 2.9.1+cu128, una GPU CUDA con contatore NVML cumulativo e CPM01 con il digest in [hardware.json](hardware.json). Le misure fisiche e le decisioni dipendenti dal saldo possono cambiare.

~~~powershell
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-21/replica.py --cpm (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
~~~

[Simulazione](esperimento21.py) · [Analisi](analisi.py) · [Consultazione](consultazione.py) · [Filtro](filtro.py) · [Grafico](grafico.py) · [Replica](replica.py)

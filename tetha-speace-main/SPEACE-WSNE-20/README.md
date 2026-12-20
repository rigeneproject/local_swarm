# SPEACE-WSNE-20 · Metacognizione adattiva ed economia energetica globale

**META ha ridotto del 43,68% l’energia GPU dei 37 cicli completi** rispetto a REG24. Rispetta i margini di qualità nella media dei due ambienti. In quello strutturato la MSE al ritorno cresce di 0,00804, oltre il margine di 0,005. Quando serve proteggere il ritorno in entrambi gli ambienti, REG-A offre un compromesso più prudente. L’arbitraggio predittivo ARB manca il criterio sul flusso casuale.

[Protocollo](protocollo.md) · [Metodo e limiti](metodo.md) · [1.850 cicli](cicli.csv) · [Risultati e intervalli](risultati.json) · [Proposte CPM01](cpm20.json) · [Registri originali](sequenze.jsonl)

![Consumo cumulativo e precisione delle cinque strategie](costi.svg)

## Cinque strategie sulla RTX 3060 Laptop da 6 GB

Dieci sequenze per strategia, ciascuna di 37 cicli e 179 visite. Campagna di 50 traiettorie, 8.950 visite, 1.500 ritorni valutati e 4.800 episodi finali. I valori sono medie per traiettoria o per evento. Il risparmio confronta i totali misurati da NVML con REG24.

| Strategia | J GPU | Risparmio | Secondi | Passi | MSE globale | MSE al ritorno | MSE dopo la visita |
|---|---:|---:|---:|---:|---:|---:|---:|
| REG24 · sforzo fisso | 296,142 | — | 12,12 | 4.296 | 0,003980 | 0,054172 | 0,000793 |
| REG-A · arresto sui recuperi | 253,406 | 14,43% | 10,44 | 3.744 | 0,004256 | 0,053710 | 0,003265 |
| CAL-A · fiducia corretta | 255,312 | 13,79% | 10,53 | 3.750,4 | 0,004266 | 0,055221 | 0,003287 |
| ARB · scelta tra REG e CAL | 246,213 | 16,86% | 10,14 | 3.750,4 | 0,004266 | 0,055221 | 0,003287 |
| META · regolazione con CPM01 | 166,791 | 43,68% | 6,90 | 2.186,4 | 0,005067 | 0,054804 | 0,003621 |

Tutte le strategie ottengono 300 successi su 300 ritorni dopo la visita, con soglia MSE 0,05. Le quattro adattive superano il criterio aggregato sui valori medi. ARB e CAL-A hanno gli stessi passi medi e la stessa precisione osservata. La differenza fra i loro consumi può riflettere la variabilità della sessione. Ogni combinazione è misurata una volta.

### Il compromesso di META

Sulle dieci sequenze appaiate il consumo passa da 2.961,420 a 1.667,912 J, con 1.293,508 J risparmiati. META consuma meno in tutte e dieci. L’intervallo descrittivo al 95% del risparmio è 40,31–47,07%, con ricampionamento di cinque semi. Il risparmio è 43,59% in STR e 43,78% in IID. La campagna delle cinque strategie totalizza 12.178,639 J nelle finestre misurate.

- **Precisione media.** La MSE globale cresce di 0,00109 [0,00066, 0,00137]. La MSE al ritorno cresce di 0,00063 [−0,00954, 0,01091]. Questo intervallo include aumenti oltre il margine. Cinque semi non bastano a dimostrare equivalenza.
- **Dipendenza dall’ambiente.** Al ritorno in STR la MSE passa da 0,04254 a 0,05058. In IID scende da 0,06581 a 0,05903. REG-A raggiunge rispettivamente 0,04501 e 0,06241.
- **Conservazione.** Al rientro delle due funzioni sospese la MSE sale da 0,00905 a 0,01174. Nell’esame bilanciato finale passa da 0,02916 a 0,02905. Fuori dominio passa da 0,15503 a 0,15853.
- **Costo dei controlli.** META estende il controllo a 96,2 visite ordinarie per traiettoria e si ferma a zero passi in 79,8 visite complessive. Valuta in media 14.131 esempi aggiuntivi, contro 3.757 di REG-A. Le etichette sono sintetiche.

CPM01 ha fornito a META le stime iniziali dalle misure di WSNE-19. Nella consulenza a posteriori sui profili completi, META prevale sia per punteggio diretto sia con filtro aggregato di qualità. Le scelte di arresto e il filtro sono implementati nell’esperimento. La misura fisica proviene dal contatore NVML della GPU intera. Include le attese, la generazione dei dati durante la sequenza, i trasferimenti e i test di ciclo. Restano esclusi riscaldamento, esame finale separato, scrittura dei log e consumi degli altri componenti. Queste prove riguardano FG, senza estrapolazioni a Theta-200M.

## Quando fidarsi della ricorrenza

| Brier sui cicli 8–37 | STR strutturato | IID casuale |
|---|---:|---:|
| REG24 | 0,13926 | 0,25497 |
| REG-A | 0,14905 | 0,25497 |
| CAL-A | 0,17484 | 0,22418 |
| ARB | 0,15596 | 0,23605 |
| META | 0,15090 | 0,23605 |

Il criterio richiede che ARB resti entro 0,01 dal migliore tra REG-A e CAL-A in ciascun ambiente. La distanza è 0,00692 in STR e 0,01187 in IID. ARB usa REG nel 54% dei cicli valutati in STR e nel 10,67% in IID. Dunque la scelta varia con l’esperienza, ma nelle sequenze casuali la previsione uniforme (0,22222) resta migliore. Ogni strategia osserva la storia prodotta dal proprio apprendimento.

## Replica

Dalla radice del repository, con Python 3.12 e NumPy 2.5.5, il comando seguente rigenera risultati, CSV e figura in una directory temporanea, confronta i file byte per byte e verifica i punteggi CPM01 registrati.

~~~shell
python SPEACE-WSNE-20/replica.py
~~~

Per una nuova campagna usare Windows, PyTorch 2.9.1+cu128, una GPU CUDA con contatore NVML cumulativo e una copia locale di CPM01 con il digest in [hardware.json](hardware.json). Le misure fisiche variano fra sessioni.

~~~powershell
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-20/replica.py --cpm (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
~~~

[Esperimento](esperimento20.py) · [Controlli e statistiche](analisi.py) · [Consultazione](consultazione.py) · [Grafico](grafico.py) · [Replica](replica.py)

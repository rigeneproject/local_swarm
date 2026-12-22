# digital_dna_brain

Progetto sperimentale avviato il 22/12/2026. Due scopi:

1. costruire un piccolo essere vivente digitale: un genoma simulato che regola e costruisce un cervello di pochi neuroni, dentro un corpo semplice in un ambiente grafico;
2. osservare il comportamento e l'utilità dello swarm, a cui vengono sottoposti i punti problematici e la ricerca di idee.

## Regole della cartella

- Il progetto è studiato e scritto da Claude con il Moderatore.
- Lo swarm può **leggere** questa cartella e non può modificarla: è fuori dalla cartella di lavoro `workspace/`, l'unica in cui i suoi strumenti scrivono.
- Le domande per lo swarm stanno in `domande/`; le risposte, copiate da Claude, restano accanto alla domanda con costo e valutazione.

## Stato dell'arte (verificato sul web il 22/12/2026)

| Lavoro | Che cosa simula | Che cosa ha dimostrato | Limite |
|---|---|---|---|
| OpenWorm (dal 2011), con c302 e Sibernetic | *C. elegans*: 302 neuroni, muscoli, corpo in un fluido | Il nuoto e lo strisciare emergono da neuroni, muscoli e fisica del corpo | Nel 2018 gli autori dicono che manca ancora molto; l'emulazione completa non è stata raggiunta |
| Cellula minima JCVI-syn3A, Università dell'Illinois (Cell, marzo 2026) | Una cellula intera in 4D: 493 geni, espressione genica, metabolismo, crescita, divisione | Il ciclo cellulare simulato dura entro 2 minuti da quello reale; ogni replica è diversa per effetto del caso | 6 giorni di calcolo per un ciclo, 15.000 ore GPU su un supercomputer per 50 simulazioni |
| Moscerino virtuale: Eon Systems, Janelia, FlyGM di Tsinghua (2026) | Connettoma del moscerino (circa 139.000 neuroni) collegato a un corpo in MuJoCo | Il corpo cammina e si pulisce le antenne | La rete viene molto rimodellata dall'addestramento: il comportamento è fedele, la biologia no (critica su eLife, 2026) |
| Evo 2 e State, Arc Institute | Modelli di AI su DNA (9.300 miliardi di nucleotidi) e su cellule (170 milioni di cellule) | Prevedono l'effetto di mutazioni e perturbazioni | Sono modelli statistici, non simulano i meccanismi |

Nessuno di questi lavori unisce in un solo modello un genoma che funziona e un cervello che controlla un corpo: è lo spazio in cui si colloca questo progetto, a scala molto ridotta.

Fonti:
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6158220/
- https://chemistry.illinois.edu/news/2026-03-09/team-simulates-living-cell-grows-and-divides
- https://www.theregister.com/2026/03/16/digital_fruit_fly_brain_model/
- https://singularityhub.com/2026/11/30/scientists-wired-a-digital-fruit-fly-brain-to-a-body-and-took-it-for-a-walk/
- https://arxiv.org/abs/2602.17997
- https://arcinstitute.org/news/virtual-cell-model-state
- https://arcinstitute.org/news/evo-2-one-year-later

## Fattibilità su questo PC (32 GB di RAM, RTX 5070 con 12 GB)

- Fattibile: una rete di regolazione genica di decine o centinaia di geni (equazioni differenziali o simulazione stocastica), un cervello da poche decine a qualche migliaio di neuroni a soglia o di tipo Hodgkin-Huxley, un corpo 2D e un ambiente semplice, con grafica in tempo reale. Oggi basta Python senza librerie, NumPy servirà solo con molti più neuroni; la GPU non serve fino a decine di migliaia di neuroni.
- Non fattibile: il dettaglio molecolare della cellula minima (richiede un supercomputer) e la chimica reale del DNA.
- Foglio di calcolo: adatto a mostrare le formule di un gene o di un neurone passo per passo; per l'organismo intero e la grafica serve Python.

## Scelte del Moderatore (22/12/2026)

- Interessano solo i meccanismi macro di DNA (genoma, epigenoma) e cervello (neuroni, sinapsi, aree) e la loro interazione, non il dettaglio molecolare.
- Si parte da geni astratti e pochi neuroni; la complessità cresce in modo graduale e controllato.
- Lo swarm si consulta solo per problemi o idee su aspetti limitati.

Obiettivo, modello, livelli, task, criteri e risultati sono in [DOCUMENTO.md](DOCUMENTO.md).

## Genomi

| File | Che cos'è |
|---|---|
| `genomi/l1.json` | Primo organismo, 8 geni |
| `genomi/l1_1.json` | Come L1, marca epigenetica costante a 0,6 |
| `genomi/l1_2.json` | Senza FRENO, 7 geni, marca costante a 0,4: è la base per L2 |

## Comandi

Dalla cartella `digital_dna_brain`, senza librerie da installare:

```powershell
..\.venv\Scripts\python.exe -X utf8 test\test_l1.py
```

```powershell
..\.venv\Scripts\python.exe -X utf8 esperimento.py calibra
```

```powershell
..\.venv\Scripts\python.exe -X utf8 esperimento_l1_1.py calibra
```

```powershell
..\.venv\Scripts\python.exe -X utf8 esperimento_db07.py prova
```

La prova DB-07 dura circa 5 minuti e usa quasi tutto il processore. Le prove si rifiutano di partire se il codice è cambiato: L1 si ripete dal commit `b7e5717`, L1.1 dal commit `57ea3f5`.

```powershell
..\.venv\Scripts\python.exe -X utf8 vista\genera.py
```

L'ultimo comando riscrive `vista\organismo_l1.html`, che si apre con un doppio clic.

# digital_dna_brain

Progetto sperimentale avviato il 22/12/2026. Due scopi:

1. costruire un piccolo essere vivente digitale: un genoma simulato che regola e costruisce un cervello di pochi neuroni, dentro un corpo semplice in un ambiente grafico;
2. osservare il comportamento e l'utilità dello swarm, a cui vengono sottoposti i punti problematici e la ricerca di idee.

## Regole della cartella

- Il progetto è studiato e scritto da Claude con il Moderatore.
- Lo swarm può **leggere** questa cartella e non può modificarla: è fuori dalla cartella di lavoro `workspace/`, l'unica in cui i suoi strumenti scrivono.
- Le domande per lo swarm stanno in `domande/`; le sue risposte arrivano in `workspace/` e vengono valutate prima di entrare qui.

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

- Fattibile: una rete di regolazione genica di decine o centinaia di geni (equazioni differenziali o simulazione stocastica), un cervello da poche decine a qualche migliaio di neuroni a soglia o di tipo Hodgkin-Huxley, un corpo 2D e un ambiente semplice, con grafica in tempo reale. Bastano Python e NumPy; la GPU non serve fino a decine di migliaia di neuroni.
- Non fattibile: il dettaglio molecolare della cellula minima (richiede un supercomputer) e la chimica reale del DNA.
- Foglio di calcolo: adatto a mostrare le formule di un gene o di un neurone passo per passo; per l'organismo intero e la grafica serve Python.

## Proposta di architettura (da discutere)

1. **Genoma**: una stringa di basi con geni, promotori e siti di regolazione; trascrizione e traduzione come cinetica semplificata; mutazione e copia.
2. **Sviluppo**: l'espressione dei geni decide quanti neuroni nascono, come si collegano e con quali parametri.
3. **Cervello**: da 10 a 300 neuroni a soglia con sinapsi plastiche; l'attività dei neuroni può a sua volta accendere o spegnere geni.
4. **Corpo e ambiente**: un corpo 2D con sensori (cibo, contatto) e muscoli, in un mondo con cibo ed energia.
5. **Vista grafica**: il DNA con i geni attivi, i neuroni che scaricano e l'organismo che si muove, nello stesso schermo.

## Domande aperte

- Quale livello di dettaglio del DNA: basi vere con codice genetico, oppure geni astratti con soli parametri?
- Un solo organismo che vive e impara, oppure una popolazione che evolve?
- Quale misura dice che l'organismo «funziona»: sopravvivenza, energia raccolta, comportamento riconoscibile?

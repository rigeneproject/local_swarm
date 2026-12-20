# SIK-CPM-01 · Prototipo indipendente 0.1

Il modulo suggerisce dove eseguire un singolo compito già definito. Funziona offline su Python 3.12 con la sola libreria standard. Nessuna connessione, esecuzione remota, modifica al kernel o installazione di modelli.

## Prova in PowerShell

Aprire il terminale nella cartella CPM01 estratta e lanciare

```powershell
python cpm.py --demo
python -m unittest -v
python benchmark.py
```

La demo usa un orologio fittizio a 1000 secondi. Il notebook libero precede il desktop occupato. Il file results.csv contiene le medie di riferimento. Per dati propri duplicare example.json come snapshot.json, impostare mode a "bounded" alla radice e usare `python cpm.py snapshot.json`. Senza --demo servono timestamp Unix in secondi raccolti insieme alla telemetria, vecchi al massimo 30 secondi. Una copia invariata restituisce DEFER.

## Contratto con il sistema ospitante

- Preparare localmente allowed come elenco di triple [worker, modello, ruolo] già autorizzate. Ogni id identifica un esecutore univoco. Ricavare local, veto e allowed da configurazione fidata, mai dal modello o da un peer. Il JSON è un ingresso locale fidato, privo di autenticazione.
- Passare free_mib effettivamente liberi ed extra_mib incrementali, inclusi contesto e margine. wait_s stima la coda. Non contare due volte la memoria della stessa GPU. Serializzare le decisioni e aggiornare le prenotazioni nell’host prima della proposta successiva.
- Per ciascun ruolo impostare profili iniziali con secondi di servizio, joule per lavoro e probabilità di successo tra 0 e 1. I nomi di macchina e modello nella demo sono illustrativi. Usare classi di lavoro omogenee per dimensione del contesto e budget.
- DEFER, eccezioni o dati mancanti richiedono sospensione e nuova valutazione. PROPOSAL è un suggerimento privo di autorità. Prima dell'uso l’host deve rivalidare il gate SIK, trattato, consenso, veto e risorse, registrare l’esito nel proprio ledger e gestire le revoche. Non inviare direttamente questo JSON come envelope SIK.
- Iniziare in osservazione parallela alle scelte correnti. Per q_speace usare soltanto un eventuale verdetto esterno già validato. Nessuna memoria cognitiva condivisa. Per disattivare il prototipo basta rimuovere la chiamata nell’host.

## Collegamento a local_genAIagentic_swarm

Mettere cpm.py accanto allo script chiamante e mantenere memory nel processo locale. Esempio nel chiamante con snapshot aggiornato e un ChatStats nuovo per ogni lavoro.

```python
import cpm
memory = {}
snapshot["memory"] = memory
snapshot["mode"] = "bounded"
proposal = cpm.run(snapshot)

# A lavoro terminato, usare il nodo realmente scelto dall'host.
def record(actual_node, role, stats, passed_tests, measured_joules=None):
    event = cpm.observation(stats, passed_tests, measured_joules)
    cpm.learn(memory, actual_node, role, event)
```

ChatStats.total_seconds rappresenta il tempo riportato da Ollama. Per sessioni con più chiamate aggregare il tempo reale di servizio e i token prima di aggiornare. Il verdetto booleano deve derivare da test sul contenuto, includendo i fallimenti. L'energia richiede uno strumento esterno. Se manca, resta la stima precedente. La memoria è un dizionario JSON serializzabile, volatile per impostazione predefinita. Il chiamante può salvarlo localmente e ricaricarlo nel campo memory. Azzerarlo dopo cambi di hardware o versione del modello.

## Scelte sperimentali e limiti

fixed sceglie il primo candidato ammesso. load minimizza coda più servizio stimato. adaptive massimizza qualità / (1 + secondi totali / 30 + joule / 3000). bounded applica anche max_eta_s alla previsione. La scadenza reale può essere superata. Le scale sono euristiche modificabili. Per ogni terna la media mobile assegna peso 0,25 al campione nuovo dopo il primo e sostituisce gradualmente il profilo iniziale nei primi cinque esiti. Nessuna esplorazione automatica. Le scelte possono favorire il nodo più osservato.

benchmark.py riproduce 30 semi da 0 a 29 con 240 arrivi ogni 8 secondi per seme e modalità. Due code seriali, rallentamento temporaneo del desktop e cambio artificiale delle probabilità di successo a metà sequenza. Stessi esiti potenziali per tutti i metodi, feedback dopo il completamento. Il simulatore attende lo svuotamento delle code e interrompe la prova in caso di DEFER. Il p95 è la media dei percentili per seme. Energia sintetica pari a secondi attivi per 180 o 80 W, esclusi inattività, rete e costi di coordinamento. Il caso fisso concentra il carico su un solo nodo. La prova illustra il comportamento sotto queste ipotesi e non misura prestazioni hardware. Per una verifica reale alternare le modalità sugli stessi compiti, misurare alla presa, contare rinvii, errori, scadenze mancate e risultati corretti per kWh.

## Origine

Ricostruzione funzionale da descrizioni pubbliche. Algoritmo, costanti e prove originali. Nessun accesso al codice interno di Arbor. Il prototipo opera a livello di compito, senza partizionamento dei tensori, trasferimento della KV cache, runtime Kubernetes o rilevamento automatico delle risorse.

- [Callosum · Specialisation](https://www.callosum.com/blog/arbor-specialisation)
- [Callosum · Shared world model](https://www.callosum.com/blog/arbor-world-model)
- [Callosum · Continuous adaptation](https://www.callosum.com/blog/arbor-adaptation)
- [SIK](https://github.com/rigeneproject/Speace_Integration-Kernel_-SIK-)
- [Interfaccia Ollama](https://github.com/rigeneproject/local_genAIagentic_swarm/blob/main/ollama_dialogue/ollama.py)

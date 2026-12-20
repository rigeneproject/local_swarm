# SPEACE-WSNE-23 · Metaplasticità causale e consolidamento reversibile

**STEP è il candidato più promettente per la prossima verifica.** Riservare 24 passi sulle visite candidate senza aggiungere una nuova protezione ha ridotto del 9,92% la MSE prima del rientro rispetto a SEL, con quattro vittorie su cinque semi. L’energia GPU è diminuita del 40,71% rispetto a REG24. Il risultato su STEP è esplorativo. Il criterio primario fissato per AUTO fallisce.

[Protocollo](protocollo.md) · [Metodo](metodo.md) · [Diagnosi locale](diagnosi.csv) · [Statistiche](risultati.json) · [Costi per ciclo](cicli.csv) · [Assenze](assenze.csv) · [Proposte CPM01](cpm23.json)

![Conservazione prima del rientro e consumo GPU delle cinque configurazioni e del controllo](costi.svg)

## Quale intervento conserva meglio le competenze?

La misura primaria valuta differenza assoluta e seno alla fine del terzo ciclo di assenza, prima di ogni aggiornamento nel ciclo di ritorno. Ogni strategia affronta 78 sospensioni complete nelle dieci sequenze. Medie per sequenza, poi per seme. Valori inferiori della MSE indicano maggiore precisione.

| Strategia | MSE all’uscita | Prima del rientro | Dopo il recupero | J GPU per sequenza | Risparmio su REG24 | Entro budget |
|---|---:|---:|---:|---:|---:|---:|
| SEL · riferimento | 0,008638 | 0,008581 | 0,008231 | 121,172 | 42,23% | 10/10 |
| STEP · passi preventivi | 0,007840 | **0,007730** | 0,007570 | 124,351 | 40,71% | 9/10 |
| LOCK · protezione aggiuntiva | 0,015241 | 0,014817 | 0,013539 | 135,310 | 35,49% | 9/10 |
| REV · intervento congiunto reversibile | 0,009051 | 0,009046 | 0,008661 | 138,455 | 33,99% | 8/10 |
| AUTO · scelta autonoma dei rami | 0,009150 | 0,009033 | 0,008678 | 130,622 | 37,72% | 10/10 |
| REG24 · controllo strumentale | 0,008323 | 0,007995 | 0,008009 | 209,749 | — | 0/10 |

STEP migliora rispetto a SEL di 0,000852 sulla MSE prima del rientro, con differenza appaiata −0,000852 [−0,001560, −0,000143]. LOCK peggiora del 72,66% in media e perde in tutti i semi, +0,006235 [0,003817, 0,008654]. La differenza è già presente all’uscita. Nessuna strategia mostra una crescita media dell’errore durante l’assenza. Il risultato riguarda soprattutto la precisione con cui si entra nella sospensione. La prova non dimostra che STEP rallenti l’oblio su assenze lunghe.

STEP impone più lavoro nelle singole visite candidate in cui SEL si fermerebbe prima. Sull’intera sequenza esegue in media 2.168 passi operativi contro 2.214,4 di SEL. L’andamento successivo del saldo, delle decisioni e degli errori cambia tra strategie. Dal confronto longitudinale non si può attribuire la differenza di consumo al costo di un singolo passo.

## Che cosa rivela la prova controllata?

Nei 171 confronti locali, ciascun metodo reversibile parte dallo stesso stato per costruire quattro alternative. Una copia di ogni alternativa esegue quattro passi Adam sui ricordi di altre funzioni attive, senza ripasso delle sospese. Si confrontano gli errori prima e dopo questa perturbazione. Nella tabella, un effetto positivo indica un peggioramento della perdita diagnostica.

| Prove | Numero | Effetto dei passi | Effetto dell’ancora | Interazione |
|---|---:|---:|---:|---:|
| REV · tutte | 82 | −0,000090 | +0,000227 | −0,000051 |
| REV · passi realmente diversi | 6 | −0,000927 | +0,000568 | −0,000612 |
| AUTO · tutte | 89 | −0,000065 | +0,000201 | −0,000032 |
| AUTO · passi realmente diversi | 8 | −0,000672 | +0,000228 | −0,000033 |

L’ancora aggiuntiva peggiora in media la perdita locale in REV [0,000047, 0,000407] e AUTO [0,000063, 0,000340]. L’intervallo dell’effetto dei passi include zero in entrambe le configurazioni. In 157 prove su 171 la visita SEL raggiungeva già 24 passi. I due sottogruppi con passi diversi includono solo tre semi ciascuno. L’evidenza sul costo della protezione è quindi più solida di quella sul beneficio causale dei passi. Il risultato è limitato alla perturbazione simulata e alla penalità provata.

### Decisioni e annullamenti

- REV ha mantenuto SEL in 73 prove su 82 e adottato l’intervento congiunto nelle altre 9.
- AUTO ha individuato 100 candidature. Ha saltato 11 prove, mantenuto SEL in 80 delle 89 eseguite e scelto una volta i soli passi, sei volte la sola ancora e due volte entrambi gli interventi.
- Nessuna delle otto ancore scelte da AUTO era ancora presente all’inizio di una delle 78 assenze complete. La regola di accettazione locale non ha quindi garantito copertura nel momento richiesto. Le decisioni e le prove precedenti possono comunque aver modificato la traiettoria.

Nelle 171 prove lo stato del ramo SEL ha superato il confronto con l’istantanea conservata. La [verifica indipendente](verifica_rifiuto.py) ha forzato un rifiuto a zero e otto passi. Dopo la visita lo stato operativo è identico a SEL diretto, inclusi pesi, memorie, mappe, ancore e regolatori. Una mutazione deliberata della memoria è stata rilevata. Nella prima verifica separata il confronto esatto dell’intero oggetto ha segnalato una differenza nella sola telemetria di torch.bincount su CUDA. Il test applica a quel dato, mai usato per decidere, una tolleranza assoluta di 0,000001. Gli scarti misurati sono inferiori a 0,00000001. Tutti gli altri confronti restano esatti.

## Valutazione complessiva e limiti

AUTO risparmia il 37,72% [32,53%, 43,64%] dell’energia GPU rispetto a REG24, rispetta il budget dieci volte e aumenta la MSE globale di 0,000201 rispetto a SEL, entro il margine. Tuttavia la MSE prima del rientro aumenta del 5,27% invece della riduzione minima del 5%. AUTO vince solo in due semi. La differenza è +0,000452 [−0,001089, +0,002319]. In STR l’incremento di MSE al cambio delle tre funzioni variabili è +0,005288, oltre il limite di +0,005. In IID è +0,001693. Tutti i metodi conseguono 300 successi su 300 cambi dopo la visita.

Il costo medio di AUTO supera SEL di 9,45 J [3,27, 13,78] a sequenza, includendo prove e scarti. È la differenza fra due politiche complete. CPM01 assegna il miglior punteggio diretto a SEL. Solo STEP supera il filtro descrittivo ereditato rispetto a REG24. La graduatoria usa il campione misurato e richiede una verifica su semi indipendenti.

La sessione comprende 60 sequenze, 2.220 cicli, 9.672 visite operative e 5.760 episodi finali a pesi congelati. Cinque semi appaiati, intervalli bootstrap descrittivi al 95%. Il budget medio è 159,106 J. Il consumo è quello della GPU RTX 3060 Laptop da 6 GB nella finestra di apprendimento FG, incluse le copie. Restano fuori il consumo alla presa, la CPU e l’eventuale applicazione a Theta-200M.

## Replica

Dalla radice del repository con Python 3.12 e NumPy 2.5.5, il comando verifica i profili CPM01 salvati e rigenera statistiche, quattro CSV e figura in una directory temporanea, con confronto byte per byte.

~~~shell
python SPEACE-WSNE-23/replica.py
~~~

Con Windows, PyTorch 2.9.1+cu128, GPU CUDA con contatore NVML cumulativo e CPM01 con il digest in [hardware.json](hardware.json), il primo comando verifica separatamente il rifiuto. Il secondo esegue una nuova campagna completa. La telemetria fisica e le decisioni basate sul saldo possono variare.

~~~powershell
$cpm = Join-Path $HOME "Desktop/GenAI Lab/CPM01"
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-23/verifica_rifiuto.py $cpm
& .venv-wsne/Scripts/python.exe SPEACE-WSNE-23/replica.py --cpm $cpm
~~~

[Simulazione](esperimento23.py) · [Registro](sequenze.jsonl) · [Analisi](analisi.py) · [Diagnosi](diagnosi.py) · [Consultazione](consultazione.py) · [Filtro](filtro.py) · [Replica](replica.py)

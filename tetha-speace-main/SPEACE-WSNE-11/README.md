# SPEACE-WSNE-11 · Neuroplasticità gerarchica e consolidamento differenziato

**Mantengo FG come riferimento quando l’identità della funzione è disponibile.** Con assegnazione fissa e SI globale, la MSE media durante i cambiamenti è 0,00538 e quella al rientro è 0,01214. Tutte le 90 sostituzioni di regola persistono fino alla visita successiva. Nella rete dinamica nessuna delle tre regolazioni differenziate principali soddisfa tutti i criteri fissati.

## Quale protezione incide di più?

![Effetti medi di ciascuna protezione con intervalli al 95%](effetti.svg)

Nelle otto reti dinamiche con protezioni accese o spente, per ogni blocco si confrontano le quattro coppie che differiscono solo su quel blocco. Attivare la protezione dei moduli riduce in media la MSE al rientro di 0,07987 e la quota di cambi persistenti di 75,6 punti percentuali. Per il nucleo le riduzioni sono 0,07096 e 15,6 punti, per l’instradatore 0,04009 e 7,8 punti. I moduli ricevono anche la maggiore massa SI in D111. L’effetto per unità di penalità resta da isolare.

Il contesto conta. Proteggere solo l’instradatore porta la MSE al rientro da 0,21107 a 0,19865 e le sostituzioni da 90 a 89. Aggiungere la stessa protezione con nucleo e moduli già protetti porta la MSE da 0,08025 a 0,02781 e le sostituzioni da 12 a 3.

## Compromesso tra conservazione e adattamento

| Configurazione | MSE globale | MSE al rientro | Persistenti /90 | MSE esterna |
|---|---:|---:|---:|---:|
| D111 · SI piena | 0,02030 | 0,02781 | 3 | 0,24759 |
| D1w1 · moduli attenuati | 0,01944 | 0,04253 | 62 | 0,22786 |
| D1ww · moduli e instradatore attenuati | 0,01926 | 0,03950 | 68 | 0,22358 |
| Dw1w · nucleo e instradatore attenuati | 0,01950 | 0,03252 | 13 | 0,23100 |
| Dwww · attenuazione uniforme | 0,01880 | 0,04294 | 72 | 0,21811 |
| FG · fissa globale | 0,00538 | 0,01214 | 90 | 0,16154 |
| FL · fissa locale | 0,00883 | 0,02794 | 90 | 0,14176 |
| F1w · fissa con moduli attenuati | 0,00560 | 0,01244 | 90 | 0,14905 |

Il criterio richiede un calo della MSE globale di almeno il 10% rispetto a D111, almeno sette vittorie su dieci semi, un aumento al rientro entro 0,005 e almeno 81 sostituzioni persistenti. Tra le tre candidate, D1ww vince su otto semi ma migliora la media solo del 5,12%, aumenta l’errore al rientro di 0,01169 e raggiunge 68 sostituzioni. Dwww ottiene la MSE globale media più bassa tra le dinamiche. Gli intervalli delle differenze globali fra Dwww e le tre candidate includono zero.

Nelle reti fisse, F1w conserva tutte le sostituzioni e registra meno errore esterno di FG. La differenza globale F1w meno FG è +0,00022 con intervallo al 95% [−0,00004, +0,00047]. Il vantaggio medio di FG rimane incerto. FL ottiene il minimo errore esterno a costo di maggiore oblio. In D1w1 i moduli dominanti distinti sono in media 3,10 al ciclo 12. Questa diversificazione coesiste con appena 62 sostituzioni persistenti.

## Verifiche

Completate 480 traiettorie, 25920 visite, 622080 aggiornamenti e 76320 finestre di controllo. Verificati calendario, assenza di ripasso dei compiti sospesi, allarmi, maturazione, masse per blocco e coerenza dei test. I gradienti SI coincidono con la derivata della penalità esplicita per tutte le configurazioni. Sul seme 1301 con politica 51 i test di ciclo, esterni e di ablazione replicano i riferimenti D0, DG, DL, FG e FL di WSNE-10.

## Disegno sperimentale

[Protocollo fissato prima delle prove](protocollo.md) · [Misure complete](misure.md) · [Statistiche per seme](statistiche.json) · [Registro delle traiettorie](conferma.jsonl)

Ogni rete riceve due coordinate e cinque indicatori della funzione richiesta. La rete D combina cinque uscite con un instradatore lineare softmax. La rete F assegna un modulo a ciascuna funzione. Entrambe hanno 320 parametri nel nucleo e 4415 nei cinque moduli. D ha altri 40 parametri nell’instradatore.

Le posizioni dopo D indicano, in ordine, **nucleo, moduli, instradatore**. Il valore 1 mantiene la penalità SI di WSNE-10, w la riduce a un decimo, 0 la disattiva. Per esempio D1w1 attenua solo i moduli. F1w ha due posizioni perché manca il selettore appreso. FG applica SI globale alla rete fissa. DL e FL proteggono soltanto il modulo dominante di ciascun compito al consolidamento, rinormalizzando l’importanza locale come in WSNE-10. D010 protegge invece l’insieme dei cinque moduli senza rinormalizzazione locale.

La regola M3-D accumula importanza SI dopo tre acquisizioni consecutive con MSE di addestramento ≤ 0,04 e rilascia la mappa del compito in allarme. Per ciascun blocco si moltiplicano sia il coefficiente di richiamo sia il termine legato al riferimento dopo la normalizzazione globale. Così cambia la forza del vincolo e resta invariato il riferimento. Le mappe sono calcolate anche in D000 per mantenere confrontabile la strumentazione. Le intensità per blocco sono fisse durante la traiettoria, mentre mappe SI e memoria E2 si aggiornano con l’esperienza.

### Calendario e criteri

- 16 configurazioni × 10 semi (1401–1410) × 3 politiche E2 (51–53). Cinque ordini ruotati e cinque inversi. Le configurazioni condividono esempi nuovi e ordine entro seme.
- 12 cicli e 54 visite per traiettoria, con 512 esempi nuovi per visita e 24 aggiornamenti Adam a 0,01. Dopo la prima visita ogni lotto di 128 include 32 ricordi degli altri compiti disponibili.
- La somma normalizzata rimane stabile. Il prodotto si inverte dal ciclo 5. La media quadratica si inverte dal 6 al 9 e ritorna al ciclo 10. Differenza assoluta e seno sono sospesi dopo la quarta visita e riprendono all’ottava. I loro esempi vengono eliminati, portando la memoria da 100 a 60 elementi nella pausa.
- La MSE globale media i test delle cinque funzioni ai cicli 5–12, incluse le sospese. La MSE al rientro valuta le due sospese prima del rispettivo riaddestramento. L’oblio sottrae l’errore all’uscita da quello al rientro. I test usano 1024 punti interni e 1024 esterni al quadrato di addestramento.
- Una sostituzione persistente richiede MSE iniziale sulla vecchia regola ≤ 0,05. Dopo 24 passi e prima della visita successiva, la nuova MSE deve essere ≤ 0,05 e ridotta almeno del 75% rispetto all’inizio, mentre la vecchia deve aumentare di almeno 0,10. Sono 90 eventi per gruppo, correlati entro traiettoria.
- Gli intervalli al 95% usano 10000 ricampionamenti appaiati dei dieci semi dopo la media sulle tre politiche. Le prove sono esplorative e senza correzioni per confronti multipli.

### Limiti

La massa totale di protezione varia con i moltiplicatori e con la storia appresa. I confronti misurano il risultato di cambiare la forza SI di un blocco nell’intero sistema E2, incluse le conseguenti variazioni del ripasso. L’identità del compito è nota. I risultati riguardano reti matematiche in FP32 su CPU e non misurano direttamente Theta-200M o le prestazioni della RTX 3060.

## Riproduzione

Dalla radice di symbolic_math_lab in PowerShell, con l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5) e le fasi precedenti presenti nel repository. La scrittura esclusiva del registro richiede una directory nuova.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-11).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento11.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla dati, gradienti e replica dei riferimenti WSNE-10. [Esperimento](esperimento11.py) esegue le traiettorie. Per riprodurre le tabelle e la figura dai dati salvati, copiare conferma.jsonl nella directory nuova ed eseguire solo [analisi](analisi.py) e [grafico](grafico.py).

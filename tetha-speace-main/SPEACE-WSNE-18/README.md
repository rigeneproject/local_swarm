# SPEACE-WSNE-18 · Memoria temporale multiscala e riconoscimento dei regimi

**Il riconoscitore REG sfrutta le ricorrenze e migliora la scelta delle competenze da conservare nel flusso strutturato. Le due transizioni senza preavviso restano difficili da prevedere.** Entrambi i criteri primari fissati nel [protocollo](protocollo.md) sono superati. Manterrei MIX come riferimento nei flussi privi di regolarità.

[Misure e intervalli](misure.md) · [Calibrazione completa RTX](calibrazione.md) · [Statistiche per seme](statistiche.json) · [Traiettorie](conferma.jsonl)

![Probabilità assegnata alla funzione che cambierà, prima degli esempi del ciclo](regimi.svg)

## Previsione e riconoscimento

La previsione primaria usa le stesse trenta traiettorie MIX per ciascun flusso. Il Brier è la media sulle tre funzioni del quadrato della differenza fra probabilità prevista ed evento effettivo. Il riferimento uniforme vale 0,22222. Valori più bassi sono preferibili.

| Previsione | Strutturato | Casuale | Cicli delle due transizioni strutturate |
|---|---:|---:|---:|
| Memoria breve, 2 cicli | 0,24443 | 0,24603 | 0,30667 |
| Memoria media, 5 cicli | 0,21468 | 0,23730 | 0,34661 |
| Memoria lunga, 12 cicli | 0,22161 | 0,23193 | 0,34035 |
| Media delle tre scale | 0,22272 | 0,23471 | 0,32899 |
| EWMA di WSNE-17 | 0,24247 | 0,27280 | 0,47123 |
| REG | 0,13783 | 0,24817 | 0,40167 |

In STR, REG riduce il Brier del 43,16% rispetto alla media mobile esponenziale e del 38,11% rispetto alla media delle tre scale. Vince entrambi i confronti in dieci semi su dieci, oltre le soglie del 10% e di sette vittorie. Le differenze appaiate sono −0,10464 [−0,11382, −0,09516] e −0,08489 [−0,09423, −0,07539].

**Il momento della misura conta.** Nei cicli 18 e 28, quando il regime cambia, il Brier di REG sale a 0,40167. La prima identificazione corretta richiede in media 5,40 osservazioni nel primo periodo, 3,00 nella fase persistente e 5,73 al ritorno del periodo. In quest’ultima fase manca una volta su trenta, conteggiata come dieci cicli. La quota di etichette di regime corrette nelle tre fasi è rispettivamente 46%, 64% e 40,67%. Il 98,22% di identificazioni corrette della funzione cambiata in STR è una misura **successiva** all’osservazione degli esempi.

In IID, REG segnala una struttura nel 17,44% dei cicli benché la generazione sia casuale. Il Brier peggiora del 5,73% rispetto alla media delle scale. Prima di aumentare la fiducia in un motivo ripetuto, conviene verificare quanto spesso si riproduce su dati successivi.

## Allocazione sotto scarsità

| Politica | MSE al ritorno STR | Ritorni STR entro soglia /900 | MSE al ritorno IID |
|---|---:|---:|---:|
| MIX · costo, utilità, frequenza e recenza | 0,05960 | 621 | 0,06995 |
| PRED · frequenza esponenziale e danno | 0,06346 | 632 | 0,08412 |
| REG · scelta per regime | 0,05619 | 639 | 0,07028 |

REG riduce la MSE al ritorno in STR del 5,73% contro MIX con sette vittorie su dieci semi. La differenza è −0,00342 [−0,00622, −0,00086]. L’aumento della MSE globale è 0,00001 e quello al ritorno in IID è 0,00033. Entrambi sono entro il margine di 0,005. REG cambia la scelta di scarto rispetto a MIX nello stesso stato in 31 contese su 280 in STR e in una su 343 in IID. Le differenze sono calcolate prima dell’arrotondamento.

### Metodo e limiti

Tre politiche di allocazione, due flussi, dieci semi 2101–2110 e tre politiche E2 51–53. Sono 180 traiettorie di 37 cicli, 32220 visite, 5400 ritorni e 17280 episodi finali a pesi congelati. I test cognitivi sono su CPU. Gli intervalli descrittivi ricampionano diecimila volte i dieci semi appaiati dopo la media sulle politiche E2. Analisi esplorativa senza correzioni multiple.

Le funzioni note sono somma, prodotto, media quadratica, differenza assoluta e seno. Nei cicli 5–7 le prime tre passano una alla volta alla regola complementare in ordine permutato, le altre due vengono sospese senza ripasso. Nei cicli 8–37 una delle prime tre cambia a ogni ciclo. STR ripete un ordine di tre funzioni per dieci cicli, inverte una stessa funzione per dieci cicli e ricomincia il motivo iniziale per dieci cicli. IID estrae la funzione uniformemente a ogni ciclo. Le frequenze di visita delle funzioni attive restano costanti. Varia la richiesta di versioni alternative.

Prima di ogni ciclo il sistema registra tutte le previsioni. Dopo il ciclo identifica il cambio dalla maggiore MSE di supporto della versione attiva fra le prime tre funzioni, se supera 0,08. Le frequenze nelle finestre di 2, 5 e 12 cicli ignorano le osservazioni mancanti e aggiungono uno pseudoconteggio per classe. EWMA aggiorna separatamente ogni funzione con peso 0,35 sul segnale corrente. REG considera persistenti tre osservazioni consecutive uguali e cerca due ripetizioni esatte di un motivo non costante lungo da due a cinque cicli, preferendo il più breve. Se riconosce una struttura assegna 0,90 al prossimo esito atteso e 0,05 agli altri. Altrimenti combina in parti uguali la media delle tre scale e la previsione uniforme. L’algoritmo riconosce il motivo dalla finestra recente. Non dispone di un catalogo permanente di regimi o di segnali esterni anticipatori.

Come in WSNE-17 si mantengono 4735 pesi attivi e due posti da 883 pesi per le versioni inattive. Il tetto di 6501 esclude stati SI e Adam, metadati e tensori temporanei. La rete riceve 16 esempi etichettati per la selezione. La MSE al ritorno si misura dopo questa scelta e prima dei 24 passi Adam. Un successo richiede MSE ≤ 0,05. La MSE globale media i cicli 5–37 incluse le funzioni sospese. La politica REG usa MIX in incertezza. Quando deve allocare una copia, può già usare la richiesta corrente per proiettare il motivo sul ciclo successivo. Se trova una struttura usa 40% MIX e 60% probabilità prevista. Questa decisione è distinta dalla previsione registrata a inizio ciclo. Nessun uso del calendario reale da parte del controllore.

## Calibrazione completa con SI ed E2

**A 24 aggiornamenti fissi non emerge un risparmio energetico affidabile dal riuso della copia.** Le due serie sulla RTX 3060 Laptop contengono 216 visite ciascuna. Si accoppiano gli stessi stati e lotti, rimuovendo solo la copia nel controllo. Tutte le visite raggiungono MSE ≤ 0,05 sui punti di test dopo gli aggiornamenti. Per ciascuna serie si verificano 108 riusi e 108 nuove aperture. La penalità SI è attiva e ogni visita esegue tre finestre E2 con 32 ricordi per passo.

| Condizione | Con copia | Senza copia | Differenza energetica appaiata al 95% |
|---|---:|---:|---:|
| Simulazione CPU concorrente | 77,72 ms · 1,463 J | 79,85 ms · 1,480 J | −0,0178 J [−0,0928, +0,0696] |
| Simulazione CPU conclusa | 58,31 ms · 1,210 J | 59,86 ms · 1,213 J | −0,0037 J [−0,0807, +0,0539] |

La seconda serie è una verifica aggiuntiva decisa dopo la prima. L’ordine delle sessioni non è randomizzato. Temperature e carichi possono variare, quindi le differenze fra sessioni non isolano l’effetto della CPU.

Sei stati di partenza indipendenti dai semi cognitivi, preparati su CPU dopo quattro cicli comuni e tre visite alla regola complementare della funzione in esame. Le sei repliche per blocco usano dati diversi sullo stesso stato. Rete, mappe e dati sono trasferiti prima della misura. Selezione, preparazione dei lotti, ottimizzazione, SI, ripasso E2, aggiornamento della memoria e controllo della fusione sono inclusi. Cronometro sincronizzato CUDA e differenze del contatore NVML sull’intera GPU, incluso il fondo. Sono esclusi preparazione iniziale, test e consumo dell’host. Le prove riguardano il modello matematico FG, senza misure su Theta-200M.

Il [riepilogo hardware](calibrazione.md) separa quattro blocchi di calibrazione e due di validazione per combinazione. CPM01 consulta il nodo locale sui profili misurati senza eseguire lavori remoti o influire sulle decisioni cognitive. [Sessione concorrente](energia.json) · [Sessione successiva](isolata/energia.json).

## Replica

Dalla radice di symbolic_math_lab in PowerShell, con le fasi precedenti presenti e l’ambiente WSNE. Per rigenerare i risultati salvati si possono copiare i registri nella directory nuova.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-18).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    Copy-Item -LiteralPath (Join-Path $src 'conferma.jsonl'),(Join-Path $src 'energia.json') -Destination .
    Copy-Item -LiteralPath (Join-Path $src 'isolata') -Destination . -Recurse
    foreach ($file in 'verifica.py','analisi.py','grafico.py','verifica_energia.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

Per una nuova esecuzione avviare [esperimento18.py](esperimento18.py) in una cartella vuota. Eseguire in parallelo dalla stessa cartella il comando seguente. Ripeterlo nella sottocartella vuota isolata al termine della simulazione CPU. Sono richiesti Windows, NVML, una GPU CUDA locale e CPM01 con il digest verificato dallo script.

~~~powershell
& $python (Join-Path $src 'calibra18.py') (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
~~~

[Verifica](verifica.py) controlla dati, causalità, riconoscimento dei periodi, congelamento e replica dei sette cicli comuni con WSNE-17 per MIX e PRED. [Analisi](analisi.py) ricostruisce cronologia, decisioni e previsioni. [Verifica energia](verifica_energia.py) ricalcola qualità, tempi, joule e punteggi dai blocchi registrati.

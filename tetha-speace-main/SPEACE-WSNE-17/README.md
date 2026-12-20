# SPEACE-WSNE-17 · Anticipazione della domanda e meta-apprendimento

**Scelgo MIX come riferimento per contenere l’errore medio al ritorno di una regola.** Se la priorità è massimizzare il numero di ritorni già sotto soglia, UTIL ottiene 546 successi su 780 contro i 524 di MIX. Il meta-apprendimento ha cambiato i pesi delle politiche ma non ha superato il criterio primario. Il segnale misurato sulla RTX ha modificato alcune decisioni senza dimostrare un risparmio di energia.

![Previsione della domanda e risultati con due diversi flussi](domanda.svg)

## Esiti

| Strategia | MSE al ritorno | Successi /780 | MSE globale | MSE finale bilanciata |
|---|---:|---:|---:|---:|
| UTIL · utilità storica | 0,07982 | 546 | 0,00423 | 0,04289 |
| COST · costo di riapprendimento | 0,07245 | 494 | 0,00412 | 0,03081 |
| MIX · formula adattiva prestabilita | 0,06612 | 524 | 0,00409 | 0,03135 |
| PRED · previsione della domanda | 0,08029 | 532 | 0,00423 | 0,03441 |
| FIX · pesi uniformi | 0,07373 | 506 | 0,00413 | 0,03387 |
| META · pesi appresi | 0,07236 | 509 | 0,00411 | 0,03440 |
| MCP · pesi appresi e profili CPM01 | 0,07055 | 506 | 0,00411 | 0,03351 |

**Confronto primario.** META riduce la MSE al ritorno dell’1,85% rispetto a FIX e vince in tre semi su dieci. Le soglie erano 5% e sette vittorie. La differenza appaiata è −0,00137 con intervallo al 95% [−0,00517, +0,00137]. Il limite di +0,005 sul costo globale è rispettato. In 180 contese su 318 META applica pesi diversi da quelli uniformi. I pesi medi restano vicini a 0,25. MIX ottiene l’errore al ritorno più basso in entrambi i flussi e COST la minima MSE finale bilanciata.

**Previsione.** Il sistema segue il cambiamento con ritardo. Al ciclo 14, quando la probabilità della funzione inizialmente prioritaria scende dal 70% al 10%, META le attribuisce ancora il 68,9%. Al ciclo 20 la stima scende all’11,4%. Il Brier medio di META è 0,24107 in REV e 0,27321 in IID, contro 0,22222 per la previsione costante. Lo scarto in REV ha intervallo [−0,00883, +0,04193], in IID [+0,03832, +0,06318]. La media mobile non dimostra capacità di anticipare un’inversione senza preavviso. I due flussi cambiano la frequenza delle inversioni delle regole. Le funzioni attive continuano a essere visitate una volta per ciclo.

**CPM01.** Il confronto dei punteggi ha selezionato 24 passi in tutti i casi. Per le tre funzioni che cambiano regola i profili scelti misurano 31,46–32,08 ms e 0,758–0,863 J per microprova. La differenza assoluta, che resta stabile nel simulatore, ha invece raggiunto la soglia in appena 2 prove su 60 e in 0 su 24 di validazione. Sulle dieci configurazioni lo scarto assoluto medio dalla validazione è 8,72% per la durata e 20,58% per l’energia. Un profilo scelto fra due alternative può comunque essere insufficiente.

In MCP il moltiplicatore basato sui profili cambia lo scarto in 11 delle 321 contese a parità di stato. Rispetto a META la MSE al ritorno cala del 2,51%, differenza −0,00181 [−0,00460, +0,00022]. Il lavoro aggiuntivo stimato è 3,516 J per traiettoria contro 3,488 J. La differenza stimata +0,028 J [−0,060, +0,130] è incerta e l’intervallo non incorpora la variabilità della calibrazione. Mantengo CPM01 consultivo. Per verificare un beneficio energetico servirebbe misurare sulla GPU anche i recuperi completi con SI ed E2.

## Portata della verifica

Calibrazione locale su 600 microprove e validazione su altre 240. Esperimento cognitivo separato con 420 traiettorie, 39480 visite, 5460 ritorni e 40320 episodi finali. Le misure riguardano il modello matematico FG. Non si estendono automaticamente a Theta-200M.

## Che cosa impara il sistema

[Protocollo fissato prima delle prove](protocollo.md) · [Misure e intervalli](misure.md) · [Statistiche per seme](statistiche.json) · [Registro sperimentale](conferma.jsonl)

L’archivio può conservare due copie da 883 parametri oltre ai 4735 pesi attivi. Il tetto di 6501 esclude tensori temporanei, stati SI, ottimizzatore e memoria degli esempi. Ogni competenza ha al massimo una versione inattiva. Come in WSNE-15 e 16, la rete conosce la funzione richiesta. Riceve 16 esempi con etichette per selezionare la versione. Dopo due acquisizioni valide consecutive, un errore di supporto superiore a 0,08 può provocare la creazione di una copia. Quando lo spazio è esaurito si assegna un valore alle due copie inattive e alla candidata. Scartare la candidata equivale ad aggiornare i pesi esistenti senza archiviarli. Si mantiene la fusione verificata di WSNE-15.

| Politica | Come assegna valore |
|---|---|
| UTIL | Stima storica del beneficio di richiamare una competenza corretta |
| COST | Difficoltà storica di riapprendimento misurata dall’errore dopo otto aggiornamenti |
| MIX | Combinazione di recenza, frequenza, costo e utilità con coefficienti prefissati in funzione degli errori recenti |
| PRED | Probabilità stimata di cambio alla visita successiva della stessa funzione moltiplicata per il danno storico |
| FIX | Media delle quattro offerte precedenti con pesi sempre uguali |
| META | Media delle quattro offerte con pesi aggiornati dagli esiti successivi |
| MCP | Come META, con valore di ogni funzione moltiplicato per 0,5 + R dai profili scelti tramite CPM01 |

**Previsione.** Prima di leggere il supporto di ciascuna visita il valore previsto è già determinato dalla storia. Si parte da 1/3 per funzione. Dalla seconda esposizione il segnale di cambio è l’errore superiore a 0,08 della versione attiva prima della scelta. Il valore per la prossima visita è 65% della previsione corrente più 35% di questo indicatore. Il danno parte da 0,25 e, quando compare il segnale, media in parti uguali il valore precedente e l’errore limitato a uno. La rilevazione può confondere un errore di apprendimento con un cambio. Le probabilità sono marginali per funzione, senza vincolo di somma a uno. Il punteggio di Brier usa la media dei tre errori quadratici rispetto ai cambi effettivi. Per la previsione costante 1/3 è pari a 2/9.

**Meta-apprendimento.** Per ciascuna contesa si registra quale funzione ciascuno dei quattro esperti avrebbe sacrificato. Dopo dieci visite si cerca il primo segnale di cambio di quella funzione nella finestra. La perdita vale zero se il segnale manca, altrimenti è il danno osservato limitato a uno, scontato di un fattore 0,9 per ogni visita trascorsa oltre la prima. Il punteggio cumulato conserva l’85% del precedente e aggiunge la nuova perdita. Il peso di ciascun esperto è proporzionale a exp(−2 × punteggio). Le finestre non completate restano senza esito. Tutte le traiettorie partono da pesi uniformi. Si apprende online come pesare gli esperti, mantenendo fisse le loro formule. La perdita usa gli eventi della traiettoria effettiva come stima del danno potenziale. Non si simulano quattro storie alternative.

## Domanda e misure

Nei primi sette cicli i due flussi coincidono. Ai cicli 5–7 somma, prodotto e media quadratica passano alla regola complementare in ordine permutato per seme. Ai cicli 8–20 si inverte una delle tre funzioni per ciclo. In REV le probabilità iniziali 70%, 20%, 10% diventano 10%, 20%, 70% al ciclo 14. In IID sono sempre uguali e indipendenti fra cicli. La posizione di ciascuna funzione varia per seme. Differenza assoluta e seno sono sospesi ai cicli 5–7 senza ripasso. Il calendario è accessibile al simulatore e all’analisi, non al decisore.

La metrica principale è la MSE sui tredici ritorni alle regole già osservate, subito dopo aver scelto la versione e prima dei 24 passi Adam. La MSE globale media i test delle cinque funzioni correnti ai cicli 5–20. L’esame a pesi congelati comprende 96 episodi per traiettoria, con regole bilanciate e supporti separati dal test. Due versioni coesistono se entrambe hanno MSE ≤ 0,05 dopo assegnazione su una calibrazione indipendente di 512 punti. Il limite di due copie permette al massimo 120 coppie su 180 per politica.

Sette politiche, dieci semi 2001–2010, tre politiche E2 51–53 e due flussi. Tutte le condizioni condividono dati e calendario entro seme e flusso. Le prove sono correlate entro seme. Gli intervalli descrittivi al 95% usano 10000 ricampionamenti appaiati dei dieci semi dopo la media sulle politiche E2 e sui flussi. Analisi esplorativa senza correzioni multiple. La verifica indipendente ricostruisce anche i punteggi degli esperti, le finestre di feedback, i vincoli di memoria e l’identità delle traiettorie prima della divergenza dei flussi.

## Profili locali e significato dei costi

[Calibrazione e validazione](calibrazione.md) · [Profili e pareri CPM01](profili.json) · [Misure grezze GPU](blocchi.jsonl)

CPM01 è stato interrogato in modalità adaptive per cinque funzioni e due durate sul solo nodo RTX locale, con memoria storica vuota e senza attesa in coda. Il programma sceglie la proposta col punteggio maggiore per ogni funzione. L’indice R media probabilità di insuccesso, tempo relativo ed energia relativa, normalizzando tempi e joule con i rispettivi massimi delle cinque proposte selezionate. Gli esiti di validazione restano esclusi dal calcolo. I pareri sono congelati prima delle prove cognitive. La scelta finale di archiviazione e il limite dei posti restano sotto il controllo di WSNE. Non vengono inviati lavori a nodi remoti.

La calibrazione riguarda piccoli modelli FG isolati sulla GPU. La simulazione di apprendimento continuo usa la CPU, SI ed E2. L’energia stimata per i recuperi imputa un microintervento GPU a ciascun ritorno con MSE superiore a 0,05. È una proiezione condizionata a questa ipotesi e non una lettura dei consumi complessivi o una misura su Theta-200M.

## Replica in PowerShell

Dalla radice di symbolic_math_lab con le fasi precedenti presenti e l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5). Il blocco seguente riusa i profili originali per evitare differenze dovute a carico e temperatura.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-17).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'profili.json','blocchi.jsonl') {
        Copy-Item -LiteralPath (Join-Path $src $file) -Destination $run.FullName
    }
    foreach ($file in 'verifica_profili.py','verifica.py','esperimento17.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

Per una nuova calibrazione sostituire il ciclo di copia con il comando seguente nella directory vuota. Richiede Windows, NVML, una GPU CUDA locale e la versione di CPM01 identificata dal digest salvato.

~~~powershell
& $python (Join-Path $src 'calibra.py') (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
if ($LASTEXITCODE) { throw "Calibrazione non riuscita" }
~~~

Per rigenerare solo i risultati salvati, copiare anche conferma.jsonl ed eseguire [verifica dei profili](verifica_profili.py), [analisi](analisi.py) e [grafico](grafico.py). Sono disponibili il [benchmark locale](calibra.py), il [simulatore](esperimento17.py) e i [test di regressione](verifica.py).

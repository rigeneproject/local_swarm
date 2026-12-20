# SPEACE-WSNE-16 · Economia cognitiva sotto scarsità

**Per ridurre l’errore al ritorno sceglierei UTIL tra le cinque strategie, mantenendo KEEP come controllo.** UTIL raggiunge la media più bassa, ma la differenza rispetto a conservare le prime due versioni è incerta. Per la copertura equilibrata dei contesti nell’esame finale sceglierei COST. La combinazione MIX supera il confronto primario con LRU, ma cede terreno a entrambe.

[Esiti appaiati](misure.md) · [Pareri CPM01](cpm.md) · [Grafico](ritorni.svg)

![MSE al ritorno nei due ordini dei cambi](ritorni.svg)

## Risultati

| Strategia | MSE al ritorno | Ritorni con MSE ≤ 0,05 su 480 | Espulsioni | MSE finale bilanciata |
|---|---:|---:|---:|---:|
| KEEP · nessuna espulsione | 0,05189 | 351 | 0 | 0,03213 |
| LRU · uso meno recente | 0,23352 | 59 | 476 | 0,05571 |
| LFU · uso meno frequente | 0,13928 | 235 | 242 | 0,05359 |
| COST · costo stimato di riapprendimento | 0,06964 | 293 | 96 | 0,02929 |
| UTIL · utilità storica | 0,05111 | 350 | 6 | 0,03037 |
| MIX · combinazione adattiva | 0,08188 | 261 | 146 | 0,02972 |

**Esito primario.** MIX riduce la MSE al ritorno del 64,94% rispetto a LRU con dieci vittorie su dieci semi. La differenza appaiata è −0,15165 con intervallo al 95% [−0,15628, −0,14708]. La MSE globale diminuisce di 0,00038. Sono rispettate le soglie del 10%, delle sette vittorie e del costo massimo di 0,005. MIX ha tuttavia un errore al ritorno superiore a UTIL in tutti i dieci semi.

**Quanto vale cambiare l’archivio?** UTIL rifiuta 183 nuove copie e ne espelle sei. Rispetto a KEEP pareggia su sette semi, vince su uno e perde su due. La differenza media è −0,00078 [−0,00587, +0,00291]. KEEP ha il maggior numero di ritorni sotto soglia, uno in più di UTIL. LRU espelle a ogni contesa e registra appena 64 riusi su 60 traiettorie, contro i 353 di UTIL. Dopo 24 aggiornamenti il divario fra le MSE medie di LRU e UTIL scende da 0,18241 a 0,00355.

**Quali regole restano disponibili?** UTIL conserva due regole accurate per il prodotto in 60 traiettorie, per la media quadratica in 55 e per la somma in cinque. COST distribuisce le 120 coppie fra prodotto (60), media (28) e somma (32). Nell’esame bilanciato COST riduce l’errore rispetto a UTIL di 0,00107 [−0,00207, −0,00017]. La differenza fra i due obiettivi è rilevante perché nel calendario il prodotto e la media precedono sempre la somma e ritornano più spesso. Prima di generalizzare il vantaggio di KEEP o UTIL occorre variare anche la posizione della somma e la domanda futura.

## CPM01 in modalità consultiva

Il modulo locale CPM01 ha emesso 5034 pareri ipotetici su 1678 contese. La consultazione è avvenuta in riproduzione offline dai dati disponibili al momento della decisione. Nessun parere ha modificato la rete o avviato lavori. Il riepilogo dei [profili e dei rinvii](cpm.md) e il [registro per contesa](pareri.jsonl) sono separati dai risultati cognitivi. I dieci test del modulo originale sono passati.

Per MIX, in 78 contese su 278 CPM01 avrebbe rinviato il riapprendimento della versione scartata. Soltanto in quattro era disponibile un nodo per una diversa scelta di scarto. Per COST non emerge alcun caso del genere. Il simulatore usa lo stesso indicatore di difficoltà di COST per scalare tempi e consumi, quindi il risultato non costituisce una conferma indipendente di COST. Ogni strategia genera inoltre contese diverse. Consiglio di mantenere il parere consultivo fino alla calibrazione su tempi, consumi e code reali.

## Metodo

[Protocollo fissato prima delle prove](protocollo.md) · [Misure complete](misure.md) · [Statistiche appaiate](statistiche.json) · [Traiettorie](conferma.jsonl)

Ogni rete dispone di 4735 pesi attivi e due posti da 883 pesi per le versioni inattive. Il tetto di 6501 pesi persistenti esclude stati SI e Adam, metadati, memoria degli esempi e tensori temporanei. Come in WSNE-15, il sistema conosce la funzione e usa 16 esempi etichettati per scegliere la versione con errore minore. L’apertura richiede errore superiore a 0,08 e due visite valide consecutive. Si mantiene la verifica della fusione fra versioni della stessa funzione.

Quando entrambi i posti sono pieni, si confrontano le due copie inattive con il modulo che si vorrebbe conservare prima di aggiornarlo. Se quest’ultimo ha il valore minore si rifiuta l’apertura e lo si aggiorna sul posto. Altrimenti si elimina la copia meno valorizzata prima di archiviare il candidato. A parità prevale per lo scarto l’uso più remoto, poi l’indice più basso. Si eliminano solo copie di parametri, mai una delle cinque teste attive.

| Strategia | Informazione usata |
|---|---|
| KEEP | Controllo F2 che rifiuta ogni nuova apertura a spazio pieno |
| LRU | Ultima visita della versione |
| LFU | Numero di visite della versione |
| COST | Errore di addestramento residuo dopo otto passi, trasformato e mediato nella storia della funzione |
| UTIL | Stima storica del beneficio potenziale di recupero, basata sull’errore iniziale e sulla qualità raggiunta |
| MIX | Pesi variabili per costo e utilità in base alla quota recente di errori elevati, con contributi di recenza e frequenza |

Le formule sono nel protocollo. Le statistiche per versione seguono gli scambi di pesi e ripartono alla creazione di una copia. Quando una richiesta è rifiutata, il modulo aggiornato sul posto conserva i contatori. COST e UTIL sono stime per funzione e sopravvivono allo scarto. COST misura difficoltà predittiva, senza misurare secondi o joule. UTIL usa l’errore come indicatore di opportunità e non conosce la domanda futura. I coefficienti di MIX sono prestabiliti.

### Calendario e valutazione

Sei condizioni, dieci semi 1901–1910, tre politiche E2 51–53, due flussi per ogni combinazione. In PM cambia prima il prodotto e in MP la media quadratica. La prima funzione alterna la regola originale e la complementare ai cicli 5, 8, 11 e 14. La seconda cambia ai cicli 6, 10, 13 e 16. La somma cambia ai cicli 7, 12 e 15. Differenza assoluta e seno sono sospesi nei cicli 5–7 senza ripasso. Ogni traiettoria comprende 74 visite con 24 passi Adam ciascuna.

Dagli 11 cambi si esclude la prima inversione di ogni funzione, ottenendo otto ritorni a regole già viste. L’esito primario è la MSE al ritorno dopo la selezione, prima dell’aggiornamento. Si misurano anche gli errori a 8 e 24 passi e la MSE globale sulle cinque regole correnti ai cicli 5–16. Ogni strategia ha 480 ritorni. L’esame finale a pesi congelati usa 96 episodi bilanciati per traiettoria. La coesistenza richiede due versioni distinte entrambe con MSE ≤ 0,05, assegnate alle regole su 512 punti di calibrazione separati. Al massimo si conservano 120 coppie su 180 per strategia. La selezione conta come errore ogni caso senza versione alternativa.

Le osservazioni sono correlate. Gli intervalli bootstrap descrittivi al 95% usano 10000 ricampionamenti appaiati dei dieci semi dopo la media su politiche e flussi. Analisi esplorativa senza correzioni multiple. L’ordine della somma e le frequenze dei cambi restano vincolati al calendario. Le conclusioni riguardano reti matematiche su CPU con identità della funzione nota.

## Replica in PowerShell

Dalla radice di symbolic_math_lab, con le fasi precedenti presenti e l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5). Il modulo esterno CPM01 è richiesto solo per la consultazione.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-16).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento16.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
    & $python (Join-Path $src 'consulenza.py') (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
    if ($LASTEXITCODE) { throw "Errore nella consultazione CPM01" }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla dati, scelta della vittima, congelamento dei pesi e replica dei primi sei cicli comuni con F2 di WSNE-15 sul seme 1801, politica 51. [Esperimento](esperimento16.py) crea il registro in scrittura esclusiva. Per ricalcolare i risultati dai dati salvati copiare il registro nella directory nuova e avviare solo [analisi](analisi.py), [grafico](grafico.py) e [consultazione](consulenza.py).

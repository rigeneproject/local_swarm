# SPEACE-WSNE-07 · Consolidamento selettivo dei parametri

[Protocollo](protocollo.md) · [Misure e intervalli](misure.md) · [Statistiche per seme](statistiche.json)

## Esito del 16 dicembre 2026

**Synaptic Intelligence (SI) e EWC superano il criterio primario aggregato.**
La rete parte con MSE media 0,032728 sulla competenza che sta per essere
sospesa. Prima di riapprendere, E2 da solo arriva a 0,088362, SI a 0,031224
ed EWC a 0,039594. SI riduce la MSE del 64,66% rispetto a E2 e del 27,46%
rispetto alla stessa mappa di importanze permutata entro ciascun tensore.
Entrambe le differenze favoriscono SI in 10 semi su 10. SI ha MSE inferiore
a EWC in 9 semi su 10, con differenza media di −0,00837 e intervallo
descrittivo da −0,01302 a −0,00386.

![Errore al rientro](rientro.svg)

**Conservazione.** SI rispetta la soglia anche in ciascuna sospensione
separata. EWC supera la soglia di oblio sulla differenza assoluta (0,01221
contro 0,01) e sul seno vince contro il controllo permutato in 6 semi su 10.
Per LOC la riduzione del 31,91% contro E2 si accompagna a un errore maggiore
del 6,04% rispetto a LOC-P. Non emerge un beneficio della specifica
assegnazione dei fattori locali. Dopo 24 passi di riapprendimento SI
raggiunge 0,00938 contro 0,01534 per E2.

**Altre competenze.** Sull’intero quadrato SI riduce la MSE delle altre
funzioni a 0,01495 contro 0,01860 per E2. Sui soli domini correnti la
MSE sale invece da 0,00533 a 0,00616. Al ciclo 10 le differenze di MSE
esterna rispetto alla base sono piccole. Il risultato riguarda soprattutto
la conservazione durante la pausa, non un guadagno generale su tutte le
metriche.

**Limiti.** La taratura ha scelto 0,1 per tutti i metodi, al limite superiore
per EWC e SI e inferiore per LOC. La scala di LOC ha un significato diverso.
I valori ottimali potrebbero essere esterni alle griglie. Sono stati usati
dieci semi, due funzioni sospese e tre politiche già apprese. Le 480
traiettorie condividono prefissi e non sono osservazioni indipendenti.
L’identità del compito e il momento della sospensione sono espliciti.
Ogni gruppo include E2, perciò la prova non misura il contributo di E2
rispetto alla stessa protezione in sua assenza.

## Come leggere la prova

La funzione da proteggere è nota. Nelle due prove separate si sospendono
la differenza assoluta oppure il seno del prodotto. Alla fine della quarta
visita si cancellano tutti i suoi esempi dalle banche e dalle sonde. Per
16 visite intermedie restano 80 esempi delle altre quattro funzioni.
Al rientro la misura precede qualsiasi nuovo passo. Poi la protezione
viene disattivata e la rete riprende a imparare su dati nuovi. Solo
l’analisi ha accesso alle misure di test. Le formule restano invariate.

Tutti i gruppi usano il calendario a eventi con pausa di due finestre
[E2 di WSNE-06](../SPEACE-WSNE-06/README.md) e le stesse tre politiche.
I calendari possono divergere in risposta agli effetti della protezione.
Il nome del compito viene fornito alla rete mediante cinque indicatori.

| Gruppo | Protezione nella pausa |
|---|---|
| B | E2 da solo |
| EWC | Penalità quadratica pesata con la Fisher diagonale |
| SI | Penalità quadratica pesata con il contributo storico di ogni parametro |
| LOC | Riduzione locale del passo di Adam secondo la Fisher |
| Suffisso -P | Stesse importanze riassegnate casualmente entro ogni tensore |
| LOC-U | Riduzione uniforme pari alla media dei fattori LOC |

Le implementazioni adattano [EWC di Kirkpatrick e colleghi](https://arxiv.org/abs/1612.00796)
e [Synaptic Intelligence di Zenke, Poole e Ganguli](https://proceedings.mlr.press/v70/zenke17a.html)
alla protezione mirata di una sola visita di regressione. LOC è una variante
sperimentale. I dettagli matematici sono nel protocollo. Il controllo LOC-U
pareggia il fattore medio, non la lunghezza effettiva del passo.
Ogni vettore di importanza ha 4.737 valori FP32. EWC e SI usano anche i
pesi di riferimento. Il limite degli esempi esclude questi dati parametrici.
Per confrontare le varianti si calcolano entrambe le mappe una volta prima
della diramazione. I gruppi condividono la traiettoria fino alla sospensione.
Il costo di calcolo delle singole tecniche non è misurato.

## Dati e replica offline

Le righe di [sviluppo.jsonl](sviluppo.jsonl) sono le valutazioni per la
scelta delle [intensità](intensita.json). In [conferma.jsonl](conferma.jsonl)
target 3 indica la differenza, 4 il seno. Ogni riga riporta una traiettoria.
active identifica le funzioni accessibili al ripasso, replay conta i richiami
del bersaglio, stored le posizioni persistenti. Il campo events contiene
deterioramento, impulso, blocco, evento idoneo, potenziale, soglia e tre
quote. In misure.md, altre e locale sono gli errori delle quattro funzioni
attive nei cicli 5–7 sul quadrato unitario e sul dominio corrente. Finale e
OOD riguardano tutte le funzioni al ciclo 10. Spostamento è la norma L2
della variazione dei pesi e impulsi conta gli aggiornamenti di E2 nella pausa.
In statistiche.json paired riporta i dieci semi in ordine. Il criterio
primario riguarda la media delle due sospensioni. Gli esiti per singola
funzione sono descrittivi.

Per replicare usare Python 3.12, PyTorch 2.9.1 e NumPy 2.5.5 dell’ambiente
WSNE-01. Servono i file locali WSNE-05 e WSNE-06. Dalla radice di
symbolic_math_lab in PowerShell si può eseguire una nuova prova separata.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-07).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    & $python "$src/verifica.py"
    if ($LASTEXITCODE) { throw "Verifica fallita" }
    foreach ($stage in "sviluppo","conferma") {
        & $python "$src/esperimento07.py" $stage
        if ($LASTEXITCODE) { throw "Errore in $stage" }
    }
    & $python "$src/analisi.py"
    if ($LASTEXITCODE) { throw "Errore di analisi" }
    & $python "$src/grafico.py"
} finally { Pop-Location }
```

Per ricalcolare solo le tabelle eseguire [analisi.py](analisi.py) nella
cartella della prova con NumPy. [verifica.py](verifica.py) controlla dati,
derivate, passi Adam, accumulo SI e replica di E2. [esperimento07.py](esperimento07.py)
implementa sviluppo e conferma.

# SPEACE-WSNE-02 · Neuroplasticità parametrica guidata dall’esperienza

Il test misura come cambia una rete quando impara una seconda funzione.
Theta-200M resta congelato. Cambiano i pesi della piccola rete, direttamente
o attraverso Adam applicato alla sua rappresentazione latente.

| Gruppo | Adam aggiorna | 32 esempi su 128 nel secondo stadio |
|---|---|---|
| A | Pesi | Altri esempi nuovi |
| B | Latenti di Theta | Altri esempi nuovi |
| C | Pesi | Errori maggiori sul primo compito |
| D | Latenti di Theta | Errori maggiori sul primo compito |
| E | Latenti di Theta | Campione casuale del primo compito |

In tutti i gruppi gli altri 96 esempi provengono dal secondo compito.
Il confronto tra D ed E isola la scelta degli esempi a parità di memoria.
C rispetto ad A e D rispetto a B includono anche la riduzione del numero
di esempi nuovi. Manca un controllo con memoria casuale per Adam sui pesi.

## Esito del 16 dicembre 2026

**C è il riferimento da mantenere per la prossima prova.** È l’unica
configurazione che conserva il primo compito in media e in ciascun ordine
con il criterio fissato. Ha il minor MSE finale medio sia dentro (0,0217)
sia fuori dominio (0,1534). Nessun gruppo supera insieme i tre criteri.

- **Adattamento.** Tutti superano il 50% di riduzione dell’errore sul secondo
  compito. D ha il minor errore medio dopo 20 passi (0,04645), C dopo
  100 (0,01727). I valori di partenza differiscono tra metodi.
- **Conservazione.** La memoria riduce la dimenticanza sia sui pesi (C−A
  −0,6045, intervallo da −0,9017 a −0,3594) sia sui latenti (D−B −0,2981,
  da −0,4414 a −0,1816). Il valore medio negativo di C è compatibile con
  zero. E supera di poco la soglia 0,01 e il suo intervallo la comprende.
  Senza memoria B dimentica meno di A in media, ma il segno cambia con
  l’ordine. Quando il prodotto viene prima, B dimentica più di A.
- **Selezione dei ricordi.** Con Theta, scegliere gli errori maggiori
  rispetto al campionamento casuale riduce l’errore medio esterno di
  0,0360 (intervallo D−E da −0,0593 a −0,0178). Per la dimenticanza
  il contrasto D−E va da −0,0015 a +0,0114. Non emerge un vantaggio chiaro.
- **Generalizzazione.** A e B superano il criterio relativo aggregato OOD
  ma falliscono nell’ordine prodotto poi differenza. L’elevato errore ID
  causato dalla dimenticanza rende più facile stare sotto il doppio di ID.
  C ha invece errore esterno pari a 7,07 volte quello interno. Il suo
  primato assoluto lascia aperto il problema dell’estrapolazione.
- **Costo.** Il secondo stadio richiede in media 3,706 s per D e 0,211 s
  per C. I tempi dipendono da questa implementazione e dall’hardware locale.

Confronto esplorativo su due funzioni, un’unica rete e otto semi. Non misura
la conservazione a lungo termine né il contributo di q_speace. Una replica
dovrebbe aggiungere Adam con memoria casuale e fissare una soglia esterna
assoluta indipendente dalla dimenticanza prima di raccogliere nuovi dati.

Il controllo verifica_dati.py ricostruisce i campioni dai dieci semi e controlla
etichette, domini e separazione tra addestramento e valutazione.

## Come leggere i risultati

- [Protocollo](protocollo.md) fissato nel commit 73aaf11 prima della taratura.
- [Tabelle](misure.md) con medie, intervalli e dettaglio per ordine.
- [Statistiche complete](statistiche.json) con terne media, limite inferiore
  e superiore. Per i contrasti la prima lettera indica il minuendo.
- Dati grezzi di [sviluppo](sviluppo.jsonl) e [conferma](conferma.jsonl).
  Ogni riga riporta un ordine e un seme. old e new indicano primo e secondo
  compito. start, switch, early ed end indicano inizializzazione, cambio,
  20 e 100 aggiornamenti dopo il cambio.

Acquisizione e adattamento sono riduzioni relative delle **medie** MSE ID.
Il denominatore per il secondo compito è l’errore dopo aver imparato il primo.
Un valore percentuale elevato può derivare da un errore al cambio molto alto.
La dimenticanza è la variazione assoluta di MSE ID sul primo compito dal
cambio alla fine. Un gruppo può dimenticare poco perché ha appreso poco.
Per questo motivo si riportano anche gli errori assoluti.

Gli intervalli descrivono la variabilità tra inizializzazioni e campioni
di addestramento e valutazione. Gli ordini di uno stesso seme sono appaiati.
I tempi comprendono la misura a 20 passi e le copie tra CPU e GPU del decoder,
escludono preparazione della memoria, caricamento e primo stadio. Sono misure
indicative su una RTX 3060 Laptop condivisa con il desktop. Il budget è in
aggiornamenti, non in secondi. Nessuna misurazione di energia.

## Riproduzione

Usare l’[ambiente WSNE-01](../SPEACE-WSNE-01/README.md) con il checkpoint
locale. Dalla radice di symbolic_math_lab, in PowerShell, per una nuova prova
scegliere una cartella vuota separata dai dati originali.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-02).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    & $python "$src/esperimento.py"
    if ($LASTEXITCODE -eq 0) { & $python "$src/analisi.py" }
} finally { Pop-Location }
```

Per rigenerare solo le tabelle sui dati originali eseguire analisi.py dalla
cartella SPEACE-WSNE-02. Si usano Python 3.12 e NumPy dell’ambiente WSNE-01.
La rete usa i nomi clock_mlp e critic del controllo WSNE-01 per il catalogo
LAPE. Questi nomi non descrivono la semantica dei compiti. Nessun dato
viene trasferito a servizi esterni. Non si modificano i file della Fase A.

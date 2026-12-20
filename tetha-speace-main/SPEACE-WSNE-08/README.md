# SPEACE-WSNE-08 · Consolidamento autonomo e cambi di regola

[Protocollo](protocollo.md) · [Misure complete](misure.md) · [Statistiche appaiate](statistiche.json)

## Esito del 16 dicembre 2026

**Il rilascio autonomo non supera il criterio sulla nuova regola.** Con E2,
dopo 24 passi la MSE è 0,03279 per A e 0,03182 per G (+3,04%, quattro
vittorie su dieci). Senza E2 l’aumento è 3,77% (tre vittorie). Il protocollo
richiedeva una riduzione del 10% e almeno sette vittorie. Su un orizzonte
più lungo A migliora invece la MSE media dei cicli 5–12 rispetto a G del
14,22% con E2 e del 14,51% senza. In entrambi i casi B resta migliore
sull’errore complessivo. Fra le strategie autonome E2 migliora il punteggio
del 2,48% rispetto a F, otto vittorie, sotto la soglia del 5%. La differenza
è −0,00165 con intervallo descrittivo da −0,00352 a +0,00025.

![Conservazione e sostituzione delle risposte](risultati.svg)

**Conservazione.** Nell’ambiente variabile E2A arriva al rientro con MSE
0,09576 contro 0,15423 di E2B. Era però già a 0,05291 all’uscita contro
0,00896. Nessun gruppo supera il criterio assoluto di conservazione.
Nel controllo stabile E2A registra 0,07103 al rientro. La diagnostica
aggiuntiva mostra che con E2A la differenza assoluta non ha mai raggiunto
il criterio di salvataggio prima della pausa (0 mappe in 30 prove, MSE di
addestramento media 0,06795 alla quarta visita). Il seno ha una mappa
in 28 prove. Quindi A non ha protetto simultaneamente entrambe le funzioni.
S le protegge entrambe, ma ha già un errore elevato prima della sospensione.

**Cambiamenti e falsi allarmi.** E2A rilascia 55 mappe su 90 cambi reali
e 115 in visite senza un nuovo cambio. In quest’ultimo conteggio rientrano
anche interventi tardivi dopo una modifica. Non prova che ogni intervento
fosse inutile. E2A supera il criterio di sostituzione in 16 casi su 90
e lo mantiene in 4, tutti sul prodotto. E2B riesce in 88 e mantiene il
risultato in 80. FB arriva a 89 e 81. Nessun gruppo con SI supera il
criterio di sostituzione sulla prima inversione della media quadratica.
I risultati misurano il comportamento sugli ingressi previsti, senza
dimostrare la cancellazione delle conoscenze precedenti.

**Implicazione.** Usare B come riferimento per il cambio di regola e G
per la conservazione con E2. Prima di adottare A occorre verificare se
ritardare la prima protezione e ridurre la forza dei vincoli sulle altre
funzioni eviti di ostacolare l’acquisizione iniziale. WSNE-07 proteggeva
una sola funzione dopo quattro visite. Qui i vincoli possono iniziare
alla prima visita e accumularsi su più funzioni. La prova non separa
questi due effetti né ottimizza le soglie.

## Come leggere il confronto

La rete a due strati nascosti tanh riceve due numeri e cinque indicatori
binari che identificano il compito. I due ambienti condividono campioni e
calendario. Nell’ambiente stabile non cambiano le formule. In quello variabile
il prodotto diventa il suo complemento al ciclo 5, la media quadratica
diventa il suo complemento al ciclo 6 e torna alla formula di partenza al
ciclo 10. Gli indicatori restano identici. La somma normalizzata misura
l’interferenza su un compito sempre presente e invariato.

Il simulatore toglie dal ripasso differenza assoluta (3) e seno del prodotto
(4) subito dopo la visita del ciclo 4. Le due competenze rientrano al ciclo 8.
Le protezioni non ricevono istruzioni sulla sospensione. Nel corso dei cicli
5–7 sono richiamabili solo 60 esempi, inclusi i dati usati come sonde.
Le misure sono effettuate su ingressi separati e mai lette dall’apprendista.

| Sigla | Strategia |
|---|---|
| F | Senza aggiornamenti E2. Quote di ripasso ancora sensibili al deterioramento |
| E2 | Con aggiornamenti a eventi e due finestre refrattarie |
| B | Senza SI |
| S | SI storica a ogni visita |
| G | SI solo quando la MSE di addestramento scende a 0,04 o meno |
| A | Come G, con cancellazione della protezione al rilevamento di un’incompatibilità |

Il prefisso descrive il regolatore e il suffisso la protezione. Per esempio,
FA ed E2A confrontano la stessa decisione autonoma senza e con E2. La rete
continua ad apprendere con Adam in entrambi i casi. E2 modifica la miscela
dei ricordi, non le soglie di consolidamento e rilascio.

## Autonomia e limiti

Il simulatore sceglie i compiti da sospendere. Il decisore riceve solo
esempi etichettati e il compito corrente, non conosce cambi e sospensioni
futuri. Può attivare SI, mantenere più mappe e rilasciarne una sulla base
delle soglie prefissate. Non apprende autonomamente queste soglie.
Una correzione della vecchia risposta è osservabile dall’esterno. Il test
non stabilisce se la vecchia informazione sia scomparsa dai parametri.

L’allarme usa i primi 128 esempi della visita. Tutti i gruppi, anche B,
scartano i vecchi esempi di quella funzione se scatta. La differenza A−G
isola l’ulteriore intervento sui parametri protetti, incluso il suo effetto
sulla storia successiva. Le mappe SI sono aggiornate con il contributo dei
soli esempi correnti al gradiente e con il passo effettivo della rete.
La media delle ancore pesata per importanza conserva il gradiente di una
somma di penalità storiche con decadimento di 0,8 per consolidamento dello
stesso compito. Con cinque mappe si aggiungono al massimo dieci vettori
FP32 da 4.737 valori (circa 185 KiB) oltre ai ricordi, agli stati di Adam e
alla rete. L’assenza di ripasso riguarda i campioni delle funzioni sospese.

## Metriche

- Score è la MSE sull’intero quadrato unitario per le regole correnti,
  mediata sulle cinque funzioni ai cicli 5–12. Somma copre lo stesso periodo.
  Attive copre le tre funzioni presenti nei cicli 5–7. Finale e OOD riportano
  il ciclo 12 dentro il quadrato e nella cornice esterna di WSNE-05.
- Uscita e rientro misurano le due funzioni sospese subito dopo la visita 4
  e subito prima della 8. Recupero è la MSE dopo 24 passi al rientro.
- Prima e dopo ogni cambio si confrontano entrambe le formule sugli stessi
  punti. Superata è la MSE rispetto alla vecchia regola dopo 24 passi.
  Successiva misura la nuova regola prima della prossima visita.
  Persistente richiede successo sia a 24 passi sia al controllo successivo.
- Le colonne allarmi e rilasci contano gli episodi nei cambi reali per
  traiettoria. Falsi e falsi_rilasci riguardano le altre visite. Non si può
  generare allarme alla prima visita. Mappe è il numero medio di mappe
  disponibili a fine visita. Entrambe è la frazione di visite dei cicli
  5–7 con entrambe le funzioni sospese protette simultaneamente.
- Gli intervalli bootstrap sono descrittivi e appaiati per seme. Le 90
  occasioni di cambio per gruppo non sono indipendenti. I criteri del
  protocollo riguardano i contrasti indicati, non tutte le righe delle
  tabelle. Nessuna correzione per molteplicità.

## Riproduzione

[esperimento08.py](esperimento08.py) usa le dipendenze locali da WSNE-05
a WSNE-07. [verifica.py](verifica.py) ricostruisce i dati, verifica le etichette
e confronta i gradienti con la storia esplicita. [analisi.py](analisi.py)
ricalcola soglie, eventi e statistiche da [conferma.jsonl](conferma.jsonl).
Ogni riga è una traiettoria. Ogni coppia di MSE nei campi before, early,
after, cycles ed external si riferisce alla formula originale e al suo
complemento. Le liste paired nelle statistiche seguono i semi 1101–1110.

Per una replica locale separata, usare PowerShell dalla radice di
symbolic_math_lab con l’ambiente WSNE-01, Python 3.12, PyTorch 2.9.1 su CPU
e NumPy 2.5.5.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-08).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento08.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
```

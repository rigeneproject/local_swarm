# SPEACE-WSNE-05 · Neuroplasticità e meta-apprendimento in ambienti non stazionari

[Protocollo](protocollo.md) · [Misure complete](misure.md) · [Politiche selezionate](politiche.json)

## Risultato del 16 dicembre 2026

**Il criterio primario non è superato.** Nell’ambiente variabile L ottiene
0,01716 contro 0,01620 di F sulla MSE globale media dei cicli 4–10.
L’errore medio di L è superiore del 5,91% e L vince in tre semi su dieci.
Servivano una riduzione del 5% e almeno sette vittorie. Il terzo requisito
è rispettato perché il costo al rientro del seno è +0,00278, inferiore a 0,01.
L’intervallo bootstrap per L−F sul punteggio va da −0,00040 a +0,00208.
Non si può concludere che F sia sistematicamente superiore.

**Quando cambia il risultato.** F ha errore medio più basso in ciascuno
dei cicli 4–7 con ingressi ristretti. L ha errore medio più basso nei cicli
8–10 dopo il ripristino degli ingressi uniformi, fino a 0,00712 contro
0,00717 nell’ultimo ciclo. Nel controllo uniforme L riduce il punteggio
dello 0,57%. La differenza fra i contrasti L−F nei due ambienti è +0,00100
(intervallo descrittivo da +0,00013 a +0,00171). Il cambiamento di
distribuzione è associato a un risultato relativo meno favorevole a L.
Nell’ambiente variabile L richiama 20,88 ricordi recenti su 32 contro
17,22 di F. I dati non isolano la causa della differenza di prestazione.

**Pausa.** In ambiente variabile U, F e L superano la soglia operativa di
conservazione del seno. A peggiora di 0,08944. Nel controllo uniforme
nessuno supera la soglia, anche se F e L hanno errori assoluti al rientro
più bassi che nello scenario variabile. Il valore prima della pausa è già
più basso nel controllo e il criterio misura la variazione. Per L nella
prova variabile la MSE al rientro è 0,03563 e dopo 24 passi è 0,01264.

**Decisione.** Mantenere F come riferimento per l’intero periodo dei
cambiamenti. U resta il confronto più semplice e ha il minimo errore
esterno finale in ambiente variabile (0,18650). Prima di adottare L,
verificare separatamente il peso dei ricordi recenti e la capacità del
segnale di gradiente di prevedere l’utilità futura. Le due condizioni
condividono le funzioni e il calendario della pausa. Non sono state
testate formule che cambiano nel tempo o competenze prive di ripasso.

## Come leggere la prova

La stessa rete 7-64-64-1 di WSNE-04 apprende la somma normalizzata, il
prodotto, la media quadratica, la differenza assoluta e il seno del prodotto.
Cinque indicatori espliciti identificano la funzione. Gli ingressi cambiano
distribuzione senza cambiare la funzione bersaglio. Adam aggiorna la rete in
tutti i gruppi. Il termine congelato si riferisce ai parametri del regolatore.

| Gruppo | Regola di ripasso |
|---|---|
| A | Nessun ricordo, tutti gli esempi sono correnti |
| U | 11 recenti, 10 controesempi e 11 storici |
| F | Parametri fissi dopo l’evoluzione, quote dipendenti dal deterioramento |
| L | Stessa partenza di F, con correzione continua delle preferenze |

Ogni otto passi L confronta la direzione in cui ciascuna fonte spingerebbe
i pesi di uscita con quella suggerita dalle sonde. Se le due direzioni sono
concordi, aumenta la preferenza relativa per quella fonte. Il segnale misura
la concordanza locale dei gradienti. Non misura direttamente l’effetto a
lungo termine dei successivi aggiornamenti Adam. Anche F usa le sonde per
regolare le quote. Il confronto isola il valore aggiunto della correzione.

![Errore per ciclo nei due ambienti](cicli.svg)

## Contabilità e limiti

Per funzione il sistema mantiene 4 sonde, 6 esempi recenti, 5 errori maggiori
fra i rimanenti e 5 esempi storici. Le sonde vengono estratte dal blocco
corrente dopo l’addestramento e non vengono usate per il ripasso diretto.
La storia è un campione uniforme per priorità persistente e può sovrapporsi
agli altri ricordi. Il limite di 100 riguarda le posizioni persistenti, non
la RAM necessaria per addestramento e valutazione. Non ci sono dati nuovi
del seno nei cicli 5–7. I ricordi restano accessibili, quindi la misura
riguarda una pausa con ripasso consentito.

Le 3 ricerche condividono semi e compiti di sviluppo. Per ogni seme di
conferma si mediano le 3 coppie F/L prima di calcolare le differenze fra
gruppi e gli intervalli. A e U sono eseguite una volta per seme e ambiente.
Le stesse sequenze di numeri casuali generano i due ambienti, con la sola
trasformazione delle coordinate nei cicli 4–7. La selezione iniziale
ottimizza F. I parametri della correzione online sono prefissati. Nessuna
ottimizzazione di Theta, nessun servizio esterno o collegamento a q_speace.

## Dati e replica offline

- [Sviluppo](sviluppo.jsonl) contiene gli otto candidati per ricerca e i
  punteggi per i semi 601–603. [Conferma](conferma.jsonl) contiene una
  traiettoria per riga. I campi ID e local riportano i cinque errori nello
  stesso ordine delle funzioni sopra. Ogni finestra registra quote q in
  ordine recente, controesempi e storia, deterioramento d, correzioni offset
  ed eventuali coseni. Le misure di valutazione non guidano il regolatore.
- [Statistiche](statistiche.json) riporta medie, limiti bootstrap descrittivi
  e valori appaiati per seme da 701 a 710. In [misure.md](misure.md), score
  è la MSE globale media dei cicli 4–10, locale la MSE sul dominio corrente
  dei cicli 4–7, finale e OOD le MSE sul quadrato e sulla cornice al ciclo 10.
  Uscita e rientro si riferiscono al seno subito dopo la visita del ciclo 4
  e subito prima della visita del ciclo 8. Pausa è la loro differenza.
- [Verifica dati e gradienti](verifica.py) e [verifica archivio](verifica_archivio.py)
  controllano anche la composizione delle banche su dati sintetici.

Dalla radice di symbolic_math_lab con l’ambiente WSNE-01 (Python 3.12,
PyTorch 2.9.1 e NumPy 2.5.5), per replicare in una nuova cartella PowerShell
senza modificare i file originali, usare questi comandi.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-05).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    & $python "$src/esperimento.py" sviluppo
    if ($LASTEXITCODE) { throw "Errore nello sviluppo" }
    foreach ($file in 'verifica.py','verifica_archivio.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
    & $python "$src/esperimento.py" conferma
    if ($LASTEXITCODE) { throw "Errore nella conferma" }
    & $python "$src/analisi.py"
    if ($LASTEXITCODE) { throw "Errore nell’analisi" }
    & $python "$src/grafico.py"
} finally { Pop-Location }
```

Per rigenerare solo statistiche e figura, eseguire [analisi.py](analisi.py)
e [grafico.py](grafico.py) nella cartella dei risultati.

# SPEACE-WSNE-06 · Quando aggiornare il regolatore della memoria

[Protocollo](protocollo.md) · [Misure complete](misure.md) · [Statistiche appaiate](statistiche.json)

## Esito del 16 dicembre 2026

**Il criterio primario non è superato.** Con ripasso consentito E2 registra
la minore MSE sui cicli 4–10 (0,01509). Riduce l’errore del 12,55% rispetto
a L e dell’8,54% rispetto a I, in entrambi i confronti con dieci vittorie
su dieci semi. Al rientro del seno ha MSE inferiore a L di 0,00290.
Rispetto a P vince in otto semi, ma il guadagno medio è 3,19% e serviva
almeno il 5%. La differenza E2−P è −0,000498 con intervallo descrittivo
da −0,001212 a +0,000221. Non si può attribuire il miglioramento rispetto
a L al solo momento di attivazione degli eventi.

![Confronti appaiati](contrasti.svg)

**Periodo refrattario.** E2 aggiorna il regolatore in media 21,33 volte
su 138 occasioni, contro 34 di I e 138 di L. Delle 42,13 finestre bloccate
in media, 15,40 soddisfacevano anche il criterio di evento. Gli intervalli
per E2 contro E0 ed E5 includono zero. Due finestre restano la scelta
preregistrata, senza evidenza che siano la durata ottimale.

**Consolidamento.** Con ripasso, la variazione media di MSE dei tre gruppi
+ rispetto alle rispettive basi è +0,000311 (da −0,000133 a +0,000765).
Con esclusione è −0,000052 (da −0,000722 a +0,000736). Non emerge un
beneficio costante della specifica regola di consolidamento provata.

**Conservazione e recupero.** Tutti i gruppi rispettano la soglia del seno
quando il ripasso è consentito. Nessuno la rispetta con l’archivio del seno
escluso. Per E2 l’errore al rientro passa da 0,03220 a 0,07828. Dopo
24 passi è rispettivamente 0,01322 e 0,01416. In esclusa, I ottiene la
minore MSE media sui cicli 4–10 (0,02102) e il minore errore al rientro
(0,06892). Il vantaggio su E2 nel punteggio medio è piccolo e incerto.

**Limiti.** Il controllo P viene permutato separatamente nelle due condizioni
per pareggiare gli impulsi di E2. Perciò può differire già prima della pausa.
Il confronto fra condizioni di P non isola l’esclusione. Per gli altri gruppi
si è verificata l’identità delle prestazioni a fine di ogni visita fino alla
pausa inclusa la visita del seno al ciclo 4. I dati riguardano cinque funzioni
esplicitamente identificate, tre politiche già selezionate e dieci semi.
Nessuna misura di velocità o consumo energetico. La riduzione degli impulsi
non si traduce direttamente in una pari riduzione del costo di addestramento.

## Come funziona la prova

La rete e l’archivio provengono da [WSNE-05](../SPEACE-WSNE-05/README.md).
La rete conosce la funzione richiesta attraverso cinque indicatori espliciti.
Ogni ciclo affronta somma normalizzata, prodotto, media quadratica,
differenza assoluta e seno del prodotto in ordine ruotato o inverso.
Il dominio dei dati passa da [0,1]² a [0,0.5]² nei cicli 4–5 e a [0.5,1]²
nei cicli 6–7, poi torna al quadrato intero. Le formule restano invariate.

Il regolatore stima il peggioramento sui ricordi di controllo di ciascuna
funzione inattiva. Le quote dei 32 esempi di ripasso dipendono da questa
stima anche in F. Un impulso consente di correggere le preferenze fra
esempi recenti, errori maggiori e storia usando l’allineamento dei gradienti
di uscita con quelli dei ricordi di controllo. Una finestra dura otto passi
di Adam. Anche in una finestra refrattaria Adam continua ad aggiornare i
pesi della rete e la memoria rimane disponibile salvo l’esclusione prevista.

| Sigla | Aggiornamento del regolatore |
|---|---|
| F | Parametri congelati |
| L | Ogni finestra |
| I | Ogni quarta finestra |
| E0, E2, E5 | Evento persistente, poi 0, 2 o 5 finestre di pausa |
| P | Stessi impulsi totali di E2, calendario permutato |
| L+, I+, E2+ | Stessa regola del gruppo base, con consolidamento |

L’omeostasi riguarda la frequenza degli impulsi. Ogni impulso alza la soglia
di 0,03 e ogni finestra senza impulso la abbassa di 0,01, entro limiti
prefissati. Un segnale persistente deve comunque superare la soglia.
Come nella [Fase D](../fase_d_regolazione/SPEC_REGOLAZIONE_D.md), un contatore
impedisce impulsi durante il periodo refrattario. Qui il calendario controlla
il regolatore dei ricordi. Il riferimento del 25% è irraggiungibile per E5,
che può attivarsi al più una volta ogni sei finestre. La differenza fra
E0, E2 ed E5 comprende anche il cambiamento nel numero di impulsi.
P richiede il calendario completo di E2 e serve da controllo retrospettivo.

Per consolidare, i gruppi + conservano anche una preferenza per l’uscita
precedente sugli esempi già approssimati con errore assoluto massimo di
0,1. La MSE sul bersaglio misto produce lo stesso gradiente della somma
ponderata fra MSE sul valore vero (75%) e MSE sulla vecchia previsione
(25%). Nei dati vengono registrati quanti richiami applicano questa regola.
Il criterio misura l’accuratezza a fine visita, non la stabilità su più
visite. Il consolidamento può cambiare anche gli eventi successivi.

## Lettura dei dati

- Nella condizione libera il seno non riceve nuovi dati nei cicli 5–7 ma
  resta accessibile al ripasso. Nella condizione esclusa l’intero suo
  archivio rimane inattivo dalla fine della visita 4 all’inizio della 8.
  Il nuovo spazio disponibile nei lotti viene occupato dalle altre funzioni.
  L’esclusione agisce sia sul ripasso sia sul segnale per il regolatore.
- Le misure di uscita e rientro si riferiscono alla fine della visita 4
  del seno e all’istante prima della visita 8. Pausa è la loro differenza.
  L’oblio è la media della stessa variazione su tutte le 42 rivisite.
  La cornice esterna OOD è [−0.5,1.5]² escluso il quadrato unitario.
- Bloccate conta le finestre refrattarie. Impediti conta quelle in cui anche
  il criterio di evento era soddisfatto. Consolidati è la frazione di richiami
  con bersaglio misto, ripassi il numero medio di richiami del seno nella
  pausa. Impulsi conta gli aggiornamenti del regolatore e le rispettive
  valutazioni di allineamento. Non misura tempo, energia o passi Adam.
- [conferma.jsonl](conferma.jsonl) contiene una riga per traiettoria. Nelle
  finestre l’ordine è deterioramento, impulso, blocco, evento idoneo,
  potenziale, soglia e tre quote di ripasso. Potenziale, soglia ed evento
  guidano soltanto i gruppi E. In statistiche.json paired segue i semi
  801–810, dopo la media sulle tre politiche. Le 600 traiettorie non sono
  600 repliche indipendenti. Le analisi secondarie sono esplorative.

## Replica locale

Python 3.12, PyTorch 2.9.1, NumPy 2.5.5 su CPU. Sono necessari il codice
e le politiche di WSNE-05 presenti nel ramo. Per replicare dalla radice
di symbolic_math_lab in una cartella separata usare PowerShell.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-06).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento06.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
```

[verifica.py](verifica.py) controlla formule, separazione dei punti, periodi
refrattari e bersagli consolidati. Replica anche due traiettorie di WSNE-05.
[esperimento06.py](esperimento06.py) esegue le prove locali.
[analisi.py](analisi.py) rigenera le tabelle dai dati originali se eseguito
nella cartella di WSNE-06 e ricontrolla tutte le finestre e le esclusioni.
[grafico.py](grafico.py) rigenera il grafico dalle statistiche.

# SPEACE-WSNE-03 · Plasticità adattiva e memoria evolutiva dei controesempi

[Protocollo fissato prima delle prove](protocollo.md) · [Misure per ciclo, funzione e seme](misure.md) · [Dati grezzi](prove.jsonl)

## Esito del 16 dicembre 2026

**Il regolatore non supera il criterio primario.** Sui pesi, D riduce l’errore
interno finale del 6,6% rispetto alla quota fissa F e vince solo in 2 semi
su 5. Servivano almeno 10% e 4 vittorie contro entrambi i controlli.
A pari volume, D ha un errore superiore del 22,7% a P in media e perde
in tutti i semi. La differenza D−P è 0,00577 con intervallo descrittivo
da 0,00317 a 0,00827. Sui latenti, TD ha un errore superiore del 7,4%
a TF in media, con due vittorie. Le quote sono effettivamente variate da
16 a 64, in media 26,63 su 128 per D e 33,03 per TD.

**Conservazione e recupero.** Tutti recuperano almeno il 25% dell’errore
al ritorno entro 32 passi. Solo R (Adam sui pesi con ripasso casuale)
supera la soglia di conservazione. Il suo MSE medio alla fine dei tre
cicli scende da 0,02952 a 0,01626 e 0,00687. Rientra già a 0,01932, sale
a 0,02155 dopo otto passi e scende a 0,00988 dopo 32. L’ampio recupero
di T (83,2%) parte invece da un errore di 0,12922 e termina a 0,02173.
Un recupero percentuale alto può quindi accompagnarsi a maggiore perdita.

**Generalizzazione.** R ottiene il minimo MSE interno per ciascuna delle
cinque funzioni, ma F ottiene un errore medio esterno più basso di R
(0,18129 contro 0,21508). Il minimo esterno è P con 0,17555, oltre la
soglia di 0,15. Il seno del prodotto ha il massimo errore esterno in
ogni gruppo. R e P superano la soglia interna di 0,03.

**Limiti.** Il confronto F−R cambia sia la selezione degli esempi sia
la possibilità di conservare ricordi dei cicli precedenti. Non isola
quale dei due fattori spieghi il risultato. Mancano un controllo Theta
con ripasso casuale e uno con quote permutate. P richiede il calendario
completo di D e non è direttamente utilizzabile online. Cinque coppie
seme-ordine, tre cicli, un solo tasso e LAPE nulli limitano le conclusioni.
Gli intervalli bootstrap sono descrittivi. Il risultato sostiene R come
riferimento per una replica che separi selezione e durata dei ricordi.

## Come funziona il regolatore

La rete riceve due numeri e cinque indicatori binari. Un solo indicatore è
attivo e identifica la funzione richiesta. È un esperimento di apprendimento
sequenziale con identità del compito esplicita. La rete non deve scoprire
quale funzione sia richiesta. I due strati nascosti e l’uscita sono condivisi.
Per Theta si ottimizza z e si usa W₀ + (decoder(z) − decoder(z₀)) per l’intera
traiettoria. La nuova architettura usa descrizioni LAPE azzerate, quindi il
confronto diretto con WSNE-02, che impiegava il catalogo, è limitato.

I gruppi F, D, P, TF e TD assegnano a ogni funzione un archivio di 128
esempi difficili. Al ritorno, i vecchi esempi competono con 512 nuovi.
Resta in memoria chi presenta gli errori più grandi dopo l’aggiornamento.
La quota di vecchi esempi sopravvissuti misura il ricambio dell’archivio.
Per R la sostituzione è completa e casuale a ogni visita.

Per D e TD, ogni otto passi il sistema misura quanto è peggiorato
l’errore sui ricordi di ciascuna funzione inattiva rispetto all’ultima
visita. Se il peggioramento massimo è ad esempio 0,03, usa 48 ricordi
e 80 esempi nuovi per ognuno degli otto passi successivi. La funzione
più deteriorata determina il volume del ripasso. Ogni funzione inattiva
già visitata ha la stessa probabilità di fornire un ricordo.

Il regolatore non legge gli errori di test. Non apprende le proprie soglie.
La memoria è locale e dura una traiettoria. Nessuna integrazione con q_speace
o modifica del modello Theta. Le quote sostituiscono esempi nuovi in un
lotto di dimensione fissa. Il controllo P usa esattamente il volume di D
per ciascun seme, permutato nel tempo, con un proprio archivio.

## Lettura e riproduzione

- [esperimento.py](esperimento.py) genera una riga di prove.jsonl per ogni
  traiettoria completa. initial ed end riportano cinque MSE ID seguiti dai
  cinque OOD nell’ordine del protocollo. task parte da zero. early è la
  misura ID del compito attivo dopo 8 passi. windows registra per ciascuna
  finestra la quota e il peggioramento osservato, se disponibile. retained
  conta quanti vecchi esempi sono rimasti. anchor è la MSE al salvataggio.
- [verifica_dati.py](verifica_dati.py) ricostruisce i dati e controlla i
  domini, la separazione fra campioni, le etichette e l’identità dei compiti.
- [analisi.py](analisi.py) verifica l’abbinamento iniziale e le quote,
  produce misure.md e [statistiche.json](statistiche.json). paired riporta
  i valori o le differenze per seme da 301 a 305. Le medie finali pesano
  ugualmente funzioni e semi. Le percentuali sono rapporti tra medie.
  I tempi includono valutazioni e memoria, escludono caricamento e codifica
  iniziale. Il confronto è a passi uguali, senza misure energetiche.

Usare l’[ambiente WSNE-01](../SPEACE-WSNE-01/README.md) con checkpoint
già verificato. Dalla radice di symbolic_math_lab in PowerShell, per una
replica offline in una cartella separata eseguire i comandi seguenti.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-03).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica_dati.py','esperimento.py','analisi.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
```

Per ripetere soltanto l’analisi eseguire analisi.py dalla cartella
SPEACE-WSNE-03 con NumPy dell’ambiente WSNE-01. Non serve la GPU.

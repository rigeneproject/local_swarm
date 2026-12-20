# SPEACE-WSNE-09 · Maturazione sinaptica e rilascio delle protezioni

[Protocollo](protocollo.md) · [Misure complete](misure.md) · [Statistiche appaiate](statistiche.json)

## Esito del 16 dicembre 2026

**Tre dei quattro confronti primari superano le soglie.** Il protocollo
7db0c4f confronta i gruppi entro dieci semi e tre politiche E2. Con rilascio
immediato, attendere due o tre visite valide riduce la MSE globale rispetto
a una visita del 32,62% e del 45,94%. Entrambi prevalgono in tutti i semi.
M3-D ha la media globale più bassa (0,03461). La differenza contro B
(0,03668) ha intervallo da −0,00951 a +0,00356 e solo cinque vittorie.
Il ciclo 12 favorisce invece B (0,00621 contro 0,02947).

![Matrice delle soglie e strategie](maturazione.svg)

**Memoria delle funzioni sospese.** M3-D riduce l’errore al rientro da
0,09312 di M1-D a 0,04778. L’aumento rispetto a prima della pausa è ancora
0,01195, oltre il limite di 0,01. Nessun gruppo supera il criterio assoluto.
Solo la soglia permissiva W consente di avere entrambe le mappe attive a
fine ciclo 4 in almeno una prova (17 su 30 per ciascuna regola). A due
visite la soglia 0,02 impedisce sempre di consolidare le due funzioni prima
della pausa. In media sui quattro rilasci, 0,06 migliora la MSE globale
del 7,72% rispetto a 0,04, mentre 0,02 la peggiora del 4,61%.

**Rilascio progressivo.** M2-P aumenta la MSE al rientro del 31,45%
rispetto a M2-D, da 0,06396 a 0,08408. La differenza è +0,02011 con
intervallo da +0,00185 a +0,04336. Il rilascio progressivo da solo non
supera il criterio previsto.

**Reversibilità.** Quando torna la media quadratica originale, M2-R
riduce la MSE dopo 24 passi da 0,00589 a 0,00314 rispetto a M2-P
(46,72%, sette vittorie, differenza da −0,00406 a −0,00144). Una copia era
disponibile in 27 prove su 30. Il sistema la riattiva in 16, con altre sei
riattivazioni al di fuori del ritorno previsto. Il picco di sei coppie SI
per M2-R equivale a circa 333 KiB di mappe e copie. L’errore alla visita
successiva è 0,01021 contro 0,02196 di M2-P.

**Limite decisivo.** Prima del ripristino M2-R soddisfaceva il requisito
di acquisizione della regola intermedia solo in 10 prove su 30. Nove
superano il criterio di sostituzione a 24 passi e nessuna lo mantiene
alla visita seguente. Il ritorno a una regola nota non dimostra quindi
che quella intermedia sia stata prima appresa e poi abbandonata. Sui
tre cambi B ottiene 87 sostituzioni persistenti su 90, M3-D ne ottiene
4 e M2-R zero. Il miglior gruppo con SI su questa misura è M2-D con 7.
Le 90 occasioni non sono indipendenti. Mantenere B come riferimento
per l’adattamento e M3-D per la conservazione durante la pausa.

## Come leggere la prova

La prima parte della sigla indica la maturazione richiesta. La seconda indica
come il sistema reagisce a un possibile conflitto. B è il controllo E2 senza
SI. Le venti combinazioni usano lo stesso E2 e le tre politiche già scelte
in WSNE-05. Le soglie sono fissate prima della prova.

| Profilo | Visite valide consecutive dello stesso compito | Errore massimo di addestramento |
|---|---:|---:|
| M1 | 1 | 0,04 |
| M2 | 2 | 0,04 |
| M3 | 3 | 0,04 |
| T | 2 | 0,02 |
| W | 2 | 0,06 |

Un insuccesso interrompe la serie. Anche un allarme azzera il contatore
prima dell’apprendimento. Superata la soglia si consolidano le importanze
della visita appena conclusa usando la storia SI con decadimento di 0,8.
Tutti i gruppi eliminano i ricordi esperienziali della funzione in allarme.

| Strategia | Azione sulla protezione SI in caso di allarme |
|---|---|
| K | Mantiene il vincolo |
| D | Elimina il vincolo |
| P | Separa il vincolo dalla mappa attiva e ne riduce progressivamente il peso |
| R | Come P, ma può riattivare la vecchia mappa se è compatibile con i nuovi dati |

Per P e R il peso residuo, prima della normalizzazione complessiva della
penalità, passa da 1/2 a 1/4, 1/8 e 1/16. Il tempo è contato in visite della
funzione interessata. Se la stessa funzione matura nuovamente, la mappa
attiva e quella sospesa possono coesistere. In R una copia della rete
all’ultimo consolidamento permette di valutare la vecchia soluzione sui
primi 128 esempi correnti. Per il ripristino la copia deve essere entro
la soglia del profilo e migliorare la MSE di almeno 0,02. La riattivazione
sostituisce la mappa SI corrente e lascia intatti i pesi della rete.
La vecchia formula non viene comunicata al regolatore.

## Ambiente, memoria e limiti

Il simulatore mantiene l’identità esplicita dei cinque compiti di WSNE-08.
Al ciclo 5 il prodotto diventa 1−uv. Al ciclo 6 la media quadratica m
diventa 1−m, poi al ciclo 10 torna m. La somma normalizzata resta invariata.
Differenza assoluta e seno del prodotto perdono tutti i propri esempi al
termine della rispettiva quarta visita. Saltano i cicli 5–7 e ritornano al
ciclo 8. La rete osserva soltanto esempi e identità del compito. Nessuna
lettura dei dati di test per decidere quando aggiornare o ripristinare.

Il limite di 100 esempi (60 durante la pausa) esclude la memoria dei
parametri. Una mappa SI occupa due vettori da 4.737 valori FP32. R aggiunge
un vettore di pesi per copia. Con dieci coppie attive e sospese complessive,
il limite teorico di R è circa 555 KiB per mappe e copie, esclusi rete
corrente, ottimizzatore e strutture ausiliarie. I dati grezzi consentono
di contare le coppie effettivamente residenti a fine visita.

Le differenze sono appaiate per seme dopo la media sulle tre politiche.
I 630 percorsi non sono repliche indipendenti. Le medie marginali danno
uguale peso a ciascuna condizione incrociata. Il calendario E2 reagisce
alle prestazioni, quindi anche gli impulsi possono cambiare fra gruppi.
Il controllo è interno all’ambiente variabile. Una sostituzione persistente
è un esito comportamentale, non una verifica di cancellazione dei pesi.
Gli intervalli sono descrittivi e i risultati secondari esplorativi.

## Dizionario delle misure

- Score è la MSE sulle cinque regole correnti, media dei cicli 5–12.
  Prima misura l’errore subito dopo la prima acquisizione di ogni compito.
  Attive riguarda le tre funzioni presenti durante la pausa, ai cicli 5–7.
- Uscita e rientro riguardano le due funzioni sospese a fine visita 4 e
  prima della visita 8. Oblio è la differenza, recupero la MSE dopo altri
  24 passi. I suffissi 3 e 4 indicano differenza assoluta e seno.
- Modifica riguarda i primi due cambi dopo 24 passi. Ritorno riguarda la
  regola ripristinata al ciclo 10 dopo 24 passi. I suffissi 0, 1 e 2 delle
  misure di cambio indicano in ordine prodotto, inversione della media
  quadratica e ripristino. Successiva è misurata prima della visita seguente.
- I ripristini previsti contano le riattivazioni al ciclo 10 sulla media
  quadratica. Gli altri non implicano necessariamente un errore, perché
  una protezione può essere stata sospesa impropriamente in precedenza.
- In [conferma.jsonl](conferma.jsonl) ogni riga è una traiettoria. Nelle
  coppie di MSE la prima voce indica la formula originale, la seconda
  il complemento. residual riporta l’età della mappa sospesa. I campi
  paired delle statistiche seguono l’ordine dei semi 1201–1210.

## Riproduzione

Per replicare in una nuova cartella, dalla radice di symbolic_math_lab
usare l’ambiente WSNE-01 con Python 3.12, PyTorch 2.9.1 su CPU e NumPy 2.5.5.
Servono i file locali WSNE-05–08. Non servono servizi esterni.

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-09).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento09.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
```

[verifica.py](verifica.py) ricostruisce i campioni e replica tre condizioni
di WSNE-08. [esperimento09.py](esperimento09.py) esegue le traiettorie.
[analisi.py](analisi.py) controlla gli stati del regolatore e rigenera le
tabelle. [grafico.py](grafico.py) disegna la matrice dai risultati.

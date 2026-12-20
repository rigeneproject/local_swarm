# SPEACE-WSNE-04 · Memoria neuroplastica ibrida e meta-regolazione evolutiva

[Protocollo](protocollo.md) · [Misure](misure.md) · [Politiche congelate](politiche.json)

## Esito del 16 dicembre 2026

**Il vantaggio richiesto per E non emerge.** Il protocollo ac9ea62 richiedeva
una riduzione media di J di almeno il 5% e almeno 7 vittorie su 10 contro
ciascuno di R, U, S e Q. Le politiche sono state congelate nel commit
fe7e567 dopo 240 traiettorie di sviluppo. Le 80 traiettorie di conferma
danno per E un vantaggio dell’1,8% su R (7 vittorie) e dello 0,6% su S
(5 vittorie). E è peggiore di circa lo 0,2% rispetto sia a U sia a Q.
Tutti e quattro gli intervalli delle differenze di J comprendono zero.
Questi dati non dimostrano equivalenza tra gruppi.

**Che cosa regola E.** Quando il segnale di deterioramento passa da zero
al massimo, E passa da 13 recenti, 5 controesempi e 14 storici a 22, 5 e 5.
In media usa 15,60 recenti, 5,50 errori e 10,90 storici. Al rientro la MSE
sale inizialmente da 0,01881 a 0,02200 dopo otto passi, poi scende a
0,00943 dopo 32. Il recupero medio è del 49,9%. La dimenticanza è 0,00029.

**Scelta pratica.** Usare U come riferimento ibrido semplice per una replica.
Il suo J di 0,05013 è vicino al minimo osservato di Q (0,05011) senza
richiedere ricerca dei parametri. H migliora J dello 0,3% rispetto a R,
con intervallo della differenza da −0,00164 a 0,00150. La sola memoria C
ottiene il minimo errore OOD (0,19977) ma supera di poco la soglia di
oblio (0,01009 contro 0,01). E riduce J rispetto a C del 16,7% in media
e prevale in dieci semi su dieci. Nessun gruppo raggiunge 0,15 fuori dominio.

**Limiti.** Una sola esecuzione della ricerca evolutiva e casuale, con
quattro candidati iniziali condivisi. Q seleziona il candidato iniziale 0.
I dieci semi misurano la variabilità delle politiche selezionate, non
quella della selezione stessa. Ordine e inizializzazione variano insieme.
La conservazione riguarda quattro blocchi intermedi e due ritorni per
funzione. Le conclusioni dipendono dai pesi scelti per J e dai cinque
compiti. Il regolatore evolve nello sviluppo e modula le quote in conferma
senza evolvere ulteriormente i parametri.

## Come leggere la prova

La piccola rete apprende le cinque funzioni della Fase A, identificate da
cinque indicatori espliciti. Ogni ritorno usa punti nuovi. Le banche hanno
fino a 128 posti ciascuna per funzione, quindi 1920 posti a regime, con
possibili duplicati. La rete usa Adam sui pesi come nel riferimento R di
WSNE-03. Si isolano le scelte di memoria. Theta e q_speace non partecipano.

| Sigla | Strategia di richiamo |
|---|---|
| A | Nessun ricordo |
| R | Campione casuale dell’ultima visita |
| C | Errori maggiori dell’ultima visita |
| H | Campione uniforme dell’intera storia |
| U | Miscela fissa di 11 recenti, 10 errori e 11 storici |
| S | Miscela costante scelta per evoluzione |
| E | Miscela evoluta che reagisce al deterioramento dei ricordi recenti |
| Q | Stesso regolatore di E, parametri scelti con ricerca casuale |

I ricordi C di questa prova si rinnovano completamente. In WSNE-03 anche
i vecchi controesempi potevano sopravvivere. Nella banca H, a ogni campione
viene assegnata una priorità casuale stabile. Mantenere i 128 valori più
alti equivale a campionare senza reinserimento da tutte le visite. Per
esempio, dopo tre visite, un esempio del primo ciclo e uno dell’ultimo
hanno la stessa probabilità di restare. I tre archivi sono separati per
funzione e durano solo una traiettoria.

Il punteggio J combina errore interno, un quinto dell’errore fuori dominio
e la parte positiva della dimenticanza, applicata per seme. Un valore
minore è migliore. Il test OOD di conferma è indipendente dai punti OOD
di sviluppo usati per ottimizzare J, ma appartiene alla stessa distribuzione.
La ricerca prevede quindi informazioni sul tipo di estrapolazione richiesto.

## Materiali e replica

- [sviluppo.jsonl](sviluppo.jsonl) contiene ciascun candidato, i sei
  parametri (tre termini costanti e tre coefficienti nell’ordine R, C, H),
  il punteggio medio e i risultati sui semi 401–405 in ordine.
- [conferma.jsonl](conferma.jsonl) contiene una traiettoria per riga. I
  primi cinque elementi di initial ed end sono gli errori interni, gli
  ultimi cinque quelli esterni. Le funzioni seguono l’ordine del protocollo.
  Ogni finestra registra il segnale d (zero se inutilizzato) e le quantità
  R, C, H. history conta i ricordi della banca H per ciclo di origine.
- [statistiche.json](statistiche.json) include medie, limiti bootstrap e
  valori appaiati per seme 501–510. Ogni contrasto sottrae il secondo gruppo
  dal primo. Le vittorie richiedono un punteggio strettamente inferiore.
- [verifica.py](verifica.py) ricostruisce i campioni e verifica le banche
  con dati sintetici. [analisi.py](analisi.py) controlla selezione,
  abbinamento delle traiettorie, quote e punteggi.

Con Python 3.12, PyTorch 2.9.1 e NumPy 2.5.5 dell’ambiente WSNE-01,
dalla radice di symbolic_math_lab in PowerShell, per una nuova esecuzione
offline in una cartella separata:

```powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-04).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    & $python "$src/esperimento.py" sviluppo
    if ($LASTEXITCODE) { throw "Errore nello sviluppo" }
    & $python "$src/verifica.py"
    if ($LASTEXITCODE) { throw "Dati non validi" }
    & $python "$src/esperimento.py" conferma
    if ($LASTEXITCODE) { throw "Errore nella conferma" }
    & $python "$src/analisi.py"
} finally { Pop-Location }
```

Per ricalcolare solo le statistiche eseguire analisi.py dentro
SPEACE-WSNE-04. Non servono GPU, rete o checkpoint.

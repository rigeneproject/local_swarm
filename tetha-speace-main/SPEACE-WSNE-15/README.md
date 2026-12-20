# SPEACE-WSNE-15 · Neurogenesi modulare con memoria limitata

**Scelgo F2 come riferimento con due posti di archivio e 6501 pesi persistenti al massimo.** Nel flusso ordinario la maturazione evita le aperture superflue. La fusione entra in gioco nella prova con un falso segnale di novità, dove recupera lo spazio necessario per conservare la seconda regola della media quadratica. Entrambi i criteri del [protocollo](protocollo.md) sono superati.

![Coesistenza e occupazione al picco](budget.svg)

[Misure e intervalli](misure.md) · [Statistiche per seme](statistiche.json) · [Registro sperimentale](conferma.jsonl) · [Verifiche CPM01](cpm_verifica.json)

## Risultati

| Gestione | Coppie /60 | Scelte /1920 | MSE bilanciata | MSE al ritorno | Picco pesi |
|---|---:|---:|---:|---:|---:|
| U5 · A16 con cinque posti | 57 | 1920 | 0,00634 | 0,00471 | 8267 |
| B2 · solo limite | 38 | 1216 | 0,04401 | 0,10024 | 6501 |
| M2 · maturazione | 59 | 1919 | 0,00589 | 0,00476 | 6501 |
| F2 · maturazione e fusione | 59 | 1919 | 0,00589 | 0,00476 | 6501 |
| F1 · come F2 con un posto | 30 | 960 | 0,04375 | 0,16448 | 5618 |
| T2 · stress senza fusione | 30 | 960 | 0,04338 | 0,16520 | 6501 |
| G2 · stress con fusione | 60 | 1920 | 0,00579 | 0,00432 | 6501 |

**Maturazione.** U5 e B2 aprono 22 versioni su funzioni stabili. B2 esaurisce lo spazio e rifiuta 40 richieste. M2 e F2 respingono 25 richieste premature e non aprono versioni su funzioni stabili. Con M2 la coesistenza sale di 35 punti percentuali rispetto a B2, intervallo descrittivo al 95% da 23,33 a 48,33 punti. I 450 tentativi di fusione di F2 sono tutti respinti, con risultati identici a M2. La differenza di MSE bilanciata fra F2 e U5 è −0,00045 [−0,00162, +0,00047]. Il risparmio di pesi è osservato, il vantaggio di accuratezza rimane incerto.

**Riutilizzo e scarsità.** F2 riattiva la media quadratica precedente in tutte le 30 traiettorie al ciclo 10. La MSE scende da 0,16448 a 0,00476 prima degli aggiornamenti. In F1 il prodotto occupa l’unico posto per primo. La media quadratica perde la seconda versione e deve essere riappresa. Il risultato dipende dall’ordine dei cambi e dalla scelta di non espellere versioni distinte a spazio esaurito.

**Fusione sotto pressione.** Al ciclo 4, solo per la somma, T2 e G2 ricevono un incremento artificiale di 0,4 sulle 16 etichette di supporto. Gli esempi di apprendimento rimangono puliti. In G2 tutte le 30 copie ridondanti della somma vengono fuse e le altre 450 proposte respinte. La MSE bilanciata cala dell’86,66% rispetto a T2, con dieci vittorie su dieci semi e costo globale +0,00006. È una prova mirata di recupero dello spazio. Non dimostra che la media dei pesi funzioni per esperti addestrati indipendentemente.

## Come decide il sistema

Il sistema conosce la funzione e riceve 16 esempi etichettati, senza indicazione della versione richiesta. Mantiene il nucleo condiviso di WSNE-14 e cinque teste attive. Ogni nuova versione nasce come copia di una testa da 883 parametri, poi si differenzia attraverso l’apprendimento. Con due versioni si sceglie quella con errore di supporto minore. Con una sola, la richiesta di creazione richiede una precedente visita e MSE di supporto superiore a 0,08. La maturazione richiede due visite consecutive con errore finale ≤ 0,04. A spazio pieno resta attiva la sola versione disponibile per il compito.

La fusione considera esclusivamente versioni della stessa funzione. Su 64 punti del lotto di addestramento la distanza quadratica media fra le uscite deve essere ≤ 0,02. La media dei pesi deve dare MSE ≤ 0,04 e peggiorare di al massimo 0,003 rispetto alla versione attiva. In caso di successo si libera il posto, si azzera la vecchia mappa SI e si aggiorna il riferimento delle sonde. I 64 punti non sono un test indipendente. La valutazione finale usa dati separati.

Il tetto include i 4735 pesi attivi e le copie archiviate. Esclude tensori temporanei, stati SI, ottimizzatore e memoria degli esempi. Non è un limite alla RAM o alla VRAM. Il budget viene controllato prima di ogni apertura e ricostruito dal registro prima e dopo ciascuna eventuale fusione.

## Disegno e verifiche

Sette condizioni, dieci semi 1801–1810, tre politiche E2 51–53. Sono 210 traiettorie, 11340 visite e 13440 episodi finali. Dodici cicli con somma stabile, prodotto invertito dal quinto, media quadratica invertita dal sesto al nono e ripristinata al decimo. Differenza assoluta e seno sono sospesi nei cicli 5–7 senza ripasso. La MSE globale media i test delle cinque funzioni ai cicli 5–12.

Nell’esame a pesi congelati ogni traiettoria riceve 64 episodi bilanciati sui due contesti di prodotto e media quadratica. Una coppia conta se entrambe le versioni ottengono MSE ≤ 0,05 sui punti di test, con corrispondenza determinata su 512 punti separati. La selezione valuta il modulo scelto rispetto a tale corrispondenza. Le versioni mancanti contano come errori. Le osservazioni sono correlate entro seme. Intervalli bootstrap descrittivi al 95% su dieci semi appaiati dopo la media sulle politiche, 10000 ricampionamenti. Studio esplorativo su piccole reti matematiche in CPU, senza verifica diretta su Theta-200M.

## Utilità di CPM01

Il prototipo locale CPM01 è utile a monte dell’esperimento per suggerire un nodo idoneo in base a ruolo, autorizzazioni, telemetria, memoria, attesa, qualità ed energia stimate. Lo terrei consultivo, separato dal controllo del budget e dalla scelta dei moduli. Non è stato impiegato per indirizzare i lavori sperimentali e non sono stati modificati i file originali.

I dieci test passano e il benchmark sintetico riproduce esattamente il CSV fornito. Su 240 lavori simulati la modalità bounded verifica in media 191,13 lavori con latenza al 95° percentile di 29,15 s, contro 193,10 e 152,99 s per adaptive. Sono ipotesi simulate. Non misurano le prestazioni di WSNE o della macchina locale.

[La prova separata](valuta_cpm.py) riproduce anche il rinvio con dati scaduti o memoria insufficiente. Con 1 MiB libero simulato e richiesta di 3532 byte per una copia FP32, CPM propone il nodo anche dopo l’occupazione di entrambi i posti F2. La memoria fisica è sufficiente ma il budget applicativo vieta l’apertura. L’host deve mantenere il contatore dei posti e prenotare le risorse. Per un eventuale uso reale servono profili WSNE misurati, inclusi picchi temporanei e code. Lo script opzionale registra il digest del codice CPM esaminato.

## Replica in PowerShell

Dalla radice di symbolic_math_lab con le fasi precedenti presenti e l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5).

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-15).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento15.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
    # Verifica facoltativa del prototipo esterno
    & $python (Join-Path $src 'valuta_cpm.py') (Join-Path $HOME "Desktop/GenAI Lab/CPM01")
    if ($LASTEXITCODE) { throw "Errore nella verifica CPM01" }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla dati, congelamento, maturazione, rifiuto e accettazione della fusione, riuso dello spazio e replica A16 sul seme 1701 con politica 51. [Esperimento](esperimento15.py) genera il registro in scrittura esclusiva. Per ricalcolare i risultati dai dati salvati, copiare il registro nella nuova directory e lanciare solo [analisi](analisi.py) e [grafico](grafico.py).

# SPEACE-WSNE-14 · Coesistenza e riattivazione delle competenze

**Con sedici esempi etichettati e senza indicazione della versione richiesta, A16 ha selezionato il modulo corretto in 1920 episodi su 1920.** Nel ritorno alla media quadratica originale, la MSE scende da 0,16656 a 0,00725 per sola selezione, prima di qualsiasi aggiornamento. Al termine delle prove 59 coppie su 60 soddisfano la soglia di accuratezza per entrambe le versioni.

[Protocollo precedente alle prove](protocollo.md) · [Misure e confronti appaiati](misure.md) · [Statistiche per seme](statistiche.json) · [Registro sperimentale](conferma.jsonl)

![Disponibilità delle regole e accuratezza della selezione](contesto.svg)

## Tre domande distinte

1. **Le due regole sono disponibili?** Si valutano le due versioni del prodotto e della media quadratica in 30 traiettorie per gruppo. Si assegna una versione a ciascuna regola minimizzando l’errore totale su 512 punti di calibrazione separati. La corrispondenza serve esclusivamente alla diagnosi. Entrambe devono avere MSE ≤ 0,05 sui punti di test. S ha un solo modulo per funzione e quindi zero coppie per costruzione. Questo vincolo non dimostra una cancellazione irreversibile.
2. **Il sistema sa quale usare?** La MSE bilanciata pesa ugualmente i quattro casi funzione × contesto. P ed E hanno gli stessi pesi e lo stesso apprendimento. Leggere la media delle versioni dà MSE 0,08094, scegliere esplicitamente dà 0,00828. A16 arriva a 0,00877. La differenza A16 meno E è +0,00049 con intervallo al 95% [−0,00024, +0,00131]. La selezione corretta misura la corrispondenza al modulo assegnato. Il modulo scelto può comunque superare la soglia di errore, come accade per una coppia.
3. **La vecchia risposta ritorna senza riaddestramento?** Al ciclo 10, E e A16 richiamano una versione esistente in 30 casi su 30, A1 in 13. S ha bisogno di ulteriori aggiornamenti per ridurre la MSE da 0,16651 a 0,00320. Il vantaggio riguarda il ritorno di una regola già vista. Al primo incontro con la media invertita, A16 parte da 0,16299 e richiede addestramento.

| Strategia | Coppie /60 | Selezioni /1920 | MSE bilanciata | MSE al ritorno prima dei passi | MSE globale |
|---|---:|---:|---:|---:|---:|
| S · riscrittura | 0 | — | 0,15443 | 0,16651 | 0,00571 |
| P · archivio con lettura media | 59 | — | 0,08094 | 0,04664 | 0,03184 |
| E · contesto esplicito | 59 | 1920 | 0,00828 | 0,00801 | 0,00571 |
| A1 · un esempio | 41 | 1353 | 0,07107 | 0,11825 | 0,00647 |
| A16 · sedici esempi | 59 | 1920 | 0,00877 | 0,00725 | 0,00597 |

## Decisione e limiti

E e A16 superano tutti i criteri primari. A16 riduce la MSE bilanciata del 94,32% rispetto a S e dell’89,16% rispetto a P, con dieci vittorie su dieci in entrambi i confronti. Il costo globale rispetto a S è +0,00026 [−0,00028, +0,00120]. La MSE al rientro delle due funzioni sospese è 0,01358 per A16 e 0,01320 per S.

Preferisco E quando è disponibile un identificatore affidabile del contesto, A16 quando sono disponibili esempi recenti etichettati. La selezione autonoma è supervisionata dagli esempi. L’identità della funzione è sempre nota. A1 e A16 differiscono sia nella costruzione dell’archivio sia nella scelta finale. Il divario fra loro non isola l’effetto del solo numero di esempi all’esame.

**Costo della memoria.** E usa 1766 pesi supplementari oltre ai 4735 attivi, A16 ne usa in media 2443. A16 crea 23 versioni superflue sulle 90 combinazioni di traiettoria e funzione stabile, 19 nel secondo ciclo e quattro nel terzo. La soglia di apertura può confondere un errore iniziale con un cambio di contesto. La prossima verifica utile è confrontare soglie di maturazione prima di archiviare, misurando insieme aperture spurie e cambi mancati.

## Disegno sperimentale

La rete FG di WSNE-13 condivide il nucleo e assegna un modulo a ciascuna funzione. S aggiorna sempre lo stesso modulo. Le altre condizioni consentono due versioni per funzione. Un modulo inattivo conserva 883 pesi e usa il nucleo corrente alla lettura. Alla prima separazione il sistema copia il modulo, ai cambi successivi scambia le due versioni. Elimina la memoria di ripasso, lo storico e la mappa SI del compito che cambia versione. E2 continua il ripasso degli altri compiti attivi.

P ed E ricevono il contesto durante l’apprendimento. A1 e A16 scelgono la versione a minore errore sui primi 1 o 16 esempi della visita, aprendo un secondo modulo se il primo è già stato addestrato e la MSE supera 0,08. All’esame finale i pesi sono congelati e le aperture disabilitate. Ogni traiettoria riceve 64 episodi bilanciati in ordine casuale, con supporti separati dalla calibrazione e dai test interni ed esterni. Gli episodi riutilizzano i punti di test e sono correlati.

Cinque condizioni × dieci semi 1701–1710 × tre politiche E2 51–53. Dodici cicli e 54 visite per traiettoria, con 24 passi Adam per visita. Somma stabile, prodotto invertito dal ciclo 5, media quadratica invertita dal 6 al 9 e ripristinata al 10. Differenza assoluta e seno sono sospesi nei cicli 5–7 senza ripasso. L’errore globale media i test delle cinque regole correnti ai cicli 5–12. Gli intervalli descrittivi ricampionano diecimila volte i dieci semi appaiati dopo la media sulle tre politiche. Studio esplorativo su reti matematiche in CPU, senza correzioni multiple o verifica diretta su Theta-200M.

## Replica

Dalla radice di symbolic_math_lab con le fasi precedenti presenti e l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5) eseguire in PowerShell.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-14).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento14.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla campioni, calendario, scambi, congelamento e replica FG sul seme 1501 con politica 51. [Esperimento](esperimento14.py) crea il registro in scrittura esclusiva. Per ricalcolare tabelle e figura copiare il registro nella directory nuova ed eseguire solo [analisi](analisi.py) e [grafico](grafico.py).

# SPEACE-WSNE-12 · Metaplasticità gerarchica autonoma

**Il controllo completo facilita il cambio immediato ma perde gran parte del vantaggio alla visita successiva.** Sulla rete dinamica DA, 87 cambi su 90 soddisfano i criteri dopo 24 aggiornamenti. Solo 49 li mantengono. Con SI uniforme attenuata Dwww i rispettivi conteggi sono 79 e 55.

| Configurazione | MSE globale | MSE al rientro | Persistenti /90 | MSE esterna |
|---|---:|---:|---:|---:|
| D111 · dinamica, SI piena | 0,01962 | 0,02475 | 7 | 0,23393 |
| Dwww · dinamica, SI uniforme attenuata | 0,02055 | 0,05065 | 55 | 0,20293 |
| D1ww · dinamica, nucleo a SI piena | 0,02066 | 0,04667 | 57 | 0,20403 |
| DA · dinamica, tre segnali | 0,02537 | 0,05296 | 49 | 0,20834 |
| FG · fissa, SI piena | 0,00436 | 0,00873 | 90 | 0,14094 |
| F1w · fissa, SI attenuata sui moduli | 0,00450 | 0,00848 | 90 | 0,12711 |
| FA · fissa, tre segnali | 0,00509 | 0,00880 | 90 | 0,12966 |

## Esito e decisione

DA manca il criterio primario. Rispetto a Dwww, la MSE globale aumenta del 23,48% con differenza appaiata +0,00483 e intervallo al 95% [0,00053, 0,00920]. DA vince in un solo seme su dieci e raggiunge 49 sostituzioni persistenti contro le 81 richieste. Rispetta soltanto il margine al rientro (+0,00230 entro +0,005). Il confronto con D111 fallisce anche sul rientro. Il riferimento primario Dwww è stato scelto sui risultati di WSNE-11, prima di osservare questi semi.

**Mantengo FG per la MSE globale e F1w per la generalizzazione esterna.** Nella rete fissa FA tutte le sostituzioni persistono, ma la MSE globale supera FG del 16,53% ed è peggiore in tutti i dieci semi. Questi risultati riguardano la specifica legge di controllo provata.

## Cosa regolano i tre segnali

![Intensità della protezione per funzione, blocco e ciclo](controllo.svg)

Alle visite di cambio DA riduce il moltiplicatore medio del nucleo da 0,52037 a 0,04125, quello dei moduli da 0,12709 a 0,00016 e quello dell’instradatore da 0,31015 a 0,00148 rispetto alle altre visite. Il confronto include tutte le visite, anche quelle senza mappe mature. La fase più difficile è l’inversione della media quadratica, con 6 sostituzioni persistenti su 30.

- **Errore.** Disattivando la risposta diretta all’errore (DE), i successi immediati scendono da 87 a 64, quelli persistenti da 49 a 36. La MSE globale migliora da 0,02537 a 0,01982. Il segnale favorisce l’adattamento rapido a costo di maggior errore complessivo.
- **Interferenza.** Escludendo il conflitto (DI), restano 87 successi immediati e quelli persistenti salgono a 57. La differenza globale DA meno DI è +0,00021 con intervallo [−0,00116, 0,00146].
- **Stabilità storica.** Sostituendo la storia con un valore neutro (DH), la MSE globale sale a 0,02592. Il vantaggio medio di DA è incerto, con differenza −0,00055 [−0,00197, 0,00059].

Una prova successiva potrebbe isolare il momento in cui ripristinare la protezione dopo un cambio. Il divario osservato tra successo immediato e persistenza motiva questa ipotesi, ma non ne identifica la causa.

## Metodo

[Protocollo precedente alle prove](protocollo.md) · [Misure e intervalli](misure.md) · [Statistiche per seme](statistiche.json) · [Registro sperimentale](conferma.jsonl)

Ogni rete riceve le due coordinate e l’identità della funzione. D apprende a combinare cinque moduli tramite softmax. F assegna un modulo fisso a ciascuna funzione. Entrambe condividono il nucleo. Il controllore ricalcola tre moltiplicatori per D e due per F prima dei 24 passi Adam della visita. I coefficienti della legge sono progettati a priori. Si adattano le intensità SI, senza addestrare un secondo modello.

- **Errore E.** La MSE sui primi 128 esempi della visita viene trasformata linearmente da 0,02–0,10 a 0–1 e limitata a questo intervallo.
- **Interferenza I.** Per ogni blocco si confrontano i gradienti dell’errore corrente e delle sonde degli altri compiti in memoria. Si usa il valore assoluto della parte negativa del coseno, zero in assenza di sonde.
- **Stabilità H.** Ogni funzione parte da 0,5. Dalla seconda esposizione conserva il 70% della stima e incorpora il 30% di max(0, 1 − MSE iniziale / 0,08). H media le stime dei compiti con mappa SI presente dopo il rilascio, oppure vale 0,5 in assenza di mappe.

Il moltiplicatore è min(1, b + hH + iI) × (1 − dE)². I coefficienti per blocco sono nel protocollo. Il controllore agisce sulla penalità SI normalizzata dopo gli allarmi M3-D. Conflitto e stabilità aumentano il vincolo, mentre un errore elevato lo riduce. Una funzione sospesa può conservare la mappa SI e la stima storica anche quando tutti i suoi esempi sono stati eliminati.

DA e FA usano tutti i segnali. DE fissa E a zero, DI fissa I a zero e DH mantiene H a 0,5 nel solo controllore. Il meccanismo E2 e gli allarmi SI continuano a usare i propri segnali. D111 e FG applicano SI piena. Dwww applica un decimo a tutti i blocchi. D1ww e F1w mantengono il nucleo a intensità piena e attenuano il resto a un decimo.

## Calendario e valutazione

Dieci configurazioni, dieci semi 1501–1510, tre politiche E2 51–53. Dodici cicli e 54 visite per traiettoria. La somma normalizzata rimane stabile. Il prodotto si inverte dal ciclo 5, la media quadratica dal 6 al 9 e ritorna al 10. Differenza assoluta e seno sono sospesi nei cicli 5–7 senza ripasso. La memoria scende da 100 a 60 esempi durante la pausa.

La MSE globale media i test interni delle cinque regole correnti ai cicli 5–12, incluse le sospese. Il rientro valuta le due sospese alla visita 8 prima del riaddestramento. L’oblio sottrae la MSE all’uscita da quella al rientro. Il test OOD misura l’errore esterno finale. Una sostituzione persistente richiede MSE iniziale sulla vecchia regola ≤ 0,05, nuova MSE ≤ 0,05 con calo ≥ 75% e aumento della vecchia MSE ≥ 0,10 dopo 24 passi e prima della visita successiva.

I 90 cambi entro gruppo sono correlati. Gli intervalli descrittivi al 95% ricampionano diecimila volte i dieci semi appaiati dopo la media sulle tre politiche. Studio esplorativo senza correzioni multiple. Le prove riguardano piccole reti matematiche su CPU, con identità del compito esplicita, senza misure dirette su Theta-200M.

## Integrità e replica

Il primo generatore ereditato da WSNE-08 invertiva l’ordine per tutti i nuovi semi. Il controllo del calendario ha rilevato l’errore. Sono state sostituite integralmente le 150 traiettorie dei semi 1501–1505. Per i semi 1506–1510 si è verificata l’identità di ordine, esempi e indici dei lotti fra i due generatori. Il registro finale include una sola traiettoria per combinazione. Il codice pubblicato nel ramo genera direttamente il calendario corretto.

Dalla radice di symbolic_math_lab con le fasi precedenti presenti e l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5) eseguire in PowerShell in una directory nuova.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-12).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento12.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla dati, gradienti, conflitti, ablazioni e replica dei cinque riferimenti WSNE-11 sul seme 1401 con politica 51. [Esperimento](esperimento12.py) crea il registro in scrittura esclusiva. Per rigenerare tabelle e figura dal registro già disponibile, copiarlo nella directory nuova ed eseguire solo [analisi](analisi.py) e [grafico](grafico.py).

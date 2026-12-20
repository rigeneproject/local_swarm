# SPEACE-WSNE-10 · Modularità sinaptica e specializzazione funzionale

**Scelgo FG come riferimento per la continuità delle competenze.** Un nucleo condiviso, cinque moduli assegnati per funzione e Synaptic Intelligence (SI) globale hanno dato il minimo errore medio durante i cambiamenti e al rientro. FG ha anche mantenuto tutte e 90 le sostituzioni di regola fino alla visita successiva. Per l’estrapolazione terrei come controllo I0, cinque reti indipendenti prive di SI.

[Protocollo fissato prima delle prove](protocollo.md) · [Tabelle e intervalli](misure.md) · [Statistiche](statistiche.json) · [Dati per traiettoria](conferma.jsonl)

## Come leggere i risultati

La MSE globale media gli errori sulle cinque funzioni ai cicli 5–12, comprese quelle sospese. Il rientro misura differenza assoluta e seno prima di riaddestrarle al ciclo 8. OOD misura l’errore finale fuori dal quadrato di addestramento. Per tutte e tre le misure sono preferibili valori bassi. Le sostituzioni persistenti richiedono acquisizione della vecchia regola, apprendimento della nuova e perdita misurabile della risposta precedente anche alla visita successiva. I 90 cambi comprendono tre eventi per ciascuna delle 30 traiettorie del gruppo.

| Rete | SI | Globale | Rientro | Persistenti /90 | OOD |
|---|---|---:|---:|---:|---:|
| S0 condivisa | assente | 0,03835 | 0,16316 | 83 | 0,21361 |
| SG condivisa | globale | 0,03233 | 0,03890 | 9 | 0,29426 |
| I0 indipendenti | assente | 0,00762 | 0,01746 | 89 | **0,12168** |
| IL indipendenti | locale | 0,00769 | 0,01814 | 90 | 0,16402 |
| F0 fissa | assente | 0,01154 | 0,03566 | 90 | 0,12282 |
| **FG fissa** | globale | **0,00660** | **0,01485** | 90 | 0,16754 |
| FL fissa | locale | 0,00989 | 0,02925 | 90 | 0,14326 |
| FR fissa | locale reversibile | 0,01595 | 0,05890 | 63 | 0,16050 |
| U0 media uniforme | assente | 0,03460 | 0,16696 | 87 | 0,17195 |
| D0 dinamica | assente | 0,05021 | 0,22927 | 88 | 0,14827 |
| DG dinamica | globale | 0,01965 | 0,02990 | 5 | 0,24047 |
| DL dinamica | locale | 0,03459 | 0,18506 | 90 | 0,14565 |
| DR dinamica | locale reversibile | 0,03682 | 0,20531 | 90 | 0,14556 |

## Esito delle ipotesi

1. **Separazione confermata nel protocollo.** Senza SI, I0 e F0 riducono la MSE al rientro dell’89,30% e del 78,14% rispetto a S0. Entrambe migliorano in tutti i dieci semi. In I0 l’oblio nullo deriva dall’isolamento dei parametri. F0 conserva un nucleo modificabile durante la pausa e mostra un aumento di errore di 0,02539. Con FG tale aumento scende a 0,00010. Nel confronto secondario FG riduce la MSE globale del 42,81% rispetto a F0 in media, con nove vittorie su dieci.
2. **L’instradamento dinamico manca il criterio.** D0 peggiora la MSE globale del 45,12% rispetto alla media uniforme U0 e del 335,08% rispetto a F0. La sola misura finale nasconde il problema. D0 chiude a 0,00309, ma le due funzioni sospese rientrano a 0,22927 prima del recupero.
3. **La SI locale comporta un compromesso.** Rispetto alla SI globale, la MSE globale aumenta del 49,85% per FL e del 76,07% per DL. Nella rete dinamica la protezione locale consente 90 sostituzioni persistenti contro 5 con DG, mentre la MSE al rientro sale da 0,02990 a 0,18506. Con assegnazione fissa FG e FL riescono entrambe in tutti i cambi. Il rilascio reversibile peggiora l’errore globale in entrambe le architetture rispetto alla protezione locale semplice.
4. **Specializzazione parziale.** Al ciclo 12 D0 usa in media 2,60 moduli dominanti distinti su cinque, sotto la soglia di tre. Il dominante è scelto separatamente per funzione su 512 punti di calibrazione. Azzerarne l’uscita senza ridistribuire i pesi aumenta la MSE di 0,12975 contro 0,02058 per gli altri in media. La differenza è 0,10917 con intervallo al 95% [0,09505, 0,12208]. Uniformare i pesi in inferenza costa 0,06757. La rete dipende dalle preferenze apprese, ma il maggior peso del dominante può già spiegare parte del danno. L’ablazione da sola non dimostra esclusività funzionale.

![Frequenza con cui due funzioni scelgono lo stesso modulo dominante in D0](moduli.svg)

La matrice confronta le coppie di funzioni dentro ogni rete prima di aggregare le frequenze. Così la numerazione dei moduli può variare liberamente fra reti.

## Disegno e limiti

Le 390 traiettorie incrociano 13 configurazioni, tre politiche E2 e dieci semi nuovi (1301–1310). Ogni traiettoria comprende 12 cicli, 54 visite e 24 passi Adam per visita. La somma resta stabile, il prodotto si inverte dal ciclo 5, la media quadratica si inverte dal 6 al 9 e torna originale al 10. Durante la pausa delle altre due funzioni si eliminano i relativi esempi dalla memoria, che passa da 100 a 60 elementi. I test usano 1024 punti interni e 1024 esterni. Gli intervalli descrittivi ricampionano diecimila volte i dieci semi appaiati dopo la media sulle politiche. I cambi entro traiettoria sono correlati. I confronti sono esplorativi, senza correzione per molteplicità.

Le reti ricevono coordinate e identità della funzione. In D un selettore lineare con softmax apprende a combinare tutte le uscite. La prova riguarda l’assegnazione delle risorse con identità nota. Le reti hanno da 4685 a 4775 parametri, con costi di calcolo e capacità attive diversi. SI locale limita ogni nuova mappa al modulo dominante a fine visita e rinormalizza la massa della protezione. Restano esclusi il nucleo e il selettore. Se cambia il dominante, la storia può proteggere più moduli. Le varianti reversibili richiedono anche copie dei parametri.

La prova usa piccole reti matematiche in FP32 su CPU. Non misura direttamente Theta-200M né prestazioni GPU. La graduatoria vale per questo flusso e queste configurazioni. Per distinguere l’effetto del nucleo da quello del selettore servirebbe proteggerli separatamente.

## Replica

Dalla radice di symbolic_math_lab, in PowerShell, con l’ambiente WSNE (Python 3.12, PyTorch 2.9.1 e NumPy 2.5.5) e le fasi precedenti presenti nel repository. La directory nuova preserva i dati originali.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-10).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento10.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla dati, gradienti, maschere, ablazioni e riproduzione dei due riferimenti condivisi di WSNE-09 sul seme 1201 con politica 51. [Esperimento](esperimento10.py) crea il registro in scrittura esclusiva. Per ricalcolare solo tabelle e figura, copiare il registro nella directory nuova ed eseguire [analisi](analisi.py) e [grafico](grafico.py) in sequenza.

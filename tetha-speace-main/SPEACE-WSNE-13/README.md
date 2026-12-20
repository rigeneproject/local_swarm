# SPEACE-WSNE-13 · Riconsolidamento sinaptico autonomo

**Nessuna delle quattro strategie aumenta la persistenza osservata rispetto al controllo dinamico DA.** Il riconsolidamento differito RD ottiene il miglior risultato fra le quattro varianti. Mantengo DA per i confronti con instradamento appreso e FG come riferimento quando è possibile assegnare un modulo fisso a ciascuna competenza.

![Cambi persistenti, persi e non acquisiti su 90 eventi per gruppo](persistenza.svg)

| Strategia | Successi a 24 passi | Persistenti | MSE globale | MSE al rientro |
|---|---:|---:|---:|---:|
| DA · controllo dinamico | 88 | 46 | 0,02124 | 0,03898 |
| RI · immediato | 85 | 24 | 0,03013 | 0,06492 |
| RP · progressivo | 86 | 17 | 0,02863 | 0,06271 |
| RD · differito | 88 | 40 | 0,02303 | 0,04418 |
| RA · adattivo | 86 | 15 | 0,02832 | 0,06069 |
| FG · moduli fissi | 90 | 90 | 0,00563 | 0,01193 |

## Esito delle prove

Il criterio richiedeva almeno 10 punti percentuali di persistenza in più di DA, sette vittorie su dieci semi, perdita immediata entro 5 punti e aumenti della MSE entro 0,002 globalmente e 0,005 al rientro. Tutte le varianti rispettano il limite sui successi immediati, nessuna supera il criterio congiunto. Le differenze si calcolano prima degli arrotondamenti.

- **RD** mantiene gli 88 successi immediati di DA. La differenza di persistenza è −6,67 punti percentuali, con intervallo al 95% da −16,67 a +3,33 e tre vittorie su dieci. Rimane incertezza sulla direzione dell’effetto. Il costo globale è +0,00179, quello al rientro +0,00519. RD e DA conservano 24 inversioni del prodotto su 30. Cinque dei sei successi persistenti di scarto riguardano il ripristino della media quadratica.
- **RI, RP e RA** perdono rispettivamente 24,44, 32,22 e 34,44 punti percentuali di persistenza rispetto a DA. I tre intervalli descrittivi sono interamente negativi. RA mantiene 15 inversioni del prodotto e nessuna delle 60 modifiche della media quadratica.
- **Attivazione.** RD crea 109 mappe, 88 in corrispondenza dei cambi programmati. Applica la protezione in 69 delle 300 coppie mappa-visita disponibili. RI la applica in tutte le 308 occasioni. Il vantaggio relativo di RD fra le varianti potrebbe dipendere dalla minore esposizione alla penalità aggiuntiva.

### Perché un successo perde la qualifica di persistente?

Una verifica esplorativa successiva alle prove distingue le due soglie. In 33 dei 48 successi persi da RD, la nuova risposta soddisfa ancora il criterio di accuratezza. Viene meno solo il requisito che la MSE sulla vecchia regola sia aumentata di almeno 0,10. In sette casi fallisce solo la soglia sulla nuova regola e in otto falliscono entrambe. Per DA i conteggi sono rispettivamente 25, 7 e 10. Un calo della persistenza composita non dimostra da solo che la nuova competenza sia stata dimenticata.

Sono state verificate 180 traiettorie, 9720 visite e 28620 finestre di controllo. L’analisi ricostruisce creazione, intensità e scadenza delle mappe provvisorie, separandole da quelle ordinarie. I due riferimenti replicano WSNE-12 sul seme di controllo. I risultati dei confronti usano esclusivamente i nuovi semi.

## Metodo

[Protocollo fissato prima delle prove](protocollo.md) · [Misure complete](misure.md) · [Statistiche per seme](statistiche.json) · [Registro](conferma.jsonl)

DA usa il controllore gerarchico di WSNE-12, che aggiorna a ogni visita la protezione del nucleo, dei cinque moduli e dell’instradatore tramite errore, interferenza e storia. FG assegna un modulo fisso per funzione con SI globale ed è un riferimento architetturale separato. RI, RP, RD e RA modificano soltanto DA.

L’allarme scatta quando la MSE sui primi 128 esempi supera il massimo fra 0,08 e tre volte l’ultimo errore di addestramento della competenza. Se la MSE finale sui 512 esempi è ≤ 0,04, il sistema conserva l’importanza SI del percorso di 24 passi e i nuovi pesi di riferimento. La mappa provvisoria aggiunge al gradiente ordinario un richiamo proporzionale alla distanza dai nuovi pesi, pesato per l’importanza SI normalizzata e per 0,02 × q. Scade prima della visita successiva della stessa competenza o quando ne vengono rimossi gli esempi. La maturazione ordinaria continua separatamente.

| Strategia | Regola per q durante le visite interposte |
|---|---|
| RI · immediato | Piena intensità dalla prima visita |
| RP · progressivo | Un terzo, due terzi, poi intensità piena |
| RD · differito | Attesa di due misure consecutive sulle quattro sonde con MSE ≤ 0,04 e scarto ≤ 0,01, poi intensità piena |
| RA · adattivo | Somma di 0,10, stabilità storica × 0,20, conflitto massimo fra blocchi × 0,40 e deterioramento normalizzato × 0,60, limitata a uno |

Ogni mappa attiva richiede due vettori aggiuntivi di 4775 valori FP32. Tutte le strategie riusano le sonde E2. I segnali di test e il calendario reale dei cambi restano esterni al controllore. Le strategie differiscono anche nella quantità totale di protezione applicata. Il confronto non isola il solo effetto della tempistica.

### Valutazione

Sei configurazioni, dieci semi 1601–1610 con cinque rotazioni e inverse, tre politiche E2 51–53. Dodici cicli e 54 visite per traiettoria. Somma stabile, prodotto invertito dal ciclo 5, media quadratica invertita dal 6 al 9 e ripristinata al 10. Differenza assoluta e seno sono sospesi nei cicli 5–7 senza ripasso. La memoria passa da 100 a 60 esempi durante la pausa.

Un successo richiede vecchia MSE iniziale ≤ 0,05, nuova MSE ≤ 0,05 e ridotta almeno del 75%, vecchia MSE aumentata di almeno 0,10. Per la persistenza questi requisiti devono valere dopo 24 aggiornamenti e prima della visita successiva. La MSE globale media i test delle cinque funzioni ai cicli 5–12, comprese quelle sospese. La MSE al rientro valuta le due sospese alla visita 8 prima del riaddestramento.

Le 90 occasioni per gruppo sono correlate. Gli intervalli descrittivi al 95% usano 10000 ricampionamenti appaiati dei dieci semi dopo la media sulle tre politiche. Analisi esplorativa senza correzioni multiple. La prova misura la persistenza per un intervallo tra visite su piccole reti matematiche in CPU con identità di funzione esplicita. Non verifica la durata a lungo termine né il trasferimento a Theta-200M.

## Replica

Dalla radice di symbolic_math_lab in PowerShell, con le fasi precedenti presenti e l’ambiente WSNE (Python 3.12.10, PyTorch 2.9.1+cu128 e NumPy 2.5.5). La directory nuova preserva il registro originale.

~~~powershell
$python = (Resolve-Path .venv-wsne/Scripts/python.exe).Path
$src = (Resolve-Path SPEACE-WSNE-13).Path
$run = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
Push-Location $run.FullName
try {
    foreach ($file in 'verifica.py','esperimento13.py','analisi.py','grafico.py') {
        & $python (Join-Path $src $file)
        if ($LASTEXITCODE) { throw "Errore in $file" }
    }
} finally { Pop-Location }
$run.FullName
~~~

[Verifica](verifica.py) controlla dati, calendario, regole, gradienti e replica dei riferimenti WSNE-12 sul seme 1501 con politica 51. [Esperimento](esperimento13.py) produce il registro. Per rigenerare tabelle e figura dal registro disponibile, copiarlo nella directory nuova ed eseguire solo [analisi](analisi.py) e [grafico](grafico.py).

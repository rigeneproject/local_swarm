# SPEACE-WSNE-01 · Fattibilità locale di Theta-200M

Ramo sperimentale indipendente dalla sequenza delle fasi di Symbolic Math Lab.
La prova verifica se il computer riesce a codificare una piccola rete, ricostruire
i pesi e differenziare la perdita attraverso il decoder di Theta sulla GPU.
Non legge gli esiti né gli insiemi di test della Fase A.

## Esito del 16 dicembre 2026

RTX 3060 Laptop da 6 GiB, Windows, driver 610.62, FP32. Entrambe le prove
hanno superato i controlli. I tempi riguardano solo i 100 aggiornamenti.

| Rete | LAPE | Picco allocato / riservato | Secondi | MSE sul lotto prima → dopo |
|---|---|---:|---:|---:|
| [2-16-16-1](risultato.json) | vettori nulli | 863 / 882 MiB | 3,02 | 0,21016 → 0,01520 |
| [2-64-64-1](catalogo.json) | catalogo ufficiale | 896,1 / 912 MiB | 2,97 | 0,03311 → 0,00668 |

Il catalogo non contiene la forma (16, 2). Per la prima prova si sono azzerati
i vettori LAPE di tutti gli strati, mantenendo i pesi originali di Theta. Nella
seconda si sono scelti nomi e dimensioni presenti nel catalogo (clock_mlp e critic)
per verificare il caricamento delle descrizioni degli strati. I nomi sono tecnici
e non descrivono il compito matematico. Cambiano architettura, inizializzazione
e lotto, quindi le due righe non isolano l'effetto di LAPE. Per uno studio
della Fase A con LAPE occorre generare i vettori specifici.

## Riproduzione

Dalla radice di symbolic_math_lab, in PowerShell con uv, Python 3.12 e driver NVIDIA
compatibile con CUDA 12.8. Le prime tre righe servono solo per una nuova installazione.
Il checkpoint è locale all'ambiente virtuale e la verifica funziona offline.

```powershell
uv venv --python 3.12 .venv-wsne
uv pip sync --python .venv-wsne --torch-backend cu128 SPEACE-WSNE-01/requirements.txt
./SPEACE-WSNE-01/download.ps1
./.venv-wsne/Scripts/python.exe SPEACE-WSNE-01/verifica.py
./.venv-wsne/Scripts/python.exe SPEACE-WSNE-01/verifica.py --catalogo
```

Per salvare una nuova misura, aggiungere come ultimo argomento il percorso di un
nuovo file JSON. Il programma termina con errore se CUDA non è disponibile.

## Protocollo tecnico

- Rete PyTorch 2-16-16-1 con tanh, uscita lineare, pesi Xavier uniformi e bias
  nulli come nella [Fase A](../fase_a_math_lab/math_lab_fase_a.html). Seme 42.
- Un solo lotto fisso di 128 coppie uniformi in [0,1]². Il bersaglio è il prodotto.
  Nessuna stima di generalizzazione è possibile su questo lotto.
- Theta congelato. Adam agisce solo su z per 100 passi con tasso 0,01.
  A ogni passo si applica W₀ + (D(z) − D(z₀)). Questa correzione conserva il punto
  di partenza anche se la ricostruzione diretta del decoder è imperfetta.
- L'encoder e il decoder lavorano sulla GPU. La ricomposizione dei tensori dai
  token passa per la CPU come nel [notebook ufficiale](https://github.com/weightspacelabs/theta/blob/main/notebooks/train.ipynb).
  Qui si usa l'ottimizzazione semplice senza proiezione sulla sfera.
- Esito positivo se tutti i parametri Theta risiedono su CUDA, la perdita iniziale
  differisce da quella originale di al massimo 10⁻⁶, il primo gradiente e la
  variazione di z hanno norma positiva, le misure sono finite e l'errore
  quadratico medio finale è inferiore a quello iniziale.
- I picchi cumulativi di memoria allocata e riservata riguardano il gestore
  di memoria di PyTorch. Driver, desktop e altre applicazioni occupano memoria
  aggiuntiva. Il tempo del ciclo comprende il primo passo e i trasferimenti,
  esclude caricamento e codifica. Non è un confronto di velocità con Adam sui pesi.

## Passo scientifico successivo

Prima di usare i dati di test, fissare semi, budget di taratura, tempi, soglie
e separazione fra sviluppo e conferma. Confrontare Adam sui pesi e Adam sui
latenti, entrambi con e senza memoria dei controesempi. Aggiungere un controllo
con esempi casuali di pari numerosità. Misurare separatamente errore fuori
dominio e perdita di competenze dopo un cambio di compito.

[Checkpoint ufficiale](https://huggingface.co/weightspacelabs/theta-200M/tree/1ca50ef01360affdefa2f704371f9d51ba7291d8)
· [Libreria](https://pypi.org/project/wsl-theta/1.0.2/)

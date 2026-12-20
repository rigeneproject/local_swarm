# SPEACE-WSNE · Neuroplasticità e apprendimento continuo

Ventitré esperimenti su rappresentazione dei pesi, plasticità, memoria e costo dell’apprendimento. I primi studi verificano Theta-200M. Le fasi successive studiano reti sintetiche controllate. Le ultime misure riguardano il modello modulare FG sulla RTX 3060 Laptop.

**[Risultati WSNE-23](SPEACE-WSNE-23/README.md)** · [Metodo](SPEACE-WSNE-23/metodo.md) · [Dati dei 2.220 cicli di WSNE-23](SPEACE-WSNE-23/cicli.csv)

![Conservazione ed energia GPU](SPEACE-WSNE-23/costi.svg)

## Come usare l’archivio

Ogni cartella contiene il rapporto, il codice e i dati prodotti nella fase. Mantenere le directory allo stesso livello per risolvere le dipendenze tra esperimenti. Per ricalcolare i risultati di WSNE-23 dai registri salvati bastano Python 3.12 e NumPy 2.5.5.

~~~shell
python SPEACE-WSNE-23/replica.py
~~~

Per ripetere le prove su GPU seguire le istruzioni della fase. Il [download del checkpoint](SPEACE-WSNE-01/download.ps1) e le [versioni dell’ambiente](SPEACE-WSNE-01/requirements.txt) sono documentati. Pesi di terzi, ambiente virtuale e modulo esterno CPM01 restano separati.

## Esperimenti

- [SPEACE-WSNE-01 · Fattibilità locale di Theta-200M](SPEACE-WSNE-01/README.md)
- [SPEACE-WSNE-02 · Neuroplasticità parametrica guidata dall’esperienza](SPEACE-WSNE-02/README.md)
- [SPEACE-WSNE-03 · Plasticità adattiva e memoria evolutiva dei controesempi](SPEACE-WSNE-03/README.md)
- [SPEACE-WSNE-04 · Memoria neuroplastica ibrida e meta-regolazione evolutiva](SPEACE-WSNE-04/README.md)
- [SPEACE-WSNE-05 · Neuroplasticità e meta-apprendimento in ambienti non stazionari](SPEACE-WSNE-05/README.md)
- [SPEACE-WSNE-06 · Quando aggiornare il regolatore della memoria](SPEACE-WSNE-06/README.md)
- [SPEACE-WSNE-07 · Consolidamento selettivo dei parametri](SPEACE-WSNE-07/README.md)
- [SPEACE-WSNE-08 · Consolidamento autonomo e cambi di regola](SPEACE-WSNE-08/README.md)
- [SPEACE-WSNE-09 · Maturazione sinaptica e rilascio delle protezioni](SPEACE-WSNE-09/README.md)
- [SPEACE-WSNE-10 · Modularità sinaptica e specializzazione funzionale](SPEACE-WSNE-10/README.md)
- [SPEACE-WSNE-11 · Neuroplasticità gerarchica e consolidamento differenziato](SPEACE-WSNE-11/README.md)
- [SPEACE-WSNE-12 · Metaplasticità gerarchica autonoma](SPEACE-WSNE-12/README.md)
- [SPEACE-WSNE-13 · Riconsolidamento sinaptico autonomo](SPEACE-WSNE-13/README.md)
- [SPEACE-WSNE-14 · Coesistenza e riattivazione delle competenze](SPEACE-WSNE-14/README.md)
- [SPEACE-WSNE-15 · Neurogenesi modulare con memoria limitata](SPEACE-WSNE-15/README.md)
- [SPEACE-WSNE-16 · Economia cognitiva sotto scarsità](SPEACE-WSNE-16/README.md)
- [SPEACE-WSNE-17 · Anticipazione della domanda e meta-apprendimento](SPEACE-WSNE-17/README.md)
- [SPEACE-WSNE-18 · Memoria temporale multiscala e riconoscimento dei regimi](SPEACE-WSNE-18/README.md)
- [SPEACE-WSNE-19 · Metacognizione predittiva e autoregolazione dello sforzo](SPEACE-WSNE-19/README.md)
- [SPEACE-WSNE-20 · Metacognizione adattiva ed economia energetica globale](SPEACE-WSNE-20/README.md)
- [SPEACE-WSNE-21 · Omeostasi energetica adattiva e conservazione selettiva](SPEACE-WSNE-21/README.md)
- [SPEACE-WSNE-22 · Consolidamento preventivo e anticipazione dell’oblio](SPEACE-WSNE-22/README.md)
- [SPEACE-WSNE-23 · Metaplasticità causale e consolidamento reversibile](SPEACE-WSNE-23/README.md)

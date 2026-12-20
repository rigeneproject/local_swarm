# Fase C — Verifica con una seconda implementazione in Python

Data: 5 dicembre 2026. Riguarda l'esperimento PREREG-ESML-C1. I file congelati della Fase C non sono stati modificati.

## Esito

La riscrittura in Python riproduce l'esperimento registrato: stessi problemi, stessi genomi, stesso esito di recupero in tutte le 1440 celle di prova. Le conclusioni della Fase C non cambiano.

La verifica ha però trovato un difetto reale nel motore JavaScript: la funzione che riconosce i doppioni scarta per errore alcune formule di valore costante. L'effetto misurato sui risultati registrati è di poche formule valutate su centinaia di milioni.

## Cosa è stato confrontato

| Controllo | Risultato |
| --- | --- |
| Generatore di problemi | 180 formule su 180 identiche nei tre insiemi |
| Celle di prova (12 bracci × 120 problemi) | 1437 su 1440 identiche in tutti i campi |
| Esito di recupero (funzionale, dominio esteso, sintattico) e formula trovata | identici in 1440 celle su 1440 |
| Numero di formule valutate per cella | identico in 1437 celle; nelle altre 3 (tutte del braccio A) Python ne conta 1, 4 e 5 in più |
| Evoluzione, 5 corse (braccio C) | identiche: stesso genoma, stessa storia generazione per generazione, stesso costo |
| Ricerca casuale, 5 corse (braccio D) | stesso genoma scelto e stessi recuperi; costo di apprendimento maggiore di 24, 1, 7, 8 e 11 formule su circa 140 milioni |
| Ordine di esplorazione | sequenza delle candidate identica fino alla prima decisione diversa (vedi sotto) |

I campi confrontati per ogni cella sono: recupero funzionale in-domain, equivalenza sul dominio esteso, recupero sintattico, formule valutate, esito dichiarato, formula trovata.

Poiché gli esiti per problema sono identici, i test statistici preregistrati ricevono gli stessi dati e danno gli stessi valori.

## Prima divergenza

Problema 4 della prova IID (indice 3), genoma uniforme.

- Le due implementazioni producono la stessa sequenza di candidate (operatore, sottoformula sinistra, sottoformula destra) fino alla candidata numero 23.399.
- Quella candidata è `cos(π / sin(√(π)))`, una costante di valore −0,99788966.
- Python la tiene come formula nuova. JavaScript la scarta come doppione di `sin(√(√(2 + π)))`, che vale +0,99789009.
- Le due costanti sono diverse. Hanno però lo stesso codice di riconoscimento a 64 bit nel motore JavaScript.

Da lì in poi la banca delle formule di JavaScript ha un elemento in meno, e la formula esatta viene raggiunta una candidata prima: 69.426 contro 69.427.

## Il difetto

Il motore guidato (`searchW` in `src/enginec.js`) riconosce i doppioni con un codice a 64 bit calcolato dai valori arrotondati sui 24 punti sonda. Per le formule di valore costante questo codice collide spesso:

- fra 2 milioni di costanti casuali diverse, 43.576 hanno lo stesso codice di un'altra;
- sui 60 problemi della prova IID con genoma uniforme, 780 formule tenute da Python sarebbero state scartate da JavaScript, su 7,6 milioni; sono tutte costanti;
- nessuna collisione osservata fra formule non costanti;
- con un genoma evoluto (corsa 3) nessuna collisione nei primi 10 problemi: quei genomi esplorano poche costanti.

Il braccio B usa un codice diverso e coincide con Python in 120 celle su 120.

**Garanzia violata.** Il protocollo dichiarava che i costi non alterano l'insieme delle formule ammissibili. Per alcune sottoformule costanti nei bracci A, C e D questo non era vero: una costante poteva essere scartata a torto. Il controllo automatico corrispondente non poteva accorgersene, perché confrontava il motore con se stesso.

**Origine.** Il codice è stato introdotto durante un'ottimizzazione della velocità, prima del congelamento, sostituendo il calcolo aritmetico delle due parole a 32 bit con la lettura diretta dei bit del numero.

## Effetto sui risultati registrati

- Esiti di recupero: nessuna differenza.
- Formule valutate: 3 celle su 1440, con scarti di 1, 4 e 5 formule.
- Costo di apprendimento del braccio D: scarti fino a 24 formule su circa 140 milioni.
- Conclusioni e letture preregistrate: invariate.

Una costante scartata a torto può anche spostare l'esplorazione di un problema non risolto senza cambiare il conteggio, che resta al budget. Il confronto degli esiti in tutte le 1440 celle esclude che questo abbia cambiato un recupero.

## Cosa si fa ora

- La Fase C resta com'è: risultati e file congelati non si toccano. Questo documento è l'errata.
- Il motore della Fase D userà chiavi esatte al posto del codice a 64 bit.
- Il confronto con l'implementazione Python diventa un controllo permanente del motore, insieme a un test di collisione sulle costanti.

## Limiti di questa verifica

- Le due implementazioni hanno lo stesso autore e seguono le stesse regole. La verifica trova errori di realizzazione, come quello descritto, non errori comuni nelle regole.
- Alcuni dettagli non scritti nel protocollo (generatore di numeri casuali, ordine delle estrazioni, arrotondamento a 10⁻⁷) sono stati ricavati dal codice JavaScript.
- Seno e coseno sono calcolati da librerie diverse nei due linguaggi. In questa esecuzione non hanno prodotto differenze.

## Come rifarla

```
python3 esml_check.py problemi problemi_py.json
python3 esml_check.py prova A 2222222222222 py_test_A.json
python3 esml_check.py prova B B py_test_B.json
python3 esml_check.py prova C1 <genoma> py_test_C1.json     # e così per C2..C5, D1..D5
python3 esml_check.py apprendi 1 py_learn_1.json            # fino a 5; circa 8 minuti l'una
python3 confronta.py ../out . verifica_python.json
node collisione.js ..                                        # il caso di collisione e la frequenza sulle costanti
python3 hash_js.py iid 2222222222222 200000                  # falsi doppioni contati con il codice JavaScript emulato
```

Serve Python 3 con numpy. I risultati di questa esecuzione sono in `risultati/`.

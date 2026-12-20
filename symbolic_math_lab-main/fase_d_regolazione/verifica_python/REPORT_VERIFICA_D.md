# Fase D — Confronto con una seconda implementazione in Python

Programma: `esml_d_check.py`. Confronto: `confronta_d.py`. Solo insieme di sviluppo; nessun problema di prova.

## Cosa è stato confrontato

Il motore JavaScript (`src/engine_d.js`, `src/regolazione.js`) e una riscrittura in Python fatta dalla specifica: ricerca a round, forme e firme, evidenza, dinamica degli impulsi, permutazione di F. Dalla verifica della Fase C sono riusati il generatore dei problemi, la valutazione delle formule e la banca con chiavi esatte.

Per ogni problema si confrontano: recupero funzionale, formule valutate, costi finali, numero di impulsi e, round per round, costi, formule valutate, formule tenute, numero di forme e impulsi.

## Esito

| Esecuzione | Problemi | Identici in tutto |
| --- | --- | --- |
| A, costi fissi | 60 | 60 |
| E con T1, T2, T3, T4, T5, T6 | 360 | 360 |
| F con T1 e T2, seme 3301 | 120 | 120 |
| **Totale** | **540** | **540** |

Nessuna divergenza: non c'è una prima differenza da analizzare.

## Controllo sul difetto della Fase C

A costi fissi il motore della Fase D coincide con quello della Fase C su 19 dei primi 20 problemi di addestramento. Sul problema 6 la Fase C conta 193.123 formule, la Fase D 193.128. La riscrittura Python con chiavi esatte dà 193.128: la differenza viene dai falsi doppioni del motore della Fase C, già descritti nell'errata della sua verifica, e il motore della Fase D non li ha.

## Limiti

- Le due implementazioni hanno lo stesso autore e la stessa specifica: un errore di interpretazione della specifica sarebbe comune a entrambe. Il confronto esclude errori di programmazione, non errori di progetto.
- L'uguaglianza del numero di forme e degli impulsi dipende dall'ordine delle somme in virgola mobile, che le due versioni seguono allo stesso modo. Una terza implementazione con un ordine diverso potrebbe differire in casi al limite dell'arrotondamento a 10⁻⁶.
- Il tempo di Python (alcuni minuti per configurazione) non è confrontabile con quello di JavaScript.

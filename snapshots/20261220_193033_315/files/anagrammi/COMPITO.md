# anagrammi: gruppi di anagrammi

Crea `anagrammi.py` con la funzione `gruppi(parole)`: riceve una lista di parole e restituisce la lista dei
gruppi di anagrammi che hanno almeno 2 parole.

- Il confronto non distingue maiuscole e minuscole; le parole in uscita sono in minuscolo.
- Le parole ripetute contano una volta sola.
- Dentro ogni gruppo le parole sono in ordine alfabetico.
- I gruppi sono ordinati per numero di parole decrescente e, a parita', per la prima parola.
- Riga di comando: `python anagrammi.py parole.txt` (una parola per riga) stampa un gruppo per riga.

Aggiungi `parole.txt` di prova e `test_anagrammi.py` con almeno 5 test.

Regole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.

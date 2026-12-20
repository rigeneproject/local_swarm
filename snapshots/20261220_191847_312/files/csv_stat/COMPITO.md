# csv_stat: statistiche delle colonne di un CSV

Crea `csv_stat.py` con la funzione `statistiche(percorso)`: legge un CSV con intestazione e restituisce un
dizionario `{colonna: {"min": ..., "max": ..., "media": ..., "n": ...}}`.

- Entrano solo le colonne in cui tutti i valori non vuoti sono numeri.
- I valori vuoti si saltano (non contano in `n`).
- `media` arrotondata a 2 decimali.
- Un file con la sola intestazione restituisce un dizionario vuoto.
- Riga di comando: `python csv_stat.py dati.csv` stampa una riga per colonna.

Aggiungi `dati.csv` di esempio (almeno 5 righe, una colonna di testo e due numeriche) e `test_csv_stat.py`
con almeno 5 test.

Regole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.

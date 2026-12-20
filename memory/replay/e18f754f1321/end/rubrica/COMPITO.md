# rubrica: contatti in un file JSON

Crea `rubrica.py` con la classe `Rubrica(percorso)` che salva i contatti in un file JSON.

- `aggiungi(nome, telefono)`: un nome gia' presente solleva `ValueError`.
- `cerca(testo)`: elenco dei contatti il cui nome contiene il testo, senza distinguere maiuscole e minuscole,
  in ordine alfabetico di nome.
- `rimuovi(nome)`: restituisce True se il contatto c'era, False altrimenti.
- `tutti()`: tutti i contatti in ordine alfabetico di nome.
- I dati restano su disco: una nuova `Rubrica` sullo stesso file ritrova i contatti.

Scrivi `test_rubrica.py` con almeno 6 test; i test usano una cartella temporanea (tempfile).

Regole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.

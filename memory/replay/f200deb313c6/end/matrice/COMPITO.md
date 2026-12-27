# matrice: operazioni su matrici

Scrivi `matrice.py` in modo che tutti i test di `test_matrice.py` passino. Una matrice e' una lista di righe
(liste di numeri), tutte della stessa lunghezza e non vuote.

- `trasposta(m)`, `prodotto(a, b)`, `identita(n)`, `potenza(m, k)` (k intero >= 0, solo matrici quadrate).
- Matrice vuota o non rettangolare, dimensioni non compatibili, n <= 0, k negativo: `ValueError`.
- Le matrici ricevute non vanno modificate.

Regole: lavorate solo dentro questa cartella. I test sono gia' scritti e descrivono il comportamento giusto: NON modificate, rinominate o cancellate i file test_*.py. Il lavoro e' finito quando `python -m unittest` eseguito dentro la cartella passa tutti i test.

# romani: numeri romani

Crea `romani.py` con due funzioni.

- `in_romano(n)`: da intero a numero romano, per n da 1 a 3999. Fuori intervallo o non intero: `ValueError`.
- `da_romano(s)`: da numero romano a intero. Accetta anche le minuscole. Accetta solo la forma canonica:
  'IIII', 'VX', 'IC' e la stringa vuota sollevano `ValueError`.
- Per ogni n da 1 a 3999 vale `da_romano(in_romano(n)) == n`.

Scrivi `test_romani.py` con: casi noti (4, 9, 14, 40, 90, 400, 1994, 3999), il giro completo da 1 a 3999 e i
casi di errore.

Regole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.

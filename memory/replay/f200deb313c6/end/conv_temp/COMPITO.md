# conv_temp: convertitore di temperature

Crea `conv_temp.py` con le funzioni `c_to_f`, `f_to_c`, `c_to_k`, `k_to_c` e una funzione
`converti(valore, da, a)` che accetta le unita' 'C', 'F', 'K' (maiuscole o minuscole).

- Una temperatura sotto lo zero assoluto solleva `ValueError`.
- Un'unita' sconosciuta solleva `ValueError`.
- Riga di comando: `python conv_temp.py 100 C F` stampa `212.0`.

Scrivi `test_conv_temp.py` con almeno 6 test, compresi i casi di errore.

Regole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.

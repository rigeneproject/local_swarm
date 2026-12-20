# cifrario: Cesare e Vigenere

Crea `cifrario.py` con `cesare(testo, chiave)` e `vigenere(testo, parola, decifra=False)`.

- Si cifrano solo le lettere A-Z e a-z, mantenendo maiuscole e minuscole. Gli altri caratteri restano uguali.
- Nel Vigenere i caratteri che non sono lettere non consumano lettere della parola chiave.
- La chiave di Cesare e' un intero qualsiasi, anche negativo o maggiore di 26.
- Parola chiave vuota o con caratteri non alfabetici: `ValueError`.
- Esempio noto: `vigenere("ATTACKATDAWN", "LEMON") == "LXFOPVEFRNHR"`.

Scrivi `test_cifrario.py` con almeno 7 test: andata e ritorno, l'esempio noto, punteggiatura, errori.

Regole: lavorate solo dentro questa cartella. I test si scrivono con unittest in file test_*.py e devono passare con `python -m unittest` eseguito dentro la cartella.

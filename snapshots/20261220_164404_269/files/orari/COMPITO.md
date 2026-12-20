# orari: durate in testo e in minuti (ci sono dei bug)

`orari.py` esiste gia' ma alcuni test di `test_orari.py` falliscono. Trova e correggi i bug in `orari.py`.

- `in_minuti(testo)`: accetta "90m", "2h", "1h 30m", "1h30m" e la forma con i due punti "1:30" (minuti sempre
  di due cifre, da 00 a 59). Testo vuoto o non valido: `ValueError`. Con le ore presenti i minuti devono
  essere meno di 60 ("1h 75m" non e' valido).
- `formatta(minuti)`: "1h 30m", "2h" per le ore tonde, "45m", "0m" per zero. Minuti negativi: `ValueError`.
- `somma(durate)`: somma una lista di durate in testo e restituisce il totale formattato.

Regole: lavorate solo dentro questa cartella. I test sono gia' scritti e descrivono il comportamento giusto: NON modificate, rinominate o cancellate i file test_*.py. Il lavoro e' finito quando `python -m unittest` eseguito dentro la cartella passa tutti i test.

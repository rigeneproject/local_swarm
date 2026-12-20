# intervalli: unione di intervalli

Scrivi `intervalli.py` in modo che tutti i test di `test_intervalli.py` passino.

- Un intervallo e' una coppia (inizio, fine) con inizio <= fine; se inizio > fine: `ValueError`.
- `unisci(intervalli)`: unisce gli intervalli che si sovrappongono o si toccano e restituisce una lista di
  tuple in ordine crescente. La lista ricevuta non va modificata.
- `totale(intervalli)`: somma delle lunghezze dopo l'unione.
- `buchi(intervalli)`: gli spazi vuoti tra un intervallo unito e il successivo.

Regole: lavorate solo dentro questa cartella. I test sono gia' scritti e descrivono il comportamento giusto: NON modificate, rinominate o cancellate i file test_*.py. Il lavoro e' finito quando `python -m unittest` eseguito dentro la cartella passa tutti i test.

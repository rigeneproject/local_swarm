# saldo: movimenti di cassa (ci sono dei bug)

`saldo.py` esiste gia' ma alcuni test di `test_saldo.py` falliscono. Trova e correggi i bug in `saldo.py`.

- Un movimento e' un dizionario: `{"data": "AAAA-MM-GG", "importo": "12.50", "tipo": "entrata" | "uscita"}`.
- `saldo(movimenti)`: entrate meno uscite, come `Decimal`, senza errori sui centesimi.
- `per_mese(movimenti)`: dizionario `{"AAAA-MM": Decimal}` con il saldo di ogni mese.
- `maggiore_uscita(movimenti)`: il movimento di uscita con l'importo piu' grande, `None` se non ci sono uscite.
- Un tipo diverso da entrata o uscita: `ValueError`.

Regole: lavorate solo dentro questa cartella. I test sono gia' scritti e descrivono il comportamento giusto: NON modificate, rinominate o cancellate i file test_*.py. Il lavoro e' finito quando `python -m unittest` eseguito dentro la cartella passa tutti i test.

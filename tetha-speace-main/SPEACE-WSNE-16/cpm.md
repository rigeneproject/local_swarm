# CPM01 · Simulazione consultiva

Ogni contesa genera tre richieste ipotetiche indipendenti. Scarto include anche il rifiuto della nuova copia. L’ultima colonna conta gli scarti con rinvio per cui almeno una delle altre due funzioni avrebbe avuto un nodo disponibile.

| Gruppo | Contese | Nodo A | Nodo B | Rinvii | Scarti con rinvio | Con alternativa |
|---|---:|---:|---:|---:|---:|---:|
| KEEP | 188 | 234 | 140 | 190 | 67 | 12 |
| LRU | 476 | 699 | 314 | 415 | 141 | 25 |
| LFU | 302 | 425 | 196 | 285 | 92 | 10 |
| COST | 245 | 314 | 196 | 225 | 62 | 0 |
| UTIL | 189 | 231 | 145 | 191 | 66 | 11 |
| MIX | 278 | 358 | 207 | 269 | 78 | 4 |

Il modello di costo C appartiene a [0,1]. I nodi simulati usano i profili illustrativi di CPM01. Il nodo A parte da 8 secondi, qualità 0,86 e 1440 joule. B parte da 13 secondi, qualità 0,75 e 1040 joule. Tempi ed energia sono moltiplicati per 1+C. Entrambi hanno 512 MiB disponibili per una richiesta di 256 MiB. Le attese sintetiche da 0 a 40 secondi dipendono solo da seme, politica, visita e nodo. CPM applica un limite di 30 secondi con memoria storica vuota. Nessuna esecuzione o prenotazione.

SHA-256 del modulo CPM01 verificato in questa prova

f4b531cb4856ea28e54816b6a334fe87389547f8e509fd019c0417a5ac856238

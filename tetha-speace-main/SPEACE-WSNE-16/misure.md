# WSNE-16 · Confronti appaiati

Media entro seme su tre politiche E2 e due ordini, poi sui dieci semi. Gli intervalli bootstrap al 95% sono descrittivi. La MSE al ritorno valuta soltanto contesti già osservati, prima dei passi di ottimizzazione.

## Ritorni e costo di riapprendimento

| Gruppo | Prima della scelta | Dopo la scelta | MSE ≤ 0,05 /480 | A 8 passi | A 24 passi | MSE globale | Oblio sospese |
|---|---|---|---|---|---|---|---|
| KEEP | 0.27216 | 0.05189 | 351 | 0.00605 | 0.00108 | 0.00429 | 0.00032 |
| LRU | 0.27243 | 0.23352 | 59 | 0.02318 | 0.00460 | 0.00467 | 0.00060 |
| LFU | 0.27231 | 0.13928 | 235 | 0.01528 | 0.00304 | 0.00455 | 0.00060 |
| COST | 0.27200 | 0.06964 | 293 | 0.00764 | 0.00133 | 0.00430 | 0.00043 |
| UTIL | 0.27229 | 0.05111 | 350 | 0.00586 | 0.00105 | 0.00429 | 0.00032 |
| MIX | 0.27237 | 0.08188 | 261 | 0.00854 | 0.00145 | 0.00429 | 0.00043 |

## MSE al ritorno per ordine e funzione

| Gruppo | Prodotto prima | Media prima | Somma | Prodotto | Media quadratica |
|---|---|---|---|---|---|
| KEEP | 0.05018 | 0.05360 | 0.16736 | 0.01470 | 0.01210 |
| LRU | 0.22028 | 0.24677 | 0.16515 | 0.37278 | 0.13986 |
| LFU | 0.15793 | 0.12064 | 0.08721 | 0.22703 | 0.08625 |
| COST | 0.07038 | 0.06890 | 0.08308 | 0.01513 | 0.11519 |
| UTIL | 0.05209 | 0.05013 | 0.16598 | 0.01003 | 0.01562 |
| MIX | 0.08142 | 0.08233 | 0.11316 | 0.02197 | 0.12093 |

## Decisioni su 60 traiettorie

| Gruppo | Contese | Rifiuti | Espulsioni | Aperture | Riusi | Fusioni |
|---|---|---|---|---|---|---|
| KEEP | 188 | 188 | 0 | 120 | 354 | 0 |
| LRU | 476 | 0 | 476 | 597 | 64 | 1 |
| LFU | 302 | 60 | 242 | 362 | 240 | 0 |
| COST | 245 | 149 | 96 | 216 | 297 | 0 |
| UTIL | 189 | 183 | 6 | 126 | 353 | 0 |
| MIX | 278 | 132 | 146 | 266 | 264 | 0 |

## Esame finale congelato

| Gruppo | Somma /60 | Prodotto /60 | Media /60 | Coppie /180 | Scelte /5760 | MSE bilanciata | MSE esterna |
|---|---|---|---|---|---|---|---|
| KEEP | 0 | 59 | 59 | 118 | 3776 | 0.03213 | 0.16235 |
| LRU | 60 | 24 | 30 | 114 | 3840 | 0.05571 | 0.19646 |
| LFU | 60 | 30 | 30 | 120 | 3840 | 0.05359 | 0.18660 |
| COST | 32 | 60 | 28 | 120 | 3840 | 0.02929 | 0.14233 |
| UTIL | 5 | 60 | 55 | 120 | 3840 | 0.03037 | 0.15546 |
| MIX | 22 | 60 | 38 | 120 | 3840 | 0.02972 | 0.14624 |

## Contrasti di ritorno e costo sul flusso

| Coppia | Riduzione | Vittorie /10 | Δ MSE al ritorno | Δ MSE globale |
|---|---|---|---|---|
| KEEP − LRU | 77.78% | 10 | -0.18163 [-0.18907, -0.17179] | -0.00038 [-0.00049, -0.00026] |
| LFU − LRU | 40.36% | 10 | -0.09424 [-0.09824, -0.08893] | -0.00012 [-0.00021, -0.00002] |
| COST − LRU | 70.18% | 10 | -0.16389 [-0.16918, -0.15769] | -0.00038 [-0.00047, -0.00027] |
| UTIL − KEEP | 1.51% | 1 | -0.00078 [-0.00587, 0.00291] | -0.00000 [-0.00000, 0.00000] |
| UTIL − LRU | 78.11% | 10 | -0.18241 [-0.18762, -0.17675] | -0.00038 [-0.00050, -0.00026] |
| MIX − KEEP | -57.78% | 1 | 0.02998 [0.01801, 0.03880] | -0.00000 [-0.00005, 0.00004] |
| MIX − LRU | 64.94% | 10 | -0.15165 [-0.15628, -0.14708] | -0.00038 [-0.00047, -0.00029] |
| MIX − LFU | 41.22% | 10 | -0.05741 [-0.06449, -0.05152] | -0.00026 [-0.00031, -0.00019] |
| MIX − COST | -17.57% | 1 | 0.01224 [0.00747, 0.01681] | -0.00000 [-0.00003, 0.00002] |
| MIX − UTIL | -60.20% | 0 | 0.03077 [0.02260, 0.03775] | -0.00000 [-0.00005, 0.00004] |

Criterio primario MIX rispetto a LRU superato.

# WSNE-17 · Confronti appaiati

Media entro seme su tre politiche E2 e due flussi, poi sui dieci semi. Gli intervalli bootstrap al 95% sono descrittivi. La MSE al ritorno valuta soltanto contesti già osservati, prima dei passi di ottimizzazione.

## Ritorni e costo di riapprendimento

| Gruppo | Prima della scelta | Dopo la scelta | MSE ≤ 0,05 /780 | A 8 passi | A 24 passi | MSE globale | Oblio sospese |
|---|---|---|---|---|---|---|---|
| UTIL | 0.25575 | 0.07982 | 546 | 0.00972 | 0.00203 | 0.00423 | 0.00070 |
| COST | 0.25619 | 0.07245 | 494 | 0.00833 | 0.00140 | 0.00412 | 0.00105 |
| MIX | 0.25610 | 0.06612 | 524 | 0.00745 | 0.00132 | 0.00409 | 0.00102 |
| PRED | 0.25616 | 0.08029 | 532 | 0.00945 | 0.00200 | 0.00423 | 0.00070 |
| FIX | 0.25559 | 0.07373 | 506 | 0.00831 | 0.00148 | 0.00413 | 0.00102 |
| META | 0.25548 | 0.07236 | 509 | 0.00831 | 0.00145 | 0.00411 | 0.00102 |
| MCP | 0.25583 | 0.07055 | 506 | 0.00799 | 0.00140 | 0.00411 | 0.00102 |

## Errore di ritorno per flusso e previsione della domanda

| Gruppo | REV | REV 8–13 | REV 14–20 | IID | Brier REV | Brier IID |
|---|---|---|---|---|---|---|
| UTIL | 0.08206 | 0.03627 | 0.12130 | 0.07759 | 0.24003 | 0.27297 |
| COST | 0.07375 | 0.08976 | 0.06003 | 0.07115 | 0.24019 | 0.27321 |
| MIX | 0.06973 | 0.07568 | 0.06463 | 0.06251 | 0.24079 | 0.27297 |
| PRED | 0.08324 | 0.03961 | 0.12064 | 0.07734 | 0.24003 | 0.27297 |
| FIX | 0.07847 | 0.08567 | 0.07230 | 0.06899 | 0.24079 | 0.27321 |
| META | 0.07469 | 0.08567 | 0.06528 | 0.07004 | 0.24107 | 0.27321 |
| MCP | 0.07366 | 0.08335 | 0.06535 | 0.06744 | 0.24107 | 0.27321 |

Brier binario medio sulle tre funzioni, una previsione per funzione prima di ricevere gli esempi. Il valore di riferimento per probabilità costante 1/3 è 2/9 = 0,22222. Valori inferiori sono preferibili.

## Gestione delle versioni su 60 traiettorie

| Gruppo | Contese | Rifiuti | Espulsioni | Aperture | Riusi | Fusioni |
|---|---|---|---|---|---|---|
| UTIL | 284 | 195 | 89 | 213 | 560 | 4 |
| COST | 334 | 242 | 92 | 216 | 502 | 4 |
| MIX | 302 | 137 | 165 | 289 | 533 | 4 |
| PRED | 296 | 192 | 104 | 228 | 545 | 4 |
| FIX | 320 | 181 | 139 | 263 | 516 | 4 |
| META | 318 | 184 | 134 | 258 | 519 | 4 |
| MCP | 321 | 185 | 136 | 260 | 516 | 4 |

## Meta-apprendimento nelle contese

| Gruppo | Offerte con pesi diversi da 0,25 | UTIL | COST | MIX | PRED |
|---|---|---|---|---|---|
| FIX | 0 | 0.25000 | 0.25000 | 0.25000 | 0.25000 |
| META | 180 | 0.24947 | 0.24927 | 0.25319 | 0.24807 |
| MCP | 183 | 0.24905 | 0.24965 | 0.25356 | 0.24775 |

I pesi sono mediati prima per traiettoria e poi tra traiettorie. MCP applica l’indice di risorse dopo questa combinazione.

A parità di stato, il moltiplicatore CPM01 modifica lo scarto in 11 delle 321 contese di MCP. Il confronto con META misura anche le successive differenze di storia.

## Stima del lavoro di recupero per traiettoria

| Gruppo | Ritorni sopra soglia | Secondi GPU stimati | Joule GPU stimati |
|---|---|---|---|
| UTIL | 3.900 | 0.12393 | 3.10139 |
| COST | 4.767 | 0.15176 | 3.66198 |
| MIX | 4.267 | 0.13587 | 3.28100 |
| PRED | 4.133 | 0.13139 | 3.26603 |
| FIX | 4.567 | 0.14544 | 3.52943 |
| META | 4.517 | 0.14386 | 3.48800 |
| MCP | 4.567 | 0.14541 | 3.51551 |

Si imputa un solo lavoro GPU secondo il profilo selezionato per ogni ritorno con MSE superiore a 0,05. Le stime non misurano il consumo del simulatore e non implicano che un lavoro sia sufficiente al recupero.

## Esame finale a pesi congelati

| Gruppo | Somma /60 | Prodotto /60 | Media /60 | Coppie /180 | Scelte /5760 | MSE bilanciata | MSE esterna |
|---|---|---|---|---|---|---|---|
| UTIL | 38 | 41 | 39 | 118 | 3840 | 0.04289 | 0.17457 |
| COST | 22 | 60 | 36 | 118 | 3776 | 0.03081 | 0.15622 |
| MIX | 22 | 58 | 39 | 119 | 3840 | 0.03135 | 0.15672 |
| PRED | 29 | 52 | 37 | 118 | 3840 | 0.03441 | 0.16095 |
| FIX | 24 | 54 | 39 | 117 | 3840 | 0.03387 | 0.16022 |
| META | 25 | 54 | 39 | 118 | 3840 | 0.03440 | 0.16054 |
| MCP | 24 | 55 | 38 | 117 | 3808 | 0.03351 | 0.15960 |

## Contrasti appaiati

| Coppia | Riduzione | Vittorie /10 | Δ MSE al ritorno | Δ MSE globale |
|---|---|---|---|---|
| PRED − UTIL | -0.59% | 3 | 0.00047 [-0.00224, 0.00310] | -0.00000 [-0.00001, 0.00002] |
| META − UTIL | 9.35% | 5 | -0.00746 [-0.02463, 0.00993] | -0.00012 [-0.00022, -0.00003] |
| META − COST | 0.12% | 6 | -0.00009 [-0.00589, 0.00538] | -0.00001 [-0.00003, 0.00002] |
| META − MIX | -9.44% | 4 | 0.00624 [0.00025, 0.01277] | 0.00003 [-0.00001, 0.00006] |
| META − PRED | 9.88% | 5 | -0.00793 [-0.02634, 0.01069] | -0.00012 [-0.00022, -0.00003] |
| META − FIX | 1.85% | 3 | -0.00137 [-0.00517, 0.00137] | -0.00001 [-0.00004, 0.00000] |
| META − MCP | -2.57% | 1 | 0.00181 [-0.00022, 0.00460] | 0.00000 [-0.00000, 0.00001] |
| MCP − UTIL | 11.62% | 6 | -0.00927 [-0.02546, 0.00720] | -0.00012 [-0.00022, -0.00004] |
| MCP − META | 2.51% | 3 | -0.00181 [-0.00460, 0.00022] | -0.00000 [-0.00001, 0.00000] |

Criterio primario META rispetto a FIX non superato.

## Scarto di Brier rispetto alla probabilità costante 1/3

| Gruppo | REV | IID |
|---|---|---|
| UTIL | 0.01780 [-0.01219, 0.04228] | 0.05075 [0.03770, 0.06314] |
| COST | 0.01796 [-0.01112, 0.04188] | 0.05099 [0.03832, 0.06318] |
| MIX | 0.01857 [-0.00908, 0.04148] | 0.05075 [0.03770, 0.06314] |
| PRED | 0.01780 [-0.01219, 0.04228] | 0.05075 [0.03770, 0.06314] |
| FIX | 0.01857 [-0.00908, 0.04148] | 0.05099 [0.03832, 0.06318] |
| META | 0.01885 [-0.00883, 0.04193] | 0.05099 [0.03832, 0.06318] |
| MCP | 0.01885 [-0.00883, 0.04193] | 0.05099 [0.03832, 0.06318] |

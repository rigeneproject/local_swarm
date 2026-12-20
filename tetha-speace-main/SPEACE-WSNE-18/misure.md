# WSNE-18 · Confronti appaiati

Medie su tre politiche E2 entro seme e poi sui dieci semi. Intervalli bootstrap appaiati al 95%. Valori più bassi sono preferibili per MSE e Brier.

## Previsione prima del ciclo sulla stessa traiettoria MIX

| Modello | Brier STR | Periodico I | Persistente | Periodico II | Transizioni 18 e 28 | Brier IID |
|---|---|---|---|---|---|---|
| Breve (2) | 0.24443 | 0.30823 | 0.11113 | 0.31391 | 0.30667 | 0.24603 |
| Media (5) | 0.21468 | 0.26570 | 0.09141 | 0.28694 | 0.34661 | 0.23730 |
| Lunga (12) | 0.22161 | 0.24355 | 0.12492 | 0.29636 | 0.34035 | 0.23193 |
| Tre scale | 0.22272 | 0.27103 | 0.10677 | 0.29035 | 0.32899 | 0.23471 |
| EWMA | 0.24247 | 0.31681 | 0.05273 | 0.35787 | 0.47123 | 0.27280 |
| REG | 0.13783 | 0.13959 | 0.09453 | 0.17936 | 0.40167 | 0.24817 |

Il riferimento uniforme ha Brier 0,22222. Il ritardo è il numero di osservazioni della nuova fase già acquisite quando il regime corretto viene previsto per la prima volta. Vale 10 se il riconoscimento manca.

## Identificazione del regime e del periodo sulla traiettoria MIX

| Fase | Quota etichette corrette | Ritardo medio | Mancati /30 |
|---|---|---|---|
| Periodo 3 iniziale | 0.46000 | 5.40000 | 0 |
| Persistenza | 0.64000 | 3.00000 | 0 |
| Periodo 3 di ritorno | 0.40667 | 5.73333 | 1 |

In IID la quota di riconoscimenti spuri di struttura è 17.44%. A ciclo concluso, la funzione cambiata viene individuata nel 98.22% dei casi STR e nel 99.44% dei casi IID.

## MSE al ritorno e controllo delle altre competenze

| Politica | Flusso | Dopo scelta | Dopo 8 passi | Dopo 24 passi | MSE globale | Oblio sospese | Coppie finali /90 |
|---|---|---|---|---|---|---|---|
| MIX | STR | 0.05960 | 0.00628 | 0.00119 | 0.00481 | 0.00017 | 60 |
| PRED | STR | 0.06346 | 0.00646 | 0.00132 | 0.00489 | 0.00019 | 60 |
| REG | STR | 0.05619 | 0.00601 | 0.00115 | 0.00482 | 0.00017 | 60 |
| MIX | IID | 0.06995 | 0.00740 | 0.00136 | 0.00490 | 0.00015 | 60 |
| PRED | IID | 0.08412 | 0.00885 | 0.00171 | 0.00495 | 0.00017 | 60 |
| REG | IID | 0.07028 | 0.00742 | 0.00137 | 0.00490 | 0.00015 | 60 |

## Decisioni per flusso

| Politica | Flusso | Contese | Scarto diverso da MIX¹ | Rifiuti | Espulsioni | Riusi | Successi /900 |
|---|---|---|---|---|---|---|---|
| MIX | STR | 299 | 0 | 161 | 138 | 628 | 621 |
| PRED | STR | 282 | 169 | 212 | 70 | 645 | 632 |
| REG | STR | 280 | 31 | 174 | 106 | 644 | 639 |
| MIX | IID | 343 | 0 | 142 | 201 | 589 | 577 |
| PRED | IID | 361 | 204 | 233 | 128 | 570 | 559 |
| REG | IID | 343 | 1 | 141 | 202 | 589 | 577 |

¹ Scelta alternativa ricalcolata nello stesso stato locale. Il successo indica MSE ≤ 0,05 prima del riaddestramento.

## Contrasti appaiati

| Coppia | Riduzione | Vittorie /10 | Differenza e intervallo |
|---|---|---|---|
| STR Brier REG − EWMA | 43.16% | 10 | -0.10464 [-0.11382, -0.09516] |
| STR Brier REG − mean | 38.11% | 10 | -0.08489 [-0.09423, -0.07539] |
| STR MSE REG − MIX | 5.73% | 7 | -0.00342 [-0.00622, -0.00086] |
| STR MSE REG − PRED | 11.46% | 7 | -0.00727 [-0.01457, 0.00012] |
| IID Brier REG − EWMA | 9.03% | 10 | -0.02464 [-0.03265, -0.01631] |
| IID Brier REG − mean | -5.73% | 1 | 0.01346 [0.00558, 0.02300] |
| IID MSE REG − MIX | -0.47% | 0 | 0.00033 [0.00000, 0.00098] |
| IID MSE REG − PRED | 16.45% | 8 | -0.01384 [-0.02662, -0.00265] |

Differenza globale REG meno MIX in STR pari a 0.00001 [-0.00001, 0.00005].

Previsione supera il criterio primario.

Allocazione supera il criterio primario.

# SIK-ECR-03 · Grafo delle capacità federate

[Specifica SIK-FED](sik-fed.md) · [Modello](../../examples/ecr_fed.json) · [Implementazione](../../spece_macro/ecr_fed.py) · [Rapporto](../../reports/ecr-03.json) · [Test](../../tests/test_federation.py)

## Riproduzione offline

Dalla radice del progetto con Python 3.10 o successivo, senza dipendenze aggiuntive per questi due moduli.

```powershell
python -m spece_macro.fed_map
python -m spece_macro.ecr_fed
python -m unittest tests.test_federation -v
```

I moduli stampano JSON e non modificano i file. Il test di riferimento confronta entrambi i risultati ricalcolati con i rapporti versionati. Le simulazioni usano [ECR-01](../../examples/ecr.json), la verifica dei cicli di [ECR-02](ecr-02.md) e la fotografia corrente di [FED-MAP](../../examples/fed_map.json). Tutti i dati dei partner sono inventati.

## Modello

La disponibilità locale distingue native e latent. Una stessa capacità può avere più offerte esterne, ciascuna con stato external-observed, federable o federated. L'ultimo termine indica esclusivamente un'ipotesi di scenario. Il vincolo di risorse viene valutato a parte. Un'offerta osservata non entra mai nell'inventario locale.

Una relazione simulata riguarda un solo partner e una sola capacità. Richiede corrispondenza di identità e operatore, termini, scopo, capacità, finestra temporale con fine esclusiva, consensi, gate locali di entrambi, dwell e assenza di revoca. I valori sono booleani sintetici, senza verifica crittografica. Ogni scenario è una fotografia indipendente. Nessun evento riattiva un trattato.

Il grafo parte dall'obiettivo dispatch. La visita dei prerequisiti conta una sola volta le dipendenze condivise, conserva anche i prerequisiti locali di un'offerta esterna e rifiuta cicli. La messaggistica è già disponibile per ipotesi. Il piano locale richiede twin e dispatch. L'alternativa sostituisce solo il costo di twin con una stima del costo locale dello scambio, comprensiva del coordinamento. Il saldo è additivo e non misura il consumo del partner.

## Risultati sintetici

Ogni caso dispone di 16 MiB e 5 centesimi ipotetici. Il piano locale richiede 8 secondi CPU, 6 MiB e 3 centesimi. Quello cooperativo richiede 4 secondi CPU, 3 MiB e 4 centesimi.

| Caso | CPU disponibile | Locale | Cooperativo |
|---|---:|---|---|
| Isolamento | 6 s | Mancano 2 s | Nessun trattato attivo |
| Cooperazione | 6 s | Mancano 2 s | Fattibile |
| Perdita partner | 6 s | Mancano 2 s | Indisponibile |
| Scadenza | 6 s | Mancano 2 s | Finestra chiusa |
| Revoca | 6 s | Mancano 2 s | Escluso |
| Ripristino locale dopo revoca | 8 s | Fattibile | Escluso |
| Risorse ridotte | 3 s | Mancano 5 s | Manca 1 s |
| Diniego | 6 s | Mancano 2 s | Escluso |

Con 6 secondi CPU l'obiettivo dipende dal partner. La continuità del compito richiede una riserva locale di 2 secondi CPU o il rinvio. La riduzione del costo CPU locale comporta un centesimo aggiuntivo. Il rapporto non dimostra un risparmio globale, la qualità di una decisione o un beneficio reciproco. Non simula trasmissioni, confronto scientifico tra modelli, delega transitiva o accordi multipartner.

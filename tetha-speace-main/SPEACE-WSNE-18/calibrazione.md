# Recuperi completi FG sulla RTX 3060 Laptop

Tempi ed energia media per recupero. Ogni cella indica calibrazione / validazione con quattro blocchi da sei visite per la prima e due blocchi da sei per la seconda. Si eseguono sempre 24 aggiornamenti anche quando il richiamo è già accurato.

## Con simulazione CPU concorrente

| Funzione | Copia | ms | J GPU | Successo | Impulsi E2 |
|---|---|---:|---:|---:|---:|
| Somma | rimossa | 83.97 / 83.33 | 1.545 / 1.426 | 100.0% / 100.0% | 1 |
| Somma | disponibile | 74.81 / 86.49 | 1.470 / 1.536 | 100.0% / 100.0% | 0 |
| Prodotto | rimossa | 82.16 / 78.41 | 1.609 / 1.312 | 100.0% / 100.0% | 6 |
| Prodotto | disponibile | 78.04 / 75.30 | 1.488 / 1.237 | 100.0% / 100.0% | 7 |
| Media quadratica | rimossa | 75.07 / 74.48 | 1.456 / 1.366 | 100.0% / 100.0% | 4 |
| Media quadratica | disponibile | 77.23 / 77.56 | 1.544 / 1.386 | 100.0% / 100.0% | 0 |

Senza copia su 108 visite si misurano 79.85 ms e 1.480 J per visita.

Con copia su 108 visite si misurano 77.72 ms e 1.463 J per visita.

Differenza con copia meno senza copia -0.0178 J [-0.0928, +0.0696]. Intervallo descrittivo al 95% da 10000 ricampionamenti appaiati dei sei stati iniziali dopo la media sulle tre funzioni.

[Dati e profili CPM01](energia.json)

## Con simulazione CPU conclusa

| Funzione | Copia | ms | J GPU | Successo | Impulsi E2 |
|---|---|---:|---:|---:|---:|
| Somma | rimossa | 59.04 / 64.38 | 1.375 / 1.130 | 100.0% / 100.0% | 1 |
| Somma | disponibile | 56.82 / 60.56 | 1.245 / 0.988 | 100.0% / 100.0% | 0 |
| Prodotto | rimossa | 57.78 / 60.96 | 1.232 / 1.084 | 100.0% / 100.0% | 6 |
| Prodotto | disponibile | 57.69 / 59.61 | 1.248 / 1.126 | 100.0% / 100.0% | 7 |
| Media quadratica | rimossa | 59.65 / 60.44 | 1.255 / 0.981 | 100.0% / 100.0% | 4 |
| Media quadratica | disponibile | 57.58 / 60.47 | 1.323 / 1.141 | 100.0% / 100.0% | 0 |

Senza copia su 108 visite si misurano 59.86 ms e 1.213 J per visita.

Con copia su 108 visite si misurano 58.31 ms e 1.210 J per visita.

Differenza con copia meno senza copia -0.0037 J [-0.0807, +0.0539]. Intervallo descrittivo al 95% da 10000 ricampionamenti appaiati dei sei stati iniziali dopo la media sulle tre funzioni.

[Dati e profili CPM01](isolata/energia.json)

Il contatore NVML misura l’intera GPU, incluso il fondo. Il cronometro include la parte host e le sincronizzazioni. Il valore SI registra la massa della penalità applicata. Gli impulsi sono attivazioni del regolatore E2, mentre il ripasso usa 32 esempi per passo in tutte le visite. I profili CPM01 sono consultivi e non modificano il benchmark.

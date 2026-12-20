# CPM01 · Misure locali di riapprendimento

NVIDIA GeForce RTX 3060 Laptop GPU · PyTorch 2.9.1+cu128 · CUDA 12.8

Le colonne riportano calibrazione / validazione. Ogni condizione usa 60 prove di calibrazione e 24 indipendenti di validazione. Il successo richiede MSE ≤ 0,05 su 1024 punti nuovi. L’asterisco segnala il profilo scelto dal confronto dei punteggi CPM01.

| Funzione | Passi | Durata media (ms) | Energia GPU media (J) | Successi | Picco allocato (MiB)¹ | R scelto |
|---|---:|---:|---:|---:|---:|---:|
| Somma | 8 | 10.18 / 11.29 | 0.238 / 0.211 | 98.3% / 100.0% | 19.14 | — |
| Somma | 24 * | 32.08 / 32.32 | 0.758 / 0.793 | 100.0% / 100.0% | 19.89 | 0.5910 |
| Prodotto | 8 | 10.86 / 10.10 | 0.249 / 0.177 | 68.3% / 62.5% | 19.14 | — |
| Prodotto | 24 * | 32.00 / 30.36 | 0.863 / 0.649 | 100.0% / 100.0% | 19.89 | 0.6309 |
| Media quadratica | 8 | 11.23 / 11.05 | 0.250 / 0.390 | 95.0% / 100.0% | 19.14 | — |
| Media quadratica | 24 * | 31.46 / 28.77 | 0.759 / 0.676 | 100.0% / 100.0% | 19.89 | 0.5857 |
| Differenza | 8 | 12.27 / 10.40 | 0.301 / 0.231 | 0.0% / 0.0% | 19.14 | — |
| Differenza | 24 * | 34.08 / 31.50 | 0.833 / 0.734 | 3.3% / 0.0% | 19.89 | 0.9609 |
| Seno | 8 | 10.32 / 9.96 | 0.224 / 0.274 | 35.0% / 25.0% | 19.14 | — |
| Seno | 24 * | 35.85 / 29.17 | 0.849 / 0.816 | 95.0% / 95.8% | 19.89 | 0.6781 |

¹ Massimo di calibrazione per blocco di dodici modelli residenti. Il dato PyTorch esclude il contesto CUDA e la memoria riservata ma non allocata.

Rispetto alla validazione, lo scarto assoluto medio sulle dieci configurazioni è pari a 8.72% per il tempo, 20.58% per l’energia e 2.67 punti percentuali per i successi.

Ogni replica parte da 48 passi sulla regola opposta. Si alternano i due versi. I due budget usano gli stessi semi in blocchi con ordine randomizzato. Cronometro monotono delimitato da sincronizzazioni CUDA e differenza del contatore cumulativo NVML in millijoule. Medie per replica ottenute dividendo i totali dei blocchi per dodici. Le finestre includono il consumo complessivo della GPU durante gli aggiornamenti, senza sottrazione del fondo. Sono esclusi preriscaldamento, costruzione dei dati, preaddestramento, trasferimento iniziale e valutazione. Le prove misurano il modello FG isolato con Adam, senza ripasso E2 o penalità SI. Non misurano il consumo del sistema completo.

Per ogni funzione il programma interroga CPM01 separatamente su due durate di addestramento sullo stesso dispositivo e seleziona il punteggio maggiore. Il confronto usa solo i cinque blocchi di calibrazione. R media quota di insuccessi, tempo e joule, normalizzando ciascuno degli ultimi due con il massimo scelto sulle cinque funzioni.

[Profili e risposte CPM01](profili.json) · [Contatori e risultati dei blocchi](blocchi.jsonl)

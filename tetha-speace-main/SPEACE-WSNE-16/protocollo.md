# WSNE-16 · Protocollo precedente alle prove

Portare la domanda a tre funzioni con due regole ciascuna e mantenere il tetto F2 di WSNE-15, 4735 pesi attivi più due copie da 883. Sedici cicli. La prima funzione cambia ai cicli 5, 8, 11, 14, la seconda ai cicli 6, 10, 13, 16 e la somma ai cicli 7, 12, 15. Ogni cambio alterna f e 1−f. Nel flusso PM la prima è il prodotto e la seconda la media quadratica. In MP si invertono. Differenza e seno sospesi ai cicli 5–7. Semi 1901–1910 con cinque rotazioni e inverse, politiche E2 51–53. Stesse sequenze e dati entro coppia. Nessun accesso del decisore a calendario, contesto reale o test.

Ereditare scelta con 16 esempi, maturazione a due visite, SI e fusione F2. A ogni richiesta matura con due posti pieni confrontare le due versioni inattive e quella che si vorrebbe archiviare. Eliminare il minimo, rifiutare se il minimo è la candidata. Pareggi risolti per uso più remoto e poi indice. Usare solo osservazioni concluse. Per ogni versione mantenere ultimo uso e numero di visite attive, azzerati alla creazione. Conservare per funzione due scalari anche dopo lo scarto dei pesi.

- LRU valuta l’ultima visita della versione.
- LFU valuta il numero di visite della versione.
- COST stima la difficoltà di riapprendimento per funzione con MSE di addestramento dopo otto passi, trasformata in e/(e+0,02), osservata alla prima visita e quando la versione attiva prima della scelta supera 0,08 e nessun riuso riesce. Media esponenziale con peso 0,5 sul nuovo dato.
- UTIL stima utilità e opportunità di richiamo con media esponenziale (peso 0,35) della riduzione potenziale di errore, min(1,MSE di supporto della versione attiva prima della scelta / 0,25), moltiplicata per la qualità raggiunta max(0,1−MSE finale/0,08). Aggiornamento dalla seconda visita.
- MIX combina recenza 1/(1+età/5), frequenza n/(n+3), COST e UTIL. Pesi 0,15, 0,15, 0,50−0,25p e 0,20+0,25p, con p pari alla quota delle ultime dieci visite con errore di supporto attivo sopra 0,08.
- KEEP controllo F2 senza espulsione.

CPM01 locale in modalità bounded consultiva parallela. Per ogni contesa proporre il nodo per un ipotetico riapprendimento di ciascuna funzione su profili sintetici deterministici, con tempi scalati dalla difficoltà osservata e code variabili. Registrare proposte e rinvii senza inviare lavori o alterare le scelte. Separare risultati cognitivi e simulazione.

Primario MSE subito dopo la scelta e prima dell’addestramento sugli otto ritorni a regole già viste. MIX supera LRU se riduzione ≥ 10%, almeno sette vittorie su dieci semi e aumento della MSE globale (cicli 5–16) ≤ 0,005. Confrontare anche le altre strategie, riportare separatamente PM e MP. Secondari quota di ritorni con MSE ≤ 0,05, costo residuo dopo otto passi, espulsioni, rifiuti, riusi, conservazione delle sospese e coesistenza finale sulle tre funzioni con protocollo WSNE-14. Media entro seme su politiche e flussi, bootstrap appaiato descrittivo 95%, 10000 ricampionamenti dei dieci semi, seme 2026. Esplorativo senza correzioni multiple.

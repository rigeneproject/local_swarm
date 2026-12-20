# WSNE-12 · Protocollo prima delle prove

Riutilizzare il calendario variabile, E2, SI M3-D, memoria e misure WSNE-11 con semi 1501–1510, cinque rotazioni e inverse, politiche 51–53. Dodici cicli e 54 visite. Nessun input dal test, dall’indice di ciclo, da cambi futuri o da esempi sospesi al controllore. Usare soltanto la visita corrente, sonde già in memoria e cinque scalari storici.

Calcolare all’inizio della visita E = clip((MSE su 128 esempi correnti − 0,02)/0,08), I per blocco = parte negativa in valore assoluto del coseno fra gradienti della MSE corrente e delle sonde degli altri compiti in memoria (zero se assenti). Stabilità per competenza iniziale 0,5. Dalla seconda esposizione aggiornare con 0,7 della vecchia stabilità più 0,3 volte clip(1 − MSE prima della visita / 0,08). H è la media delle stabilità delle mappe SI presenti dopo eventuale rilascio, 0,5 senza mappe. Clip limita fra zero e uno.

Applicare a nucleo, moduli e instradatore rispettivamente i fattori clip(b + h H + i I) × (1 − d E)² con b=(0,30 0,02 0,08), h=(0,45 0,15 0,35), i=(0,25 0,30 0,50), d=(0,75 1 0,95). I fattori moltiplicano la penalità normalizzata per i 24 passi della visita. Regola progettata a priori, senza meta-ottimizzazione.

DA e FA usano il controllo completo su rete dinamica e fissa. DE, DI e DH escludono rispettivamente errore (E=0), interferenza (I=0) o storia (H=0,5) dal solo controllore della rete dinamica. Riferimenti fissi D111, Dwww, D1ww, FG, F1w di WSNE-11.

Esito primario DA rispetto a Dwww, miglior media dinamica precedente. Richiedere riduzione MSE globale (cicli 5–12) ≥ 10%, almeno sette vittorie su dieci semi, MSE al rientro ≤ riferimento + 0,005 e almeno 81 cambi persistenti su 90. Valutare anche la soglia WSNE-11 rispetto a D111. Secondari DA rispetto a D1ww e alle ablazioni, FA rispetto a FG e F1w, errori esterni, oblio, cambi per regola, guadagni ai cambi e fuori dai cambi. Mantenere definizioni WSNE-11. Media delle tre politiche entro seme, intervalli bootstrap appaiati al 95% sui dieci semi, 10000 ricampionamenti con seme 2026. Esplorativo senza correzioni multiple.

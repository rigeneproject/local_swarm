# WSNE-15 · Protocollo prima delle prove

Riferimento A16 di WSNE-14 su dieci semi 1801–1810, cinque rotazioni e inverse, tre politiche E2 51–53. Stesse cinque funzioni, 12 cicli, 54 visite, SI, supporti da 16 esempi etichettati e 64 episodi finali a pesi congelati. Nessun bit di contesto né calendario al decisore. Ogni versione extra occupa 883 parametri oltre ai 4735 attivi, al massimo una per funzione. Limite sui pesi persistenti della rete e dell’archivio, non sulla RAM di calcolo o sugli stati SI e Adam.

- U5 replica A16 senza limite globale più stretto dei cinque posti naturali.
- B2 mantiene A16 con due posti. Se pieno, nega la creazione e aggiorna la sola versione attiva.
- M2 richiede anche due visite consecutive con MSE finale ≤ 0,04 prima di creare.
- F2 come M2 con fusione verificata. F1 come F2 con un solo posto.
- T2 e G2 ripetono M2 e F2 sotto pressione. Al ciclo 4 della somma aggiungere 0,4 alle sole 16 etichette iniziali di supporto. Gli esempi di apprendimento rimangono puliti. Questo stress artificiale isola un’indicazione di novità ingannevole dopo la maturazione.

Riutilizzare la versione con errore di supporto minore. Creare solo quando l’unica versione ha MSE > 0,08 dopo una visita precedente e supera i vincoli. Alla creazione copiare la testa corrente. Alla fine di una visita con due versioni, provare la media dei rispettivi pesi usando 64 esempi correnti di addestramento. Accettare se la distanza quadratica media fra le uscite è ≤ 0,02 e la MSE della media dei pesi non supera 0,04 né quella attiva più 0,003. Ripulire stati SI e ripasso incompatibili, mantenere il conteggio di maturità del compito in caso di fusione riuscita. Nessun accesso al test per le decisioni.

Primario F2 contro U5. Esigere coesistenza ≥ 54/60, selezione finale ≥ 90%, aumento della MSE bilanciata e al ritorno ≤ 0,005 ciascuno, riduzione delle aperture su funzioni stabili ≥ 50% e tetto rispettato a ogni visita. Confronti B2 e M2 per attribuzione. Primario di stress G2 contro T2. Richiedere almeno una fusione in 24/30 traiettorie, guadagno di coesistenza ≥ 15 punti percentuali, riduzione dell’errore bilanciato ≥ 25% con sette vittorie su dieci semi, aumento MSE globale ≤ 0,005. F1 mostra il costo della scarsità. Misure WSNE-14, intervalli bootstrap descrittivi al 95% con 10000 ricampionamenti appaiati dei semi dopo la media sulle politiche, seme 2026. Esplorativo senza correzioni multiple. CPM01 valutato a parte come pianificatore locale consultivo.

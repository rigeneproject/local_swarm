# WSNE-14 · Protocollo prima delle prove

Ripetere FG di WSNE-13 con 12 cicli, 54 visite, semi 1701–1710 in cinque rotazioni e inverse, politiche E2 51–53. Stesse cinque funzioni, campioni, pause, SI e bilancio di ripasso. Identità della funzione nota. Confrontare cinque condizioni.

- S riscrive il singolo modulo, identico a FG.
- P archivia in parallelo con scrittura esplicita, legge la media delle due uscite senza scegliere.
- E usa il bit di contesto sia in scrittura sia in lettura.
- A1 e A16 non ricevono il bit. Con uno o sedici esempi etichettati iniziali della visita scelgono la versione a MSE minima. Creano una seconda versione se la prima è già stata addestrata e la MSE supera 0,08. Capacità di due versioni per funzione in tutte le condizioni con archivio, compresi i compiti stabili. Nessun segnale dal calendario o dai test.

Conservare solo i pesi del modulo specialistico inattivo (883 parametri), mantenendo condiviso il nucleo vivo. Alla prima separazione clonare la versione corrente. A ogni cambio di versione eliminare memoria di ripasso, mappa SI e storico della funzione corrente prima dell’aggiornamento. Il ripasso usa la versione attiva. In P si media solo in valutazione, addestramento identico a E.

Misurare la MSE al ritorno della media quadratica al ciclo 10 prima di ogni aggiornamento, l’errore dopo 24 passi e la MSE globale sulle cinque regole correnti ai cicli 5–12. A fine addestramento congelare i pesi. Testare prodotto e media quadratica in entrambi i contesti su 1024 punti nuovi, con 16 episodi per coppia in ordine casuale bilanciato. Ogni episodio ha 16 esempi di supporto indipendenti dai test. A1 usa solo il primo. Nessun aggiornamento o creazione nell’esame finale. Comparatore esterno con gli stessi percorsi su punti fuori dominio.

Coesistenza per funzione se una corrispondenza biunivoca fra due moduli e due regole dà MSE ≤ 0,05 per entrambe. Ricavare la corrispondenza a costo minimo da 512 punti di calibrazione separati. Serve solo alla diagnosi. Contare come errata la selezione con versione mancante. Primari per E e A16 separatamente. Richiedere coesistenza ≥ 54/60, MSE bilanciata finale ridotta di almeno il 50% sia contro S sia contro P con almeno sette vittorie su dieci per ciascuno, MSE al ritorno ≤ 0,05 e ridotta almeno del 50% contro S, costo globale ≤ 0,005 rispetto a S. Per A16 anche selezione corretta ≥ 90%. Confrontare A1, errori ai cambi, conservazione delle funzioni sospese e aperture su compiti stabili. Media delle tre politiche entro seme, bootstrap descrittivo appaiato al 95% con 10000 ricampionamenti dei dieci semi, seme 2026. Esplorativo senza correzioni multiple.

# SPEACE-WSNE-02 · Protocollo fissato prima delle prove

Domanda. Con un budget fisso di aggiornamenti, la memoria degli errori
riduce la dimenticanza? Theta aggiunge un beneficio rispetto ad Adam sui pesi?
Esperimento locale su due funzioni della Fase A, indipendente dai suoi dati.

## Disegno

- Rete 2-64-64-1 tanh, Xavier uniforme e bias zero, LAPE da catalogo come
  nel controllo WSNE-01. Ingressi (u − 2, v) per il prodotto uv e (u + 1, v)
  per |u − v|. I due intervalli identificano il compito senza imporre etichette
  contraddittorie. La posizione del compito rimane fissa. Entrambi gli ordini.
- Per funzione e seme, 512 coppie uniformi in [0,1]² per addestramento.
  Valutazione separata su 2048 coppie nuove nello stesso quadrato (ID)
  e 2048 nella cornice [−0,5,1,5]² esterna al quadrato (OOD).
  Nessun accesso ai campioni di conferma durante la taratura.
- 100 aggiornamenti Adam per compito, azzeramento dei momenti al cambio.
  Stessa inizializzazione, sequenze di esempi e primo stadio condiviso fra
  varianti dello stesso metodo. Adam diretto sui pesi (A,C) oppure sui latenti
  di Theta-200M congelato, con correzione residua di WSNE-01 (B,D,E).
- Primo stadio con lotti da 128. Secondo stadio con 96 esempi comuni del
  nuovo compito più 32 nuovi (A,B) oppure 32 ripescati con reinserimento
  da 128 esempi del primo compito. C e D conservano i 128 errori quadratici
  maggiori alla fine del primo stadio, E conserva 128 esempi casuali
  senza selezione per errore. Memoria locale simulata, senza q_speace.
- Taratura separata per metodo con A e B su semi 11,12 in entrambi gli
  ordini. Scegliere fra 0,003, 0,01 e 0,03 minimizzando la media MSE ID
  appena terminato ciascun compito. Stesso tasso per le varianti con memoria.
  Conferma su semi 101–108 in entrambi gli ordini. Nessun arresto anticipato.

## Criteri e analisi

Tutte le grandezze sono errori quadratici medi (MSE) o differenze di MSE.
Mediare prima i due ordini per seme, poi gli otto semi. Intervalli descrittivi
al 95% con bootstrap appaiato di 10000 ricampionamenti dei semi, seme 2026.
Riportare anche gli ordini separati. Soglie operative esplorative, non universali.

- Adattamento se il nuovo errore ID scende almeno del 50% rispetto al cambio.
  Misurarlo anche dopo 20 passi. Acquisizione iniziale con lo stesso criterio.
- Conservazione se il primo compito è stato acquisito e l'aumento medio ID
  dopo il cambio è al massimo 0,01. Una differenza negativa indica recupero.
- Generalizzazione finale ID e OOD come media dei due compiti. Criterio OOD
  se entrambi migliorano rispetto alla rete iniziale e la media finale OOD
  non supera il doppio della media ID. Riportare i valori anche se fallisce.
- Contrasti C−A e D−B per la memoria, D−E per la selezione degli errori,
  B−A e D−C per Theta. Vantaggio di conservazione credibile in questa prova
  se l'intervallo della differenza di dimenticanza è sotto zero e il costo
  medio sul nuovo compito ID non supera 0,01. Nessuna correzione per
  confronti multipli. I risultati riguardano queste funzioni e questo budget.
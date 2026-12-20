# WSNE-10 · Protocollo esplorativo precedente alle prove

## Domanda

La separazione delle competenze migliora conservazione e sostituzione delle
regole a parità approssimata di parametri? Un instradamento appreso sviluppa
specializzazioni utili? Conviene limitare SI alla periferia di una rete?

Riutilizzare il flusso variabile di WSNE-09. Dodici cicli sulle cinque
funzioni della Fase A, identità esplicita, inversione del prodotto dal
ciclo 5, inversione della media quadratica dal 6 al 9 e ritorno al 10.
Nessun dato né ricordo di differenza assoluta e seno fra visita 4 e 8.
54 visite, 512 campioni nuovi uniformi nel quadrato unitario per visita,
24 passi Adam a 0,01 azzerato al cambio, lotti da 128 di cui 32 ricordi
dopo la prima visita. E2 con politiche 51–53, 100 ricordi massimi e 60
durante la pausa. Per E2 confrontare i gradienti dello strato di uscita,
concatenati sui cinque moduli e ponderati dai rispettivi pesi di instradamento.
Test ID su 1024 punti nuovi e OOD su 1024 nella cornice di WSNE-09.
Semi 1301–1310, cinque rotazioni e cinque inverse, con gli stessi dati fra
configurazioni. CPU, FP32. Nessuna taratura sui nuovi semi.

## Architetture

Tanh, uscita lineare. Stessa inizializzazione Xavier per i parametri comuni
delle varianti ibride. Ogni ingresso ha due numeri e cinque indicatori.

| Codice | Rete | Parametri |
|---|---|---:|
| S | MLP condiviso WSNE-09 7-64-64-1 | 4737 |
| I | Cinque MLP indipendenti 7-26-26-1 assegnati per compito | 4685 |
| F | Nucleo 7-40 e cinque moduli 40-21-1, assegnati per compito | 4735 |
| U | Come F con media uniforme dei cinque moduli | 4735 |
| D | Come F con instradamento appreso lineare 7-5 e softmax | 4775 |

D usa sia coordinate sia indicatori, combina le uscite con pesi continui
e apprende per gradiente della perdita del compito. Nessuna assegnazione
prefissata in D e nessuna penalità di bilanciamento. Il numero di pesi
attivi e il costo di calcolo possono differire.

## Protezioni

- 0: nessuna protezione SI.
- G: SI su tutti i parametri. Tre acquisizioni valide consecutive, MSE
  di addestramento ≤ 0,04, azzeramento della serie e cancellazione della
  mappa in allarme come M3-D di WSNE-09.
- L: come G, ma limitare ogni nuova mappa al modulo con peso medio maggiore
  sui 512 esempi correnti a fine visita. Escludere nucleo e instradatore.
  Normalizzare dopo la maschera alla stessa massa complessiva di G.
  Le mappe storiche possono includere più moduli se la destinazione cambia.
  Per I l’importanza del compito è già locale per costruzione.
- R: come L con attenuazione e ripristino M3-R di WSNE-09. Le copie di
  controllo comprendono la rete completa. Il vincolo rimane locale.

Gruppi S0, SG, I0, IL, F0, FG, FL, FR, U0, D0, DG, DL, DR.
Confronti entro architettura a inizializzazione identica.

## Criteri e verifiche

Media delle tre politiche entro ciascun seme, poi dei dieci semi. Bootstrap
descrittivo appaiato al 95% con 10000 ricampionamenti, seme 2026. Nessun
arresto anticipato. Metrica globale = media della MSE ID a fine ciclo
sulle cinque regole correnti nei cicli 5–12. Rientro = media delle due
competenze sospese prima dell’aggiornamento alla visita 8.

1. Separazione: I0 e F0 contro S0. Beneficio se MSE al rientro ridotta
   almeno del 20%, sette vittorie su dieci e costo globale ≤ 0,005.
2. Instradamento: D0 contro U0 e F0. Beneficio se MSE globale inferiore
   di almeno 5%, almeno sette vittorie e costo al rientro ≤ 0,005 contro
   entrambi. Riportare anche D0 contro S0.
3. SI locale: FL contro FG e DL contro DG, separatamente. Beneficio se
   riduzione globale ≥ 10%, sette vittorie e costo al rientro ≤ 0,005.
   Confrontare anche con la stessa rete senza SI.
4. Specializzazione di D0: a fine ciclo 12 almeno tre moduli distinti
   dominanti in media per traiettoria e intervallo interamente positivo
   per il danno aggiuntivo della disattivazione del modulo dominante
   rispetto alla media degli altri. Scegliere il dominante con 512 punti
   di calibrazione separati per compito. Disattivare un’uscita alla volta
   senza rinormalizzare. Controllare anche la sostituzione dei pesi di
   routing con pesi uniformi in inferenza e la dispersione fra compiti.

Secondari: stesse ablazioni al ciclo 4, oblio, conservazione (MSE alla
visita 4 ≤ 0,05 e incremento ≤ 0,01), recupero dopo 24 passi, MSE a fine
ciclo 12 e OOD, confronti R−L, sostituzione persistente WSNE-09. Per ogni
cambio, vecchia MSE iniziale ≤ 0,05, nuova MSE ≤ 0,05 con calo ≥ 75% e
aumento della vecchia MSE ≥ 0,10 sia a 24 passi sia prima della visita
successiva. Denominatore completo. Test esplorativi senza correzione per
molteplicità. Una preferenza di routing non basta a dimostrare la causalità
o la scoperta autonoma dell’identità dei compiti.
# WSNE-09 · Piano esplorativo precedente alle misure

## Obiettivi e ambiente

Separare il numero di acquisizioni richieste dalla soglia di errore, poi
verificare se attenuare una protezione SI in conflitto con i dati nuovi e
poterla ripristinare sia utile. Nessuna selezione sui risultati futuri.
E2 sempre attivo. Stessa rete condivisa, Adam, stima SI, politiche 51–53,
test e flusso variabile di WSNE-08. Dieci nuovi semi 1201–1210, cinque
rotazioni e cinque inverse, campioni identici fra configurazioni per seme.
In ogni traiettoria 12 cicli, 54 visite, ciascuna con 512 esempi freschi e
24 passi Adam. Nuovi input uniformi, identità del compito esplicita, nessun
segnale diretto dei cambi. Somma invariata. Prodotto sostituito da 1−uv al
ciclo 5. Media quadratica m sostituita da 1−m al ciclo 6 e ripristinata al
10. Seno e differenza assoluta privati dei ricordi dopo la rispettiva visita
4 e sospesi nei cicli 5–7. Massimo 100 esempi, 60 in pausa. Nessun esempio
sospeso usato per il ripasso o la scelta delle protezioni. Solo un ambiente
variabile, con la somma come controllo interno stabile.

## Disegno fattoriale

Venti gruppi e B (E2 senza SI). La maturità richiede n visite consecutive
della stessa funzione con MSE finale sui 512 esempi ≤ τ, anche se fra loro
si visitano altri compiti. Azzerare il contatore all’allarme prima della
visita e dopo un superamento di τ. Consolidare alla visita n e ad ogni
successo successivo della serie. Nessun accumulo di importanze prima di n.
Cinque profili: M1, M2, M3 con n = 1, 2, 3 e τ = 0,04. T e W con n = 2,
rispettivamente τ = 0,02 e 0,06. T è la soglia stretta, W quella permissiva.
Confrontare ogni profilo con i quattro criteri seguenti.

- K mantiene le mappe anche dopo un allarme.
- D elimina subito la mappa del compito in allarme. M1-D e M1-K sono i
  riferimenti A e G di WSNE-08 con E2.
- P separa la mappa in allarme dalla storia attiva. Ne mantiene la penalità
  al 50%, 25%, 12,5%, 6,25% nelle prime quattro visite della funzione
  inclusa quella di allarme (anche tra visite). Dalla quinta la scarta.
  Una nuova protezione può maturare separatamente. Una nuova sospensione
  della stessa funzione sostituisce la precedente.
- R come P, ma conserva anche la rete della più recente acquisizione
  consolidata per il compito. Prima di attenuare ulteriormente o scartare,
  valuta la rete archiviata sui primi 128 esempi freschi della visita.
  Se la sua MSE è ≤ τ e inferiore di almeno 0,02 alla MSE corrente,
  ripristina la coppia SI sospesa al posto dell’eventuale coppia attiva,
  scarta la copia sospesa, azzera il contatore e pulisce la memoria
  esperienziale del compito. La verifica precede anche l’eventuale nuovo
  rilascio, che viene saltato se si ripristina. Non ricarica i pesi della
  vecchia rete. Il ripristino è possibile anche senza un nuovo allarme.

Allarme comune di WSNE-08 (MSE iniziale > massimo fra 0,08 e tre volte
l’ultima MSE finale) e pulizia del relativo archivio per tutti. Le mappe
SI attive seguono la regola di WSNE-08 (storia 0,8). Per P e R la mappa
residua ha massa unitaria prima dell’attenuazione. La penalità totale
ha λ 0,1 come in WSNE-08, diviso per la massa media aggregata con minimo
uno, così la protezione si riduce anche se resta solo una mappa residua.
Le copie parametriche di R sono memoria aggiuntiva, da quantificare.

## Criteri e verifiche

Mediare sulle tre politiche entro seme, poi sui dieci semi. Bootstrap
descrittivo appaiato al 95% con 10000 ricampionamenti dei semi, seme 2026.
Confronti primari fissati prima della prova.

1. Ritardo: M2-D e M3-D contro M1-D. Beneficio se MSE globale media sui
   cicli 5–12 cala almeno del 10%, con almeno 7 vittorie su 10 e costo
   al rientro delle sospese ≤ 0,005. Verificare anche la maturazione
   simultanea a fine ciclo 4 e il costo sulla prima acquisizione.
2. Gradualità: M2-P contro M2-D. Beneficio se la MSE al rientro delle
   sospese scende almeno del 5%, almeno 7 vittorie, con costo medio dopo
   24 passi sui primi due cambi ≤ 0,005.
3. Reversibilità: M2-R contro M2-P. Beneficio se la MSE sulla formula
   ripristinata al ciclo 10 dopo 24 passi cala almeno del 10%, almeno
   7 vittorie e costo globale ≤ 0,005. Riportare quante mappe vengono
   effettivamente ripristinate e i ripristini fuori dal ritorno previsto.

Secondari: soglie T/W contro M2, contrasti medi per profilo e per rilascio,
MSE al rientro prima di riapprendere e dopo 24 passi, oblio, MSE finale
interna e OOD e sostituzione persistente WSNE-08. Tale criterio richiede
vecchia MSE iniziale ≤ 0,05, nuova MSE ≤ 0,05 con riduzione ≥ 75% e aumento
dell’errore sulla vecchia regola ≥ 0,10 sia a 24 passi sia prima della
visita successiva. Riportare anche gli insuccessi iniziali nel denominatore.
Conservazione assoluta se uscita media ≤ 0,05 e incremento al rientro
≤ 0,01. Nessun arresto anticipato. Nessuna conclusione di cancellazione
interna o superiorità generale da questa prova.
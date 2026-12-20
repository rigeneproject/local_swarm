# WSNE-05 · Piano fissato prima dello sviluppo

## Domanda

A parità di rete, politica iniziale, memoria e aggiornamenti, modificare
continuamente i parametri del regolatore riduce l’errore dopo cambi di
distribuzione senza compromettere una competenza sospesa?

## Ambiente

Dieci cicli delle cinque funzioni della Fase A, identificate da cinque
indicatori. Ordine ciclico ruotato per seme, invertito per metà dei semi
di conferma. Seno del prodotto assente dai nuovi dati nei cicli 5–7 e
riproposto nel ciclo 8. I suoi ricordi restano ripassabili durante la pausa.
47 blocchi, ciascuno con 512 coppie nuove. In ogni blocco 24 passi Adam
a 0,01 con momenti azzerati al cambio, lotti da 128, rete tanh 7-64-64-1
come WSNE-04. CPU, FP32. Dal secondo blocco 32 posti di ripasso, tranne A.

Cicli 1–3 uniformi in [0,1]², 4–5 in [0,0.5]², 6–7 in [0.5,1]² e 8–10
di nuovo in [0,1]². Cambiano gli ingressi, le formule restano fisse.
Replica di controllo sempre uniforme, con la stessa pausa, per separare
l’effetto dei cambi di distribuzione. Punti di valutazione fissi per seme,
1024 per dominio, distinti dall’addestramento. Valutare anche la cornice
esterna [−0.5,1.5]² escluso [0,1]². Nessun dato di test al regolatore.

## Memoria e regola

Massimo 20 esempi persistenti per funzione, 100 in totale. Quattro sonde
casuali dell’ultima visita, escluse dai lotti e dalle tre banche di ricordi
dopo il salvataggio, ma già disponibili come dati della visita corrente.
Sei ricordi recenti casuali, cinque controesempi a massimo errore fra gli
altri e cinque storici per priorità casuale persistente fra tutti i punti
non sonda. Possibili duplicati fra storia e altre banche, contati due volte.
Esclusi dal limite lotto corrente, parametri, contatori e registri di misura
mai riletti in addestramento. Nei lotti di ripasso campionamento con
reinserimento e probabilità uniforme fra funzioni inattive già viste.

Ogni otto passi: d = massimo aumento MSE sulle sonde delle funzioni inattive
rispetto al loro salvataggio, diviso per 0,05 e limitato a [0,1].
Tre logit b + d × w, softmax e resti maggiori per assegnare i 32 posti.
F congela b,w, quindi le quote possono ancora rispondere a d. L parte
dallo stesso b,w e aggiorna in ogni finestra utile una correzione a b.
Segnale per ciascuna fonte: coseno tra gradiente MSE dell’ultimo strato
sulla fonte e sulle sonde delle funzioni inattive. Aggiornamento per
ascesa della media dei coseni ponderata dalle probabilità p:
offset ← clip(0,98 offset + 0,5 p × (coseni − media), −2, 2).
Usare le quote aggiornate subito. Offset iniziale zero, mai azzerato fra
cicli, senza aggiornamenti delle soglie sui test. È un indicatore locale
di utilità, non un gradiente dell’intera traiettoria.

## Selezione e confronti

Tre evoluzioni indipendenti (semi di ricerca 51, 52, 53), ciascuna con
quattro genomi normali standard e quattro figli ottenuti alternando i due
migliori con rumore normale di deviazione 0,6. Selezione di F sullo scenario
variabile, media sui semi di sviluppo 601–603. Minimizzare la media del MSE
sull’intero [0,1]² a fine dei cicli 4–10 sulle cinque funzioni, inclusa
quella sospesa. Congelare i tre vincitori prima di testare i semi 701–710.
A senza ripasso e U con 11/10/11 posti fissi completano i confronti.

Confronto primario L contro F sulla stessa metrica di selezione in ambiente
variabile. Mediare le tre ricerche entro ciascun seme, quindi i dieci semi.
Beneficio operativo se riduzione relativa delle medie ≥ 5%, almeno 7 vittorie
su 10 e aumento medio MSE del seno prima del ritorno rispetto a F ≤ 0,01.
Confronto secondario: differenza L−F in ambiente variabile meno L−F in
ambiente uniforme. Bootstrap descrittivo appaiato al 95% su dieci semi,
10000 estrazioni, seme 2026. Riportare ogni ricerca e i risultati per ciclo.

Altre misure: MSE sul dominio corrente a fine ciclo, MSE globale e fuori
dominio finali, seno dopo la visita del ciclo 4, prima del ritorno e dopo
8 e 24 passi al ritorno. Dimenticanza media su tutti i ritorni come
differenza ID fra prima del ritorno e fine della visita precedente.
Conservazione del seno se aumento medio durante la pausa ≤ 0,01 e MSE
iniziale della pausa ≤ 0,05. Nessun arresto anticipato. Conclusioni
esplorative sulle distribuzioni e sul budget specificati.
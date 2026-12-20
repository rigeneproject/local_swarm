# WSNE-07 · Protocollo esplorativo precedente allo sviluppo

## Domanda

Con E2 e senza poter ripassare una funzione, proteggerne selettivamente
i parametri riduce l’oblio rispetto a E2 puro e alla stessa protezione
permutata? Quanto costa sulle altre quattro funzioni?

Due sospensioni separate, seno del prodotto e differenza assoluta. Per
ciascuna riprendere WSNE-06 (dieci cicli, rete condivisa 7-64-64-1 con
identità esplicita, cinque funzioni, flusso non stazionario, 24 passi Adam
a 0,01 per visita e momenti azzerati al cambio). E2 in ogni gruppo con
le tre politiche 51–53 di WSNE-05. Correzione del regolatore dopo un evento
persistente e due finestre refrattarie. Nessun consolidamento funzionale.
Soglie e algoritmo di E2 invariati. CPU, FP32.

Alla fine della visita 4 della funzione da sospendere eliminare il suo
archivio (sonde comprese). Non generare dati di addestramento per questa
funzione nei cicli 5–7. I dodici blocchi di questi cicli e gli altri quattro
fra le visite 4 e 8 contengono solo le altre funzioni. Limite di 20 esempi
per funzione, 80 durante la pausa. Nessun ripasso, pseudoesempio, sonda o
ricalcolo delle importanze del compito sospeso. I test su 1024 punti nuovi
per dominio alimentano solo le misure. Al rientro, misurare prima di ogni
aggiornamento, togliere il vincolo e addestrare su nuovi dati. Campioni,
pesi e stato E2 comuni fino alla sospensione. È noto quale compito
proteggere. Il sistema determina l’importanza dei parametri.

## Varianti operative durante la pausa

- B: E2 da solo.
- EWC: diagonale di Fisher per regressione con rumore gaussiano di varianza
  unitaria, media del quadrato delle derivate dell’uscita sui 512 ingressi
  correnti della quarta visita. Penalità λ/2 per la somma degli scarti
  quadratici pesati rispetto ai parametri a fine visita.
- SI: stessa penalità, con importanza dalla quarta visita. Somma di
  −gradiente MSE dei soli esempi del compito × passo effettivo del parametro,
  limitata inferiormente a zero dopo la somma, divisa per lo spostamento
  netto al quadrato più 0,001. L’aggiornamento Adam include il normale
  ripasso delle altre funzioni.
- LOC: moltiplicare il passo effettivo di Adam, dopo il calcolo dei momenti,
  per 1/(1+α I) su ogni parametro. I è la stessa Fisher di EWC.
- EWC-P, SI-P e LOC-P: stesse intensità, importanze permutate entro
  ciascun tensore. LOC-U: fattore uniforme uguale alla media dei fattori
  LOC su tutti i parametri. La permutazione conserva le differenze fra
  strati e lascia invariati i tensori scalari.

Normalizzare le importanze a media globale uno. Un solo vettore di
importanza e, per EWC e SI, un riferimento ai pesi a fine visita. Varianti
mirate alla competenza sospesa, senza accumulo sulle altre funzioni.

## Selezione e analisi

Sviluppo separato su semi 901–903, entrambe le sospensioni, tre politiche.
λ in 0,001 / 0,01 / 0,1 per EWC e SI, α in 0,1 / 1 / 10 per LOC.
Minimizzare la media della MSE al rientro più la MSE delle altre quattro
funzioni sull’intero quadrato unitario a fine dei cicli 5–7. Selezionare
una sola intensità per metodo e congelare prima della conferma su semi
1001–1010 (cinque rotazioni e cinque inverse). Stessi compiti e domini,
punti e inizializzazioni nuovi. Nessuna taratura sui semi di conferma.

Primario per ciascun metodo: riduzione della MSE al rientro ≥ 10% contro
B e ≥ 5% contro il proprio controllo permutato, con almeno 7 vittorie
su 10 contro ciascuno e costo sulle altre quattro funzioni ≤ 0,005 MSE
contro B. Per LOC riportare anche il confronto con LOC-U. Conservazione
assoluta se MSE a fine visita 4 ≤ 0,05 e incremento al rientro ≤ 0,01.
Mediare politiche e sospensioni entro seme, poi i dieci semi. Riportare
anche le funzioni separate. Intervalli bootstrap appaiati descrittivi 95%
su 10000 ricampionamenti dei semi, seme 2026. Nessun arresto anticipato.

Secondari: MSE dopo 8 e 24 passi al rientro, MSE finale interna ed esterna,
errore sul dominio corrente delle quattro funzioni durante la pausa,
spostamento parametrico al rientro e impulsi E2. Confronti esplorativi,
senza correzione per molteplicità.
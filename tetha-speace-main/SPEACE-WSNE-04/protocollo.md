# WSNE-04 · Protocollo esplorativo precedente alle misure

## Domanda e disegno

La modulazione evolutiva delle proporzioni fra ricordi recenti, errori
e storia migliora il compromesso tra accuratezza, estrapolazione e oblio?
Isolare la memoria sul riferimento Adam sui pesi di WSNE-03. CPU, un thread,
FP32, rete 7-64-64-1 tanh, Xavier uniforme e bias zero. Nessun aggiornamento
di Theta. Identità della funzione esplicita con cinque bit. Come in WSNE-03,
tre cicli dello stesso ordine, 32 passi per visita, Adam 0,01 azzerato al
cambio. Ogni blocco ha 512 punti freschi in [0,1]² e lotti da 128. Test
per seme su 1024 punti interni (ID) e 1024 nella cornice esterna (OOD)
di [−0,5,1,5]². MSE non normalizzato. Compiti nell’ordine base di Fase A:
somma normalizzata, prodotto, media quadratica, differenza assoluta e seno
del prodotto. Sviluppo 401–405, cinque rotazioni. Conferma 501–510, cinque
rotazioni e cinque rotazioni dell’ordine inverso. Nuove reti, nuovi punti.
Nessuna selezione sui dati di conferma. Congelare i vincitori prima del test.

## Fonti e regolazione

Dopo la prima visita globale, ogni passo sostituisce 32 esempi su 128
con ricordi di funzioni già viste diverse dall’attiva. Scelta uniforme
della funzione e della posizione con reinserimento. Tutti i gruppi possono
mantenere le stesse tre banche di 128 posti ciascuna per funzione. Si
confronta il richiamo, non il costo minimo di archiviazione. Possibili
sovrapposizioni fra banche. Aggiornamento dopo ogni blocco.

- R: campione casuale dell’ultima visita.
- C: 128 errori quadratici maggiori dell’ultima visita. Come R sostituisce
  tutto, per separare la selezione dalla persistenza.
- H: campione uniforme cumulativo di tutte le visite della funzione, tenendo
  i 128 valori di priorità casuale più alti con priorità persistente.
- U: miscela fissa di 11 R, 10 C e 11 H.
- S: proporzioni fisse evolute.
- E: proporzioni evolute e modulate online.
- Q: come E, parametri scelti tramite ricerca casuale a pari budget.
- A: controllo senza ripasso, 128 esempi correnti.

Ogni otto passi E e Q misurano il massimo aumento di MSE sui ricordi R
delle funzioni inattive rispetto alla rispettiva ultima visita. Segnale
d = clip(aumento / 0,05, 0, 1). Logit per fonte = bias + coefficiente × d.
Softmax e ripartizione dei 32 posti per resti maggiori. S ha coefficienti
nulli. Il regolatore osserva solo i ricordi di addestramento. L’evoluzione
avviene su sviluppo, i parametri restano bloccati nella conferma.

## Ricerca, punteggio e criteri

Per S ed E quattro generazioni di quattro candidati: inizializzazione
normale standard, poi quattro figli per generazione alternando i due migliori
genitori cumulativi con rumore gaussiano di deviazione 0,6. Q condivide
i quattro iniziali di E e aggiunge dodici estrazioni normali indipendenti.
16 valutazioni per metodo sugli stessi cinque semi. Seme ricerca 404.
Minimizzare la media sui semi di J = ID finale + 0,2 × OOD finale +
max(0, dimenticanza media). La dimenticanza è la variazione ID fra fine
di una visita e ingresso nella successiva, mediata sui dieci ritorni.
ID e OOD finali sono medie sulle cinque funzioni al termine del terzo ciclo.
I pesi di J sono scelte esplorative, riportare sempre le componenti.

Beneficio primario di E se riduce J medio di almeno il 5% e vince in almeno
7 semi su 10 contro ciascuno di R, U, S e Q. Riportare anche gli altri
gruppi e i contrasti appaiati con bootstrap descrittivo al 95% sui dieci
semi (10000 estrazioni, seme 2026). Conservazione se dimenticanza ≤ 0,01
e MSE alla fine delle prime visite ≤ 0,05. Soglie ID ≤ 0,03 e OOD ≤ 0,15.
Recupero se la media ID al rientro cala almeno del 25% entro 32 passi.
Misurare anche a 8 passi, per ciclo e per funzione. Nessun arresto anticipato.
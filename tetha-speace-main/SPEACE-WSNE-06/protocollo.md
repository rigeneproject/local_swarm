# WSNE-06 · Protocollo esplorativo prima delle misure

## Disegno

Confrontare i calendari di aggiornamento del meta-regolatore, lasciando
Adam sempre attivo. Riutilizzare senza taratura le tre politiche 51–53
di WSNE-05, la rete tanh 7-64-64-1, i cinque compiti espliciti, i dieci
cicli e il cambiamento dei domini (quadrato unitario, metà inferiore su
entrambi gli assi nei cicli 4–5, superiore in 6–7, poi unitario).
Semi nuovi 801–810, cinque rotazioni e cinque inverse. 47 visite di 512
punti freschi, 24 passi Adam a 0,01 per visita, momenti azzerati al cambio.
Dal secondo blocco 96 esempi correnti e 32 ricordi di altri compiti per
lotto. Stesso limite di 100 esempi persistenti incluse le sonde, più
metadati scalari. Test su 1024 punti nuovi per dominio, mai usati per
regolare. Seno del prodotto senza esempi nuovi nei cicli 5–7.

Due condizioni appaiate. In libera i ricordi del seno sono disponibili
come in WSNE-05. In esclusa dal termine della sua visita al ciclo 4 fino
alla sua visita al ciclo 8 il seno non partecipa né al ripasso né alle
sonde, alla regolazione o al consolidamento. L’archivio resta intatto.
La rete condivisa può ancora trasferire competenze fra compiti.

## Intervento

Finestre di otto passi, 138 occasioni utili per traiettoria. La deteriorazione
d è il massimo aumento della MSE sulle sonde delle funzioni inattive
accessibili diviso 0,05, limitato a [0,1]. Le quote R/C/H continuano
a dipendere da d anche quando le correzioni dei logit sono congelate.
Ad ogni impulso applicare la stessa correzione di WSNE-05 con i coseni
dei gradienti dello strato di uscita. Altrimenti mantenere la correzione.

| Gruppo | Quando aggiornare i parametri del regolatore |
|---|---|
| F | Mai |
| L | Sempre |
| I | Ogni quarta finestra utile, a partire dalla quarta |
| E0, E2, E5 | Evento persistente e rispettivamente 0, 2 o 5 finestre successive bloccate |
| P | Permutazione del calendario E2 a pari numero di aggiornamenti |
| L+, I+, E2+ | Come L, I, E2 con consolidamento funzionale |

Eventi: potenziale iniziale 0, aggiornato a 0,6 volte il precedente più
0,4 d. Impulso se non refrattario, potenziale almeno pari alla soglia e
d ≥ 0,2 sia adesso sia nella finestra precedente. Dopo l’impulso azzerare
il potenziale e avviare il contatore. Durante la pausa il potenziale può
accumularsi. Soglia iniziale 0,35, aggiornata dopo ogni finestra di
0,04 × (impulso − 0,25), limitata a [0,15, 0,75]. Il riferimento di
attività è un impulso ogni quattro finestre. Nessun azzeramento al cambio
di visita. P è un controllo retrospettivo.

Consolidamento: per i ricordi delle tre banche con errore assoluto ≤ 0,1
alla fine della visita, registrare l’uscita della rete. Durante il ripasso
usare come bersaglio 75% valore vero e 25% uscita memorizzata. Gli altri
mantengono il valore vero. Il segnale del regolatore usa sempre etichette
vere. Aggiornare le uscite al rinnovo delle banche. È un vincolo sulla
funzione appresa, non un blocco dei pesi.

## Criteri

Primario in libera: MSE media sull’intero quadrato unitario, cinque funzioni
a fine dei cicli 4–10. E2 supera il criterio se riduce la media almeno del
5% e vince in almeno 7 semi su 10 contro ciascuno di L, I e P, con costo
medio sul seno al rientro ≤ 0,01 contro L. Media delle tre politiche entro
seme, poi dei dieci semi. Bootstrap descrittivo appaiato al 95% con 10000
estrazioni di semi, seme 2026. Non sostituire E2 col miglior periodo a posteriori.

Secondari: E2 contro E0 ed E5, confronto con F, effetto di ciascun + contro
la sua base e loro media, esclusa contro libera. Riportare conteggi degli
impulsi e blocchi refrattari, ID finale, OOD finale sulla cornice di
WSNE-05, oblio medio sulle 42 rivisite e MSE del seno a fine visita 4,
prima della visita 8, dopo 8 e 24 passi. Conservazione del seno se
MSE di partenza ≤ 0,05 e incremento medio ≤ 0,01. Distinguere il costo
computazionale del regolatore dal numero costante di aggiornamenti Adam.
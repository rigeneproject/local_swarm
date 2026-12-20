# WSNE-03 · Piano esplorativo prima delle misure

## Compiti e sequenze

Somma normalizzata, prodotto, media quadratica, differenza assoluta e seno
del prodotto (sin(πuv)) come nella Fase A. Ingresso (u,v) più cinque bit
one-hot per indicare la funzione richiesta. Rete condivisa 7-64-64-1 con
tanh, Xavier uniforme e bias zero. Theta-200M congelato con correzione
residua e LAPE nulli per la nuova architettura. Nessuna taratura sui test.
Adam sui pesi a 0,01 o sui latenti a 0,01. Momenti azzerati a ogni blocco.
Confronti principali entro metodo, nessuna pretesa di ottimalità dei tassi.

Cinque semi 301–305, ciascuno associato a una rotazione dell’ordine sopra
indicato. Tre cicli nello stesso ordine per seme, 32 passi per funzione,
128 esempi per passo, 480 passi per traiettoria. Ogni ritorno usa 512 nuovi
punti in [0,1]². Valutazione fissa per seme su 1024 punti nuovi interni (ID)
e 1024 nella cornice [−0,5,1,5]² esterna (OOD), separata dal controllo.
Nessuna selezione dei risultati. Le rotazioni bilanciano le posizioni,
non tutte le transizioni. Seme e ordine variano insieme.

## Memoria locale

Archivio fino a 128 esempi per funzione. Al termine di ogni blocco selezionare
dai 512 nuovi e dai ricordi della stessa funzione. R usa solo un campione
casuale dei 512. Gli altri gruppi con memoria conservano gli errori quadratici
più alti. Escludere la funzione corrente dal ripasso. Campionamento uniforme
per funzione disponibile e poi per esempio, con reinserimento. Nessun ripasso
nel primo blocco. Tutti usano lo stesso flusso di nuovi esempi prima delle
sostituzioni. Il regolatore osserva solo l’archivio ogni 8 passi. Per ciascuna
funzione confronta MSE attuale e MSE all’ultimo salvataggio sugli stessi
ricordi. Sia d il massimo aumento. Quota di ripasso 16 per d ≤ 0,005,
32 per d ≤ 0,02, 48 per d ≤ 0,05, altrimenti 64. Resta fisso il limite
di archiviazione. La regolazione riguarda quanti esempi richiamare.

| Gruppo | Metodo | Ripasso |
|---|---|---|
| A | Pesi | Nessuno |
| R | Pesi | 32 casuali |
| F | Pesi | 32 controesempi |
| D | Pesi | Controesempi con quota dinamica |
| P | Pesi | Quote di D permutate tra le finestre dopo il primo blocco |
| T | Theta | Nessuno |
| TF | Theta | 32 controesempi |
| TD | Theta | Controesempi con quota dinamica |

P è un controllo retrospettivo a pari volume totale di ripasso, non una
strategia online. Rigenera il proprio archivio. Il regolatore è una regola
prefissata, non un modello che apprende come selezionare le soglie.

## Criteri

1. Primario: MSE ID finale medio sulle cinque funzioni. Beneficio pratico
   della regolazione sui pesi se D riduce la media di almeno il 10% rispetto
   sia a F sia a P e vince in almeno 4 semi su 5 contro ciascuno.
   Su Theta confrontare TD con TF con le stesse soglie, senza controllo P.
2. Dimenticanza: MSE ID prima di tornare alla funzione meno MSE subito dopo
   la visita precedente, media su dieci ritorni. Conservazione operativa
   se aumento medio ≤ 0,01 e MSE ID medio dopo le prime visite ≤ 0,05.
   Riportare anche gli aumenti per funzione. Valori negativi sono ammessi.
3. Riapprendimento: confrontare MSE ID prima, a 8 e a 32 passi sui ritorni,
   e a 8 passi alla prima visita. Recupero se l’errore medio scende almeno
   del 25% entro 32 passi rispetto al rientro. Segnalare effetti di pavimento.
4. Generalizzazione: media finale ID ≤ 0,03 e OOD ≤ 0,15, con dettaglio per
   funzione. Soglie esplorative assolute in unità di MSE, non normalizzate.
5. Confronti secondari F−R e memoria contro assenza. Presentare medie,
   differenze appaiate per seme e intervalli bootstrap descrittivi 95%
   (10000 estrazioni dei cinque semi, seme 2026). Nessuna inferenza su
   lunghi orizzonti oltre quattro blocchi tra due visite.
# Report di monitoraggio dello swarm

Due volte al giorno un'attività pianificata di Claude osserva lo swarm e scrive qui un report: attività, file e processi, analisi del codice scritto dai modelli, comportamento degli agenti, problemi, successi, proprietà emergenti e suggerimenti. I dati grezzi di ogni report sono in `dati/`.

Il più recente è in alto.

| Report | Finestra | In una riga |
|---|---|---|
| [2026-12-20_2144](2026-12-20_2144.md) | 5,6 ore | DA-10 e DA-11 richiuse con i difetti corretti; DA-12 non converge dopo 4 tentativi (55% dell'energia); `orari` rotto dal Coder e già nel commit; colori ANSI e chiamate tagliate a 4.096 token; swarm spento dalle 19:44. |
| [2026-12-20_1606](2026-12-20_1606.md) | 24 ore | 10 compiti verificati su 16; tre tappe DOT→AGI chiuse ma con deviazioni dalla consegna che i test non vedono; un compito perso per un `[FATTO]` mancante; 5 falsi BLOCK dell'Amigdala su 5. |

## Suggerimenti applicati

Una riga per ogni suggerimento approvato dal Moderatore e applicato. Il report successivo ne misura l'effetto.

| Applicato | Suggerimento | Che cosa è cambiato | Misura da seguire |
|---|---|---|---|
| 2026-12-20, 17:35 | 1 del report 2026-12-20_1606: chiudere sulla prova e non sulla parola | Il controllo dei test parte anche dopo una revisione senza `[FATTO]` e alla fine di un compito fermato dal limite di turni o dalla Selezione. I messaggi del sistema (per esempio il motivo di un `[FATTO]` respinto) ora arrivano anche agli agenti: prima restavano solo nella chat. | Compiti fermati senza alcun controllo dei test: erano 2 su 16. Negli eventi `gate` il campo `motivo` dice quale controllo è stato (`fatto`, `revisione`, `fine compito`). |
| 2026-12-20, 17:35 | 2 dello stesso report: rinforzare i test di accettazione e riaprire DA-10, DA-11, DA-12 | Test di accettazione portati a 28, 20 e 20; consegne precisate negli stessi punti; le tre tappe riaperte (le chiusure di prima sono in `memory/tappe.json`, sotto `riaperte`). In più DA-13 ha consegna e 23 test di accettazione, quindi può partire. | Tappe richiuse con i test nuovi e tentativi serviti; nel codice, i difetti elencati nel report non devono più esserci. |

Primo riscontro, corsa dal vivo del 20/12 dalle 17:33 alle 18:27 con il Moderatore presente (il dettaglio è nella riga I-49 del documento di ingegneria dello swarm e nella riga R-06 di quello del progetto DOT→AGI):

- DA-10 e DA-11 richiuse al primo tentativo con i test nuovi: 28 su 28 in 660 s, 20 su 20 in 198 s.
- DA-12 bloccata dopo due tentativi. `validatore.py` è uscito dalla corsa peggiore di come era entrato: supera 10 test di accettazione su 20, prima 15. DA-13 non è partita.
- Il controllo dei test è partito 4 volte dopo una revisione senza `[FATTO]` e 2 volte alla fine di un compito fermato dalla Selezione. Dei due compiti fermati, uno ha avuto un verdetto vero (58 test superati, 10 falliti); l'altro no, perché nessun file era stato scritto e il controllo non aveva niente da provare.
- Da osservare: dopo un controllo fallito in revisione gli agenti non ricevono l'esito dei test (è il suggerimento 6, non applicato). Nel secondo tentativo su DA-12 il Revisore ha ripetuto una revisione con 2 errori mentre i test falliti erano 10.
- Non ancora visti dal vivo: la richiesta di verdetto al Revisore quando i test passano senza `[FATTO]`, e un `[FATTO]` respinto con il motivo consegnato agli agenti.

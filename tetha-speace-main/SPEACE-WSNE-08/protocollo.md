# WSNE-08 · Protocollo esplorativo prima delle misure

## Domanda

Una regola locale può decidere quali competenze consolidare e quando
rilasciare le protezioni obsolete? E2 migliora il risultato a parità di SI?
Due ambienti appaiati separano la perdita della vecchia risposta dalla
sostituzione guidata da esempi con etichette diverse.

## Esperienze

Rete condivisa 7-64-64-1 e cinque funzioni con indicatore esplicito di
WSNE-07. Dodici cicli, Adam a 0,01 azzerato a ogni visita, 24 passi,
512 coppie nuove uniformi nel quadrato unitario per visita. Lotti da 128,
32 ricordi delle altre funzioni dopo la prima visita globale. In entrambi
gli ambienti cancellare gli esempi e le sonde di differenza assoluta e seno
del prodotto subito dopo la rispettiva visita 4. Entrambe assenti nei
cicli 5–7 e di nuovo disponibili dalla rispettiva visita 8. Il simulatore
gestisce le cancellazioni esterne, il decisore non riceve calendario futuro
o istruzioni sulle protezioni. Massimo 100 esempi persistenti, 60 nei
cicli 5–7. I parametri e le statistiche SI sono memoria aggiuntiva.

Nel flusso variabile il prodotto uv diventa 1−uv dal ciclo 5 in poi. La
media quadratica m diventa 1−m dal ciclo 6 al 9 e torna m al ciclo 10.
Somma normalizzata sempre invariata. Nel controllo le cinque regole
rimangono originali. Stessi ingressi, indicatori, ordini, semi e pause.
Il modello osserva solo esempi etichettati e identità del compito. Nessun
indicatore del cambio, nessun accesso alla formula, ai test o alla vecchia
regola per l’aggiornamento. Valutazione separata su 1024 punti ID e 1024
esterni come WSNE-05. Per isolare i cambi di regola, nessuno spostamento
della distribuzione degli ingressi durante l’addestramento.

## Fattori

Incrociare ciascuna strategia con F (parametri del regolatore congelati,
quote ancora dipendenti dal deterioramento) ed E2 (stessa partenza, eventi
con due finestre refrattarie). Tre politiche WSNE-05 fisse, 51–53, per
entrambi. Non si aggiunge il consolidamento funzionale WSNE-06.

- B: nessuna protezione sinaptica.
- S: SI storica a ogni visita senza cancellazione delle protezioni.
- G: SI condizionata alla qualità raggiunta, senza cancellazione.
- A: stessa SI condizionata, con cancellazione selettiva al rilevamento
  di una possibile incompatibilità. L’intervento riguarda solo il compito
  corrente. Non si azzerano i pesi della rete.

Per tutti, dal secondo incontro di ogni funzione, allarme se la MSE sui
primi 128 esempi freschi prima dell’aggiornamento supera il massimo fra
0,08 e tre volte la MSE finale dell’ultima visita. Allarme ⇒ scartare
le vecchie banche di quel compito anche per B, S e G per isolare il
contributo specifico di SI. Solo A elimina anche la propria coppia SI.
Il segnale può scambiare l’oblio per un cambiamento. Misurare i falsi
allarmi incluse le visite dopo una pausa.

Stima SI come WSNE-07, con gradiente MSE solo degli esempi correnti e
spostamento effettivo dopo Adam. Importanza positiva normalizzata a media
uno, smorzamento 0,001. Al termine di una visita S consolida sempre, G e
A solo con MSE sui 512 esempi ≤ 0,04. Per ogni funzione la nuova mappa
è 0,8 volte la vecchia più la nuova, con riferimento ottenuto per media
dei pesi ancorati ponderata dalle rispettive importanze. Prima mappa
senza storia. A ogni visita tutte le mappe attive, anche quella corrente,
generano la penalità quadratica di WSNE-07 con λ 0,1 divisa per la somma
delle masse medie delle mappe. Storia non modificata fra consolidamenti.
Soglie fisse senza taratura o selezione sui nuovi semi.

## Verifiche e criteri

Semi 1101–1110, cinque rotazioni e cinque inverse. Mediare entro ciascun
seme le tre politiche e le occorrenze pertinenti. Bootstrap appaiato
descrittivo al 95% su dieci semi, 10000 estrazioni, seme 2026. Riportare
separatamente i tre cambi e l’ambiente stabile. Nessun arresto anticipato.

1. Conservazione: MSE media delle due competenze al rientro, prima di
   aggiornare. Criterio assoluto se partenza ≤ 0,05 e incremento ≤ 0,01.
   Confrontare anche il costo sulla somma e sugli altri compiti attivi.
2. Modifica: MSE sulla nuova regola immediatamente prima, dopo 8 e 24
   passi, e prima della visita successiva. Beneficio del rilascio se A
   riduce la MSE media dopo 24 passi di almeno il 10% contro G e vince
   in 7 semi su 10, con costo sul rientro ≤ 0,005. Verificare in F e E2.
3. Disapprendimento comportamentale: per ciascun cambio, vecchia MSE
   prima ≤ 0,05, nuova MSE dopo 24 passi ≤ 0,05 e almeno 75% di riduzione,
   MSE rispetto alla regola superata aumentata di almeno 0,10. Misurare
   persistenza degli stessi requisiti al controllo prima della prossima
   visita. Contare successi su tutte le occasioni, incluse le mancate
   acquisizioni iniziali. Non è una misura di cancellazione interna.
4. Valore aggiunto di E2: su A ridurre di almeno il 5% la MSE ID media
   sulle cinque regole correnti a fine dei cicli 5–12 rispetto a F, con
   almeno sette vittorie e costo al rientro ≤ 0,005. Ripetere i contrasti
   E2−F per gli altri gruppi. Riportare A−B, S−B, G−S e A−G a parità
   di calendario, errore finale ID e OOD e numero di mappe consolidate.
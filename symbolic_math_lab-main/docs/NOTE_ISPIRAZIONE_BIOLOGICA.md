# Note: ispirazione biologica, scorciatoie ed efficienza

Versione 0.1 · 5 dicembre 2026 · stato: **appunti e proposte, nessun esperimento eseguito**.

Raccoglie le considerazioni emerse dopo la chiusura dei lavori preparatori della Fase D e la valutazione di una disamina esterna sugli stessi temi. Nulla di quanto segue è un risultato. Le fonti indicate sono da verificare prima di entrare nel documento di lavoro. La Fase D non viene toccata.

## 1. Punto di partenza

Il sistema attuale ha 13 regolatori indipendenti, uno per simbolo. Non comunicano fra loro e dimenticano tutto fra un problema e il successivo. Il motore tratta ogni problema allo stesso modo: enumera formule per costo crescente.

Dati di sviluppo della Fase D (taratura, non risultati):

- la regolazione recupera 31 problemi su 60 contro 27 a costi fissi, differenza non significativa;
- sui problemi risolti da entrambi valuta più formule (581.479 contro 491.846): la riesplorazione costa;
- impiega circa tre volte il tempo.

Lettura: cambiare le priorità sposta poco la frontiera, perché le candidate crescono di 5–10 volte per ogni nodo in più. Servono meccanismi che riducano l'esponente, non solo l'ordine di visita.

## 2. Fogli di calcolo e risorse di calcolo

- Un foglio di calcolo è un programma eseguito dalla CPU. Non sostituisce il processore.
- Solo la Fase 0 è interamente in formule di cella. Le fasi A–D usano la stessa matematica in JavaScript e Python.
- In formule si esprime tutto ciò che è aritmetica su vettori a dimensione fissa. Generazione di candidate in numero variabile, scarto dei doppioni, arresto e round richiedono calcolo iterativo o script.
- Fino alla Fase D e per gli esperimenti proposti qui basta una CPU. Una GPU servirebbe solo per reti con milioni di unità o per componenti linguistiche neurali.
- Ruolo proposto: il foglio come forma di riferimento e di ispezione su esempi piccoli; il motore in codice per l'esecuzione a scala, con test di confronto.

## 3. Previsione di fattibilità

Stime personali, non misure.

| Livello | Obiettivo | Probabilità | Risorse |
| --- | --- | --- | --- |
| 1 | Regressione simbolica robusta fino a 15–20 nodi, con rumore | 60–70% | CPU del notebook |
| 2 | Pari agli strumenti esistenti su benchmark pubblici | 20–30% | CPU multi-core |
| 3 | Trasferimento fra problemi con memoria e selezione, preregistrato | 30–40% | CPU |
| 4 | Ragionamento matematico generale | meno del 2% | richiede linguaggio |
| 5 | Linguaggio da piccolo LLM con sole regole evolutive e a impulsi | meno dell'1% | — |
| 6 | Sistema ibrido: LLM esistente per il linguaggio, motore simbolico per ricerca e verifica | 50–60% | hardware attuale |

Motivo del divario fra 3 e 5: la competenza linguistica richiede milioni di parametri appresi da grandi quantità di testo, e le regole locali sono molto meno efficienti della discesa del gradiente. La Fase C ha speso 140 milioni di valutazioni per regolare 13 numeri.

## 4. Perché il cervello consuma poco

| Principio | Trasferibile al nostro motore |
| --- | --- |
| Attività sparsa e a eventi | Poco: il costo è nel valutare formule, non nell'aggiornare i regolatori |
| Elaborare le sorprese, non i dati | Sì, come previsione dei costi e correzione dell'errore |
| Riconoscere invece di cercare | Sì: memoria degli episodi |
| Blocchi riusabili | Sì: libreria di sottoformule |
| Struttura di partenza informata (genoma) | Già presente: costi evoluti della Fase C |
| Calcolo analogico, memoria e calcolo nello stesso punto | No: è un vantaggio dell'hardware |

Il cervello usa circa 20 watt, circa un quinto del metabolismo a riposo. È il costo di esercizio: il costo di progetto lo ha pagato l'evoluzione. Nel calcolo esatto il cervello è poco efficiente.

## 5. Il principio della scorciatoia

Dall'episodio scolastico di Roberto: un problema lungo risolto con un'equazione semplice, possibile solo per quei valori numerici. Il principio ha due parti:

1. un controllo economico che dice se la struttura speciale c'è;
2. il metodo generale come riserva quando non c'è.

Il risparmio è grande quando la struttura esiste e nullo quando non esiste. Non rende facile ogni problema: riconosce a basso costo quelli che lo sono.

## 6. Schemi di organizzazione del cervello

| Schema | Evidenza | Traduzione |
| --- | --- | --- |
| Crescita e potatura per uso | solida | libreria di blocchi che cresce e si sfoltisce, a dimensione massima fissa |
| Moduli dentro moduli | solida | blocchi costruiti da blocchi |
| Rete a piccolo mondo, nodi centrali | solida | solo quando esisteranno più moduli che comunicano |
| Equilibrio omeostatico | solida | già presente: soglia adattativa della Fase D |
| Regime vicino a un punto critico | buona ma discussa | già presente in forma semplice: taratura della soglia |
| Geometria frattale | vera per la forma dei dendriti, entro scale limitate | descrive il cablaggio, non è un metodo di calcolo; resta il principio di gerarchia |
| Meccanismi quantistici | nessuna conferma accettata | nulla da applicare |

## 7. Efficienza come criterio dichiarato

In una ricerca a budget fisso, risparmiare calcolo e migliorare sono la stessa misura. Regole proposte per ogni esperimento futuro:

- formule valutate e tempo di CPU misurati insieme, in sequenza sulla stessa macchina;
- costo di apprendimento incluso, con punto di pareggio;
- misura di confronto: recuperi per secondo di CPU;
- nessun vantaggio di efficienza dichiarato se le due unità vanno in direzioni opposte (regola già in vigore);
- i joule si dichiarano solo se misurati; altrimenti il tempo di CPU è indicato come sostituto.

## 8. Valutazione della disamina esterna

La disamina propone tre nuovi componenti: MSDE (scoperta di scorciatoie matematiche), AFNT (topologia neurale frattale adattiva), EANE (plasticità attenta all'energia).

**Elementi da adottare.**

| Elemento | Perché | Dove |
| --- | --- | --- |
| Scorciatoia come quadrupla S = (G, C, V, K): formula semplificata, condizioni di applicabilità, procedura di verifica, costo previsto | Rende la scorciatoia un oggetto verificabile; impedisce di applicarla fuori dal suo dominio | N0 |
| «Coincidere su alcuni punti non dimostra l'equivalenza» | È la nostra distinzione fra recupero funzionale in-domain ed equivalenza estesa | N0 |
| Riuso conveniente solo se riconoscimento + adattamento + verifica costano meno della soluzione completa | Criterio di pareggio, come nella Fase C | N1 |
| Plasticità dei pesi, strutturale e funzionale come tre cose distinte | Chiarisce cosa cambia in ciascun esperimento | N2, Fase G |
| Configurazione precedente sempre recuperabile; promozione solo dopo verifica indipendente | Già realizzato nel registro del genoma tipizzato | — |
| Tempo di CPU, tempo reale, memoria di picco e operazioni misurati separatamente; le operazioni non sono energia | Coincide con la sezione 7 | tutti |
| Confronto fra varianti a parità di unità e di budget | Forma corretta di esperimento | tutti |

**Elementi da non adottare, o da rimandare.**

| Elemento | Motivo |
| --- | --- |
| Tre nuovi motori, oltre ai sei della proposta precedente | Nove componenti senza una misura per ciascuno. Un meccanismo per esperimento. |
| Funzione obiettivo con cinque o sei pesi | I pesi sono arbitrari anche se preregistrati. Meglio la forma già in uso: massimizzare i recuperi sotto un budget fisso, senza pesi. |
| Esempio 99² − 98² come modello | È riscrittura di un'espressione nota. Il nostro compito è scoprire una formula dai dati. Il motore già riunisce le forme equivalenti: due formule con gli stessi valori sui punti sonda sono un doppione. |
| Rete di 128–256 neuroni | Non è definito cosa calcolano. Senza un compito non c'è nulla da misurare. |
| Confronto fra topologie casuale, piccolo mondo, frattale | Richiede una rete di moduli che ancora non esiste. Da riprendere nella fase multi-agente. |
| «Matematica ispirata alla quantistica» | Su hardware classico sono distribuzioni di probabilità: nessun vantaggio dimostrato. |
| Precisione adattiva | Guadagno marginale nel nostro motore. |
| Tabella «evoluzione 90% → 97%» | Dichiarata illustrativa; non va usata come attesa. |

Nota sulla forma: il testo contiene righe promozionali estranee e rimandi a siti senza riferimento completo. Le affermazioni scientifiche vanno ricontrollate su fonti primarie.

## 9. Esperimenti candidati

Ciascuno con un solo meccanismo, un controllo negativo, previsioni scritte prima e protocollo proprio. Da avviare dopo la chiusura della Fase D.

| Sigla | Meccanismo | Trattamento | Controllo | Rischio principale |
| --- | --- | --- | --- | --- |
| N0 | Scorciatoia strutturale | Test sui dati (dipendenza da una sola variabile, simmetria nello scambio, separabilità in somma o prodotto); se riesce, scomposizione e ricerca delle parti; altrimenti ricerca normale | Stessa scomposizione applicata a caso | Pochi problemi con struttura riconoscibile: trucco corretto ma inutile su questa distribuzione |
| N2 | Blocchi riusabili con potatura | Sottoformule delle soluzioni trovate diventano simboli; i blocchi non usati si eliminano; dimensione massima fissa | Blocchi scelti a caso fra le formule tenute | Più simboli allargano la ricerca: senza potatura peggiora |
| N1 | Memoria e previsione | Dalle prime formule di un problema, richiamo dei costi che hanno funzionato su problemi simili | Memoria rimescolata fra problemi | Il costo del richiamo supera il risparmio |
| N3 | Selezione fra genomi | Scelta fra genomi già adattati in base al contesto | Scelta casuale | Richiede distribuzioni distinguibili dai dati |

Ordine proposto: N0, N2, N1, N3, dal risparmio atteso più grande e meno costoso al più incerto. Relazione con la sequenza già fissata: N1 e N3 sono contenuto della modalità 1 dell'automiglioramento (Fase E) e della fase multi-agente (F); N2 è una prima forma concreta della modalità 2 (Fase G), perché cambia la struttura e non solo i parametri.

## 10. Fonti da verificare

- Attwell e Laughlin (2001), bilancio energetico della segnalazione nel cervello.
- Watts e Strogatz (1998), reti a piccolo mondo; Bullmore e Sporns (2012), economia dell'organizzazione delle reti cerebrali.
- Beggs e Plenz (2003), valanghe neuronali.
- Turrigiano (2008), regolazione omeostatica delle sinapsi.
- Frémaux e Gerstner (2016), regole di apprendimento a tre fattori.
- Tegmark (2000), tempi di decoerenza nel cervello; Hameroff e Penrose, ipotesi Orch OR.
- Udrescu e Tegmark (2020), AI Feynman: scomposizione per simmetrie e separabilità.
- Ellis e altri (2021), DreamCoder: apprendimento di librerie di blocchi.

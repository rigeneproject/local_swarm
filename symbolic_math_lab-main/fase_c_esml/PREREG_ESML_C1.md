# PREREG-ESML-C1 — Evolutionary Symbolic Math Lab, Fase C

Protocollo di preregistrazione. Lo stato (bozza o congelata) e gli hash sono nel file `prereg_esml_c1.json`, scritto da `freeze.js`. Dopo il congelamento questo file, i sorgenti in `src/` e `run_c.js` non si modificano: `run_c.js` rifiuta di partire se un hash non corrisponde.

## 1. Domanda

L'evoluzione di un vettore di priorità simboliche migliora l'efficienza della ricerca di formule rispetto a una strategia iniziale e a una selezione casuale di genomi, su una distribuzione definita di problemi?

In termini operativi: una strategia di ricerca evoluta ottiene più recuperi funzionali in-domain, entro un budget fisso, di (A) la stessa ricerca con il genoma iniziale, (B) la ricerca esaustiva della Fase B, (D) il migliore fra genomi estratti a caso con lo stesso costo di apprendimento?

Il confronto discriminante è C contro D. Battere A e B dimostra adattamento alla distribuzione dei problemi; solo battere anche D dimostra un vantaggio specifico dell'evoluzione.

## 2. Contabilizzazione dei costi

**Unità.** Una *formula valutata* è una formula candidata costruita e calcolata sui 24 punti sonda del problema. Si contano anche le candidate poi scartate perché doppioni, non definite o oltre 10⁶ in valore assoluto. È un conteggio deterministico: non dipende dalla macchina.

**Non contati**, perché uguali per tutti i bracci e trascurabili: la conferma sui 200 punti di una candidata esatta sui punti sonda, e la verifica di equivalenza finale.

| Voce | Definizione |
| --- | --- |
| Costo di apprendimento L | Formule valutate in tutte le valutazioni di genomi sui problemi di addestramento. Per A e B vale 0. |
| Costo di inferenza I | Formule valutate per un problema di prova, fino alla soluzione o al budget. Un problema non risolto costa l'intero budget. |
| Costo totale su n problemi | L + somma dei costi di inferenza sugli n problemi. |
| Pareggio (break-even) | n* = L / (Ī_A − Ī_X), con Ī costo medio di inferenza per problema sulla prova IID e X = C oppure D. Se Ī_X ≥ Ī_A il pareggio non esiste e si riporta «mai». |

**Budget.**
- Inferenza in prova: al più 200.000 formule valutate per problema, uguale per tutti i bracci.
- Inferenza in addestramento: al più 20.000 formule valutate per problema. È ridotto per contenere il costo di apprendimento; vale allo stesso modo per C e per D.
- Un genoma già valutato non si rivaluta e non costa di nuovo. La regola vale per C e per D.

**Parità fra C e D.** La corsa i di D riceve come budget di apprendimento il costo di apprendimento effettivo della corsa i di C, in formule valutate. D non inizia una nuova valutazione di genoma quando ha già raggiunto quel budget; può quindi superarlo di meno di una valutazione (al più 1.200.000 formule). Lo scarto è a favore di D, cioè contro l'ipotesi.

**Misure secondarie**, dipendenti dalla macchina e solo descrittive: secondi di calcolo per fase.

**Esito di B.** Se la ricerca esaustiva non trova la formula entro il budget, l'esito registrato è «budget esaurito senza soluzione». È un risultato dell'esperimento.

## 3. Problemi

Ogni problema è una formula estratta a caso dalla grammatica della Fase B (terminali x₁, x₂, 2, π; unarie √, | |, sin, cos, quadrato; binarie +, −, ·, /), con 200 punti uniformi in [0,1]² e senza rumore.

**Generazione di un albero con n nodi**, n uniforme fra 5 e 11: se n = 1 un terminale; se n = 2 un'unaria; altrimenti un'unaria con probabilità 0,3, oppure una binaria con dimensione del ramo sinistro uniforme fra 1 e n − 2.

**Frequenze dei simboli.**

| Insieme | Terminali x₁, x₂, 2, π | Unarie √, \| \|, sin, cos, quadrato | Binarie +, −, ·, / |
| --- | --- | --- | --- |
| Addestramento e prova IID | 0,35 · 0,35 · 0,20 · 0,10 | 0,25 · 0,10 · 0,20 · 0,05 · 0,40 | 0,35 · 0,20 · 0,35 · 0,10 |
| Prova con distribuzione alterata | 0,30 · 0,30 · 0,10 · 0,30 | 0,10 · 0,30 · 0,20 · 0,35 · 0,05 | 0,15 · 0,35 · 0,15 · 0,35 |

Il genoma non riceve queste frequenze: può solo adattarsi ai problemi di addestramento.

**Scarti in generazione**, uguali per tutti gli insiemi: formula non definita o oltre 10⁶ su uno dei 200 punti; formula costante sui dati; funzione già presente in uno qualunque dei tre insiemi (stessi valori su 24 punti fissi). Nessun problema di prova coincide quindi con un problema di addestramento.

**Insiemi e semi.** 60 problemi di addestramento (seme 2026120501), 60 di prova IID (2026120502), 60 di prova alterata (2026120503), generati in quest'ordine.

## 4. Motore di ricerca e genoma

Il genoma è un vettore di 13 costi interi fra 1 e 4, uno per simbolo. Il costo di una formula è la somma dei costi dei suoi simboli. La ricerca costruisce tutte le formule per costo totale crescente, scartando i doppioni come nella Fase B, e si ferma alla prima formula con errore quadratico medio ≤ 10⁻¹⁸ sui 200 punti, oppure al budget.

Con costi tutti uguali l'ordine è quello per numero di nodi: il genoma uniforme coincide con la ricerca esaustiva.

**Cosa può fare il genoma.** Cambia l'ordine in cui lo spazio delle formule viene esplorato. Non aggiunge né toglie formule, e non costituisce di per sé una capacità di scoperta: l'ipotesi riguarda l'efficienza dell'ordine.

**Garanzie di copertura**, ciascuna verificata da un controllo automatico in `selfChecksC` (`node test_c.js`):

1. *Unicità.* Ogni formula candidata è costruita al più una volta per genoma. Una formula ha un solo costo totale, quindi appartiene a un solo livello; dentro il livello ogni combinazione di operatore e sottoformule è visitata una volta, e per + e · una sola delle due disposizioni.
2. *Insieme ammissibile indipendente dai costi.* I costi sono interi finiti fra 1 e 4: nessun simbolo può essere escluso né reso gratuito. Ogni funzione compare al più tardi al livello pari al costo della sua formula più economica. Le regole di scarto (non definita o oltre 10⁶ sui punti sonda; stessi valori di una formula già tenuta) non dipendono dai costi e sono le stesse del braccio B.
3. *Parità di costo.* L'ordine dentro un livello è fisso: prima i terminali per indice, poi le unarie per indice di operatore e di sottoformula, poi le binarie per operatore, livello del ramo sinistro, indice sinistro e indice destro. Due esecuzioni con lo stesso genoma sono identiche.
4. *Nessuna esclusione rispetto a B.* Con budget illimitato ogni genoma raggiunge ogni formula che B raggiunge. Con budget finito un genoma può non arrivare a una formula che B trova, e viceversa: è la differenza di ordine che l'esperimento misura, non una differenza di copertura.

**Limite comune a tutti i bracci.** Due funzioni con gli stessi valori sui 24 punti sonda, entro 10⁻⁷, contano come una. Se una ricerca termina per «spazio esaurito» prima del budget, il fatto va registrato come deviazione.

## 5. Bracci

| Braccio | Sistema | Apprendimento |
| --- | --- | --- |
| A | Motore guidato con genoma iniziale: tutti i costi a 2 | nessuno |
| B | Ricerca esaustiva della Fase B per numero di nodi, codice separato | nessuno |
| C | Motore guidato con genoma evoluto | evoluzione (1+λ) |
| D | Motore guidato con il migliore fra genomi casuali | ricerca casuale a pari costo |

**A e B coincidono per costruzione** nell'ordine di esplorazione fra dimensioni diverse; differiscono solo nell'ordine dentro una stessa dimensione e nell'implementazione. Attesa dichiarata: stessi problemi risolti, salvo quelli la cui soluzione cade nell'ultima dimensione raggiunta dal budget. B serve anche da controllo incrociato del codice di A.

**C, evoluzione.** Genitore iniziale: genoma uniforme. Per 30 generazioni, 6 figli per generazione; ogni gene del figlio cambia di ±1 con probabilità 2/13, con almeno un gene cambiato e valori tenuti fra 1 e 4. Il nuovo genitore è il migliore fra genitore e figli; a parità vince l'ultimo figlio valutato. Idoneità: numero di problemi di addestramento risolti entro 20.000 formule, e a parità il costo totale minore. Cinque corse, semi 1101–1105.

**D, ricerca casuale.** Primo candidato: genoma uniforme, come per C. Poi genomi estratti uniformemente da {1,…,4}¹³, valutati con la stessa idoneità fino al budget di apprendimento della corsa C corrispondente. Si tiene il migliore. Cinque corse, semi 2201–2205.

**Condizioni di comparabilità di D**, tutte rispettate dal codice:

1. D estrae i genomi con un proprio generatore casuale e non usa alcun risultato di C. L'unico dato che riceve dalla corsa C corrispondente è un numero: il costo di apprendimento da eguagliare.
2. D sceglie il proprio genoma migliore usando solo i 60 problemi di addestramento, con la stessa idoneità e lo stesso budget di addestramento di C.
3. Nessun problema di prova entra nella selezione, né per C né per D.
4. In prova D riceve lo stesso budget di inferenza di C: 200.000 formule per problema.

Tutte le corse si pubblicano. Nessuna corsa viene esclusa o ripetuta.

## 6. Esiti

Tre livelli di recupero, calcolati per ogni braccio e ogni problema e riportati separatamente.

| Livello | Definizione | Ruolo |
| --- | --- | --- |
| Recupero funzionale in-domain | La formula restituita coincide con la generatrice su 2000 punti indipendenti in [0,1]², entro 10⁻⁹ relativo (seme 424242) | Primario |
| Equivalenza sul dominio esteso | La stessa cosa su 2000 punti in [−3,3]² dove la generatrice è definita (seme 424243) | Secondario |
| Recupero sintattico | La formula restituita è identica alla generatrice, a meno dell'ordine degli operandi di + e · | Secondario |

Il primario è sul dominio dei dati perché fuori da esso i dati non distinguono, per esempio, |x₁|·x₂ da x₁·x₂. Per questo **non va chiamato recupero esatto della formula**: dice che la funzione è stata ritrovata dove è stata osservata.

Il recupero sintattico è atteso basso per tutti i bracci: la ricerca restituisce la formula più economica di una funzione, non necessariamente quella estratta dal generatore.

**Esito primario.** Numero di recuperi funzionali in-domain sulla prova IID entro il budget.

**Esiti secondari.** Lo stesso sulla prova alterata; gli altri due livelli di recupero; costo medio di inferenza per problema; costo di apprendimento; costo totale su 60 problemi; pareggio; problemi risolti per corsa; storia dell'evoluzione; accordo fra A e B.

## 7. Analisi statistica

**Unità statistica: il problema di prova.** Le osservazioni sono 60 per insieme, non 300. Le cinque corse di C (e di D) sullo stesso problema non sono indipendenti e non vengono trattate come tali.

**Aggregazione delle corse.** Per ogni problema di prova, il punteggio di A e di B è 0 o 1; quello di C e di D è la frazione delle cinque corse il cui genoma ottiene il recupero funzionale in-domain. Il test confronta questi punteggi problema per problema.

**Portata dell'inferenza.** Il test generalizza sui problemi estratti dal generatore, per queste cinque corse. La variabilità fra corse si riporta in modo descrittivo, senza test: recuperi di ciascuna delle cinque corse di C e di D, differenza C − D corsa per corsa, numero di corse in cui C supera D, deviazione standard. Cinque corse non bastano per un'inferenza sulla procedura di evoluzione in generale.

Tre confronti sulla prova IID: C contro A, C contro B, C contro D. Per ciascuno, test appaiato a scambio di segno sulle 60 differenze per problema, a due code, con 100.000 permutazioni (semi 31337, 31338, 31339). Correzione di Holm sui tre confronti. Soglia 0,05 sul valore corretto.

Un confronto è «vinto da C» se la differenza media dei punteggi è positiva e il valore corretto è sotto 0,05.

Gli stessi tre test sulla prova alterata sono secondari e descrittivi.

## 8. Lettura degli esiti, fissata prima

| Esito sulla prova IID | Lettura |
| --- | --- |
| C vince contro A, B e D | Vantaggio specifico dell'evoluzione su questo benchmark |
| C vince contro A e B, non contro D | Adattamento efficace alla distribuzione, senza vantaggio dimostrato dell'evoluzione sulla ricerca casuale |
| C non vince contro A o contro B | Nessun vantaggio dimostrato della strategia evoluta |

Un esito positivo è evidenza di adattamento della strategia di ricerca su questa distribuzione di problemi. In nessun caso dimostra capacità generale di scoperta matematica, apprendimento generale, AGI o ASI.

## 9. Previsioni scritte prima delle corse

1. C vince contro A e contro B sulla prova IID.
2. C contro D: esito incerto. Lo spazio dei genomi è piccolo (4¹³) e la ricerca casuale a pari costo può trovare genomi altrettanto buoni.
3. Sulla prova alterata il vantaggio di C su A è minore che sulla prova IID.
4. A e B recuperano gli stessi problemi, con al più poche differenze al margine del budget.
5. I recuperi sintattici sono pochi in tutti i bracci.

## 10. Limiti dichiarati

- I problemi vengono dalla stessa grammatica usata dalla ricerca: ogni problema è raggiungibile in linea di principio.
- I dati sono senza rumore.
- Il genoma può imparare solo le frequenze dei simboli, non strutture ricorrenti.
- Il budget di addestramento (20.000) è diverso da quello di prova (200.000): l'idoneità misura un obiettivo vicino ma non identico.
- Il numero di nodi della formula generatrice sovrastima la difficoltà quando la formula si semplifica.
- I parametri (60 problemi, 200.000 formule, 5 corse, 30 generazioni, 6 figli, costi fra 1 e 4, frequenze dei simboli) sono scelte del progetto, non valori derivati.

## 11. Pilota

Prima del congelamento il codice è stato provato con `PILOT=1`: semi diversi da quelli registrati (ogni seme aumentato di 9.000.000) e 3 generazioni invece di 30. Il pilota è servito a controllare che il codice giri, a misurare i tempi e a verificare che il genoma uniforme non recuperi né tutti né nessuno dei problemi. I suoi numeri non sono risultati.

## 12. Deviazioni

Ogni deviazione da questo protocollo va registrata nei risultati con la sua motivazione. Un esperimento con parametri diversi riceve un nuovo identificativo.

## 13. Esecuzione

```
node test_c.js                 # controlli del motore, comprese le garanzie di copertura
node freeze.js                 # una sola volta: scrive prereg_esml_c1.json con gli hash
node run_c.js learn 1          # ... fino a 5: evoluzione e ricerca casuale della corsa
node run_c.js test A B C1 C2 C3 C4 C5 D1 D2 D3 D4 D5
node run_c.js report           # scrive out/risultati_fase_c.json
```

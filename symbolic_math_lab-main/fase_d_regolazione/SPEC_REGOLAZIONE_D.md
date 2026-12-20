# Fase D — Specifica del meccanismo di regolazione

Versione 0.5. Fissa la matematica del meccanismo e le decisioni prese. Il protocollo della prova è in `PREREG_ESML_D1.md`. La Fase C resta chiusa e non viene modificata.

Codice: `src/regolazione.js` (meccanismo), `src/engine_d.js` (ricerca a round), `src/genoma.js` (genoma tipizzato). Test: `node test_regolazione.js` (19, solo meccanismo) e `node test_engine_d.js` (20, integrazione). Simulazione nulla: `node calibra_soglia.js` e `node calibra_config.js`.

## Modifiche rispetto alla 0.4

Una sola: il test primario si sposta su un insieme di conferma di 240 problemi nuovi dalla distribuzione alterata (sezioni 10 e 11). Meccanismo, parametri e configurazioni non cambiano. La modifica è **in attesa di approvazione** insieme alla preregistrazione.

## Modifiche rispetto alla 0.3

| Punto | 0.3 | 0.4 |
| --- | --- | --- |
| Meno di k forme | Non detto | k_eff = min(k, numero di forme), usato sia nella media sia nel denominatore (sezione 3) |
| Simulazione nulla per configurazione | Tre aggiornamenti per tutte | Ogni configurazione con il suo numero di aggiornamenti; colonna rinominata (sezione 11) |
| «Deviazione standard circa 1» | Affermata | Dichiarata come approssimazione (sezione 3) |
| Permutazione di F | «Fissata per problema da un seme» | Algoritmo e seme scritti per esteso; una sola permutazione per problema e seme (sezione 7) |
| Test E contro F e Holm | Enunciati | Definiti operativamente (sezione 10) |
| Taratura | Da eseguire | Eseguita: scelta T2, parametri congelati (sezione 11) |
| Motore e seconda implementazione | Da scrivere | Scritti e confrontati: 540 esiti su 540 identici (sezione 12) |

## Modifiche rispetto alla 0.2

| Punto | 0.2 | 0.3 |
| --- | --- | --- |
| Forme distinte | Stesso punteggio entro 10⁻⁶ | Stessa firma dei valori normalizzati sui punti sonda, segno compreso |
| Presenza di un simbolo | Nella prima formula incontrata | Frazione delle formule della forma che lo contengono |
| Popolazioni | Migliori = forme, tutte = candidate | Entrambe sulle forme distinte |
| Varianza nulla | Presenza forzata dentro un intervallo | Evidenza zero, nessun impulso |
| Falsi impulsi | Misurati per simbolo e per aggiornamento | Misurati anche sull'intero meccanismo, per problema |
| Soglia di base | 3 | 4, la più bassa che rispetta il limite del 5% per problema |
| Bracci G, E1, E2 | Secondari nella stessa prova | Rimandati a un esperimento successivo |
| Risultati e tempi di A e C | Ambigui | Risultati importati; tempi rimisurati a parte |
| Taratura | Da decidere | Sei configurazioni dichiarate, su un insieme di sviluppo |

## 1. Cosa regola e quando

Il meccanismo regola i 13 costi dei simboli durante la ricerca di un singolo problema. Il motore della Fase C esplora per costo totale crescente con costi fissi: i costi possono quindi cambiare solo fra un round di ricerca e il successivo.

**Ricerca a round.** Il budget di 200.000 formule per problema è diviso in quattro round: 10.000, 20.000, 40.000 e le restanti 130.000. Ogni round riparte da zero con i costi correnti. Dopo ciascuno dei primi tre round il meccanismo aggiorna i costi.

**Riesplorazione.** Le formule ricalcolate in un round successivo si contano di nuovo. Il budget di 200.000 comprende tutto: E dispone di 130.000 formule con i costi finali, contro le 200.000 di A con costi fissi. Il meccanismo deve ripagare questo svantaggio.

**Arresto.** Se un round trova la formula esatta, la ricerca si ferma e il costo è la somma delle formule valutate fino a quel punto.

## 2. Confine dell'informazione

Il meccanismo usa soltanto:

- i 200 punti del problema (in pratica i 24 punti sonda, come il motore);
- le formule candidate prodotte dalla propria ricerca e i loro valori su quei punti.

Non usa mai la formula generatrice, i suoi simboli, il suo numero di nodi, le frequenze del generatore né l'insieme di provenienza del problema.

## 3. Segnale di evidenza

Tre nozioni restano distinte: stesso punteggio, stessa forma sui punti osservati, stessa formula. Solo la seconda definisce una classe.

**Punteggio di una candidata.** Valore assoluto della correlazione di Pearson fra i suoi valori e i valori obiettivo sui 24 punti sonda. Serve solo a ordinare.

**Firma e forma.** La firma di una candidata è il vettore dei suoi valori sui punti sonda, portato a media 0 e deviazione standard 1, con il segno reso canonico (primo valore non nullo positivo) e arrotondato a 10⁻⁶. Due candidate con la stessa firma hanno la stessa forma: una è trasformazione affine dell'altra, anche con segno opposto, come f, 2f + 3 e −f. Una candidata costante non ha firma ed è esclusa.

Due funzioni diverse con la stessa correlazione hanno firme diverse e restano forme distinte (test 13).

**Presenza di un simbolo in una forma.** La frazione delle formule di quella forma che contengono il simbolo almeno una volta. Nessuna formula viene scelta come rappresentante.

**Popolazione.** Sia le migliori sia il riferimento sono forme distinte:

- p_migliori(i): media della presenza del simbolo i sulle k = 50 forme con il punteggio più alto; a parità di punteggio vince la forma comparsa prima.
- p_tutte(i) e v_tutte(i): media e varianza della presenza del simbolo i su tutte le forme del round.

**Evidenza.**

   e_i = (p_migliori(i) − p_tutte(i)) / √( v_tutte(i) / k )

Se v_tutte(i) = 0, cioè il simbolo compare in tutte le forme o in nessuna, l'evidenza è zero e nessun impulso è possibile.

**Meno di k forme.** Se il round ha prodotto N forme con N < k, si pone k_eff = min(k, N): le migliori sono tutte le N forme, e k_eff sostituisce k sia nella media p_migliori sia nel denominatore √(v_tutte / k_eff). In quel caso p_migliori = p_tutte e l'evidenza è zero per ogni simbolo. Con N = 0 l'evidenza è zero. La regola è deterministica e non ha altri casi.

Se le migliori fossero scelte a caso, e_i avrebbe media 0 e deviazione standard circa 1 per ogni simbolo. È un'approssimazione: le migliori sono estratte senza reimmissione da una popolazione finita, le presenze non sono normali e i simboli non sono indipendenti fra loro. La soglia si legge in deviazioni standard solo in questo senso; il controllo che conta è la simulazione dell'intero meccanismo della sezione 5, non questa lettura.

**Limiti dichiarati del segnale.**

- *Correlazione spuria.* Una sottoformula può correlare con l'obiettivo senza essere parte della struttura utile.
- *Attribuzione.* Un simbolo può essere frequente nelle forme migliori senza esserne la causa; due simboli che compaiono sempre insieme ricevono lo stesso credito.
- *Dipendenza dal percorso.* L'evidenza dipende da quali candidate sono state generate nei primi round, e la regolazione può amplificare un'esplorazione iniziale favorevole per caso.

Il controllo F misura se il segnale porta informazione nel suo insieme. Non separa questi tre effetti.

## 4. Dinamica

Stato per simbolo: costo c_i (intero fra 1 e 4), potenziale u_i, soglia θ_i, contatore refrattario r_i. Inizio: c_i dal genoma, u_i = 0, θ_i = θ₀, r_i = 0.

A ogni aggiornamento, nell'ordine:

1. **Accumulo.** u_i ← α·u_i + β·e_i
2. **Impulso.** Se r_i > 0: nessun impulso, r_i ← r_i − 1. Altrimenti:
   - se u_i ≥ θ_i: impulso eccitatorio, c_i ← max(1, c_i − 1);
   - se u_i ≤ −θ_i: impulso inibitorio, c_i ← min(4, c_i + 1);
   - dopo un impulso: u_i ← 0 e r_i ← R.
3. **Soglia adattativa.** θ_i ← θ₀ + γ·(θ_i − θ₀) + δ·|impulso_i|

| Parametro | Significato | Valore proposto |
| --- | --- | --- |
| α | persistenza del potenziale | 0,5 |
| β | sensibilità all'evidenza | 1 |
| θ₀ | soglia di base, in deviazioni standard | 4 |
| γ | ritorno della soglia verso la base | 0,5 |
| δ | salto della soglia dopo un impulso | 4 |
| R | aggiornamenti di blocco dopo un impulso | 1 |
| k | forme distinte considerate migliori | 50 |

L'omeostasi qui limita la frequenza degli impulsi di un simbolo. Non decide la correttezza: quella resta al valutatore, attraverso il punteggio, e al verificatore finale.

## 5. Controlli statistici dell'intero meccanismo

**Domanda.** Quando il segnale non porta informazione, con quale probabilità il meccanismo cambia almeno un costo in un problema?

**Simulazione nulla.** 13 simboli con presenze di base fra 0,03 e 0,9; 3.000 forme per round, il 20% con più formule; le 50 migliori estratte a caso; tre aggiornamenti per problema. Nessun problema di sviluppo o di prova è coinvolto.

**Limite fissato prima del calcolo.** Al più il 5% dei problemi con almeno un impulso spurio.

| Soglia di base | Problemi con almeno un impulso spurio | Impulsi per problema |
| --- | --- | --- |
| 3,0 | 21,4% | 0,241 |
| 3,5 | 6,8% | 0,070 |
| 4,0 | 1,8% | 0,019 |
| 4,5 | 0,7% | 0,007 |
| 5,0 | 0,1% | 0,001 |

4.000 problemi simulati per riga, seme 2026.

**Conseguenza.** La soglia 3 della bozza 0.2 dava lo 0,56% per simbolo e per aggiornamento, ma il 21% per problema: non rispetta il limite. La soglia di base diventa 4, il valore più basso sulla griglia di 0,5 che lo rispetta. È una scelta di progetto fatta su dati simulati, non una taratura sui problemi.

**Costo della scelta.** Una soglia più alta riduce anche gli impulsi veri. Con tre soli aggiornamenti per problema, un simbolo deve mostrare un'evidenza di almeno 4 deviazioni standard in un round, oppure accumularla in due.

## 6. Proprietà verificate dai test

| Proprietà | Test |
| --- | --- |
| Evidenza nulla: nessun impulso, costi invariati | 1 |
| Accumulo e decadimento del potenziale | 2 |
| Impulso eccitatorio e inibitorio, con azzeramento | 3, 4 |
| Due evidenze deboli consecutive fanno scattare, una sola no | 5 |
| Nessun impulso durante il periodo refrattario | 6 |
| La soglia sale dopo l'impulso e torna alla base | 7 |
| Costi sempre interi fra 1 e 4 | 8 |
| Determinismo | 9, 17 |
| Permutare le evidenze permuta lo stato | 10 |
| Ablazione senza refrattarietà e soglia mobile | 11 |
| Firma: trasformazioni affini e segno opposto nella stessa forma | 12 |
| Stessa correlazione, forme diverse: restano distinte | 13 |
| Presenza come frazione delle formule della forma | 14 |
| Evidenza con il segno atteso; le varianti affini non contano due volte | 15 |
| Varianza nulla: evidenza zero | 16 |
| Sistema completo senza informazione: al più il 5% dei problemi con impulsi spuri | 18 |
| La soglia 3 non rispetta quel limite (il test 18 sa fallire) | 19 |

## 7. Controllo F

F usa lo stesso meccanismo e gli stessi parametri. A ogni aggiornamento l'evidenza viene riassegnata ai simboli con una permutazione senza punti fissi. I valori dell'evidenza sono gli stessi; cambia solo il simbolo che li riceve.

**Regola, una sola.** Per ogni problema e per ogni seme di F si genera una permutazione, e la si riusa in tutti gli aggiornamenti di quel problema. Un simbolo riceve quindi sempre l'evidenza dello stesso altro simbolo: il potenziale può accumularsi come in E, e la differenza fra E e F resta soltanto l'associazione fra evidenza e simbolo.

**Algoritmo.** Generatore mulberry32 con seme (s · 100003 + c · 7919 + j · 104729) mod 2³², dove s è il seme di F, c il codice dell'insieme (1 prova IID, 2 prova alterata, 3 sviluppo, 4 conferma) e j il numero del problema. Si parte dalla sequenza 0…12 e si applica il rimescolamento di Fisher–Yates dall'ultima posizione alla seconda, con indice ⌊r · (i + 1)⌋; se la permutazione ha un punto fisso la si scarta e si ripete con i numeri successivi dello stesso generatore. Con la permutazione p, l'evidenza del simbolo i va al simbolo p(i). Semi di F: 3301, 3302, 3303, 3304, 3305.

**Primo round.** Il primo round di F è identico a quello di E: stessi costi, stesse formule, stesse forme (test di integrazione 13).

F si esegue con 5 semi. Per il problema j il punteggio è

   F_j = (1/5) · Σ_s I(j, s)

dove I(j, s) vale 1 se il problema j è recuperato con il seme s. Il confronto con E usa questa media, mai una singola esecuzione. E è deterministico: una sola esecuzione.

Cinque semi bastano per un primo controllo. Non stimano con precisione la variabilità di F, e va dichiarato nei risultati.

## 8. Bracci

| Braccio | Configurazione | Ruolo |
| --- | --- | --- |
| A | genoma iniziale, costi fissi | riferimento |
| C | i 5 genomi evoluti della Fase C, congelati | riferimento adattato alla distribuzione IID |
| E | genoma iniziale + regolazione | trattamento |
| F | genoma iniziale + regolazione con evidenza permutata | controllo negativo |

Rimandati a un esperimento successivo, da preregistrare a parte solo se questa prova dà un esito leggibile: G (genomi evoluti + regolazione), E1 (solo potenziale), E2 (potenziale + soglia adattativa).

**Risultati e tempi di A e C.**

- I recuperi di A e C si importano dai risultati della Fase C, verificando l'hash della preregistrazione. Non si ricalcolano.
- I tempi di A e C si misurano con una nuova esecuzione dedicata, in sequenza, sulla stessa macchina di E e F.
- La nuova esecuzione serve solo alla misura del tempo. I suoi esiti non sostituiscono quelli registrati della Fase C; un'eventuale differenza va riportata.

## 9. Costi

- **Unità primaria:** formule valutate, comprese quelle riesplorate. È l'unità della Fase C.
- **Regolazione:** numero di aggiornamenti e di impulsi per problema, riportati.
- **Tempo:** misurato per ogni braccio come nella sezione 8. Il calcolo di firme e correlazioni aggiunge lavoro a ogni candidata tenuta, che il conteggio delle formule non vede.

Non si dichiara un vantaggio di efficienza se il numero di formule e il tempo non vanno nella stessa direzione.

## 10. Criteri

**Primario, insieme di conferma.** E supera A nei recuperi funzionali in-domain: test appaiato a scambio di segno sui 240 problemi dell'insieme di conferma (sezione 11). Gli stessi test sui 60 problemi alterati della Fase C restano come analisi secondaria descrittiva, senza valore di decisione.

**Controllo, insieme di conferma.** E supera F. Per il problema j: d_j = E_j − F_j, con E_j uguale a 1 o 0 e F_j media dei cinque semi (valori possibili 0, 0,2, …, 1). Statistica: media di d_j sui 240 problemi. Test appaiato a scambio di segno, bilaterale, 100.000 permutazioni, seme 41002. Il test E contro A usa lo stesso schema con d_j = E_j − A_j e seme 41001.

**Holm.** La famiglia è formata da questi due test e da nessun altro. Si ordinano i due valori p: il minore si moltiplica per 2, il maggiore resta com'è ma non può risultare inferiore al primo corretto; entrambi si limitano a 1. Un confronto è vinto da E se il suo p corretto è sotto 0,05 e la differenza media è positiva. Il criterio di conservazione sulla prova IID non è un test di questa famiglia.

**Lettura.**

| E contro A | E contro F | Conclusione consentita |
| --- | --- | --- |
| vinto | vinto | evidenza a favore della regolazione guidata dai dati |
| vinto | non vinto | il meccanismo aiuta, ma il valore del segnale non è dimostrato |
| non vinto | qualsiasi | ipotesi primaria non sostenuta |

**Conservazione, prova IID.** Il limite inferiore dell'intervallo di confidenza unilaterale al 95% della differenza media E − C è sopra −0,05, cioè 3 recuperi su 60. Ricampionamento appaiato dei problemi, 10.000 ricampionamenti, seme fissato. Il punteggio di C è la frazione dei suoi 5 genomi che recuperano il problema.

Il margine vale circa il 29% del vantaggio medio di C su A (3 su 10,4). È una tolleranza massima di perdita, non una prova di equivalenza. La conclusione consentita è che E soddisfa, o non soddisfa, il criterio di non inferiorità rispetto ai cinque genomi congelati, non rispetto a ogni possibile genoma evoluto.

**Efficienza.** Formule e tempo riportati per tutti i bracci, senza soglia.

## 11. Taratura sull'insieme di sviluppo

**Insieme di sviluppo.** 60 problemi da una terza distribuzione: frequenze uniformi (0,25 per ogni terminale, 0,20 per ogni unaria, 0,25 per ogni binaria), stessa regola di generazione della Fase C, seme 2026120601. Nessuna funzione coincide con un problema dei tre insiemi della Fase C. La distribuzione uniforme serve a tarare senza guardare le distribuzioni di prova; non è un obiettivo.

**Configurazioni dichiarate.** Sei, tutte entro il limite del 5% nella simulazione nulla.

| N. | Round (migliaia di formule) | α | θ₀ = δ | k | Aggiornamenti | Problemi con almeno un impulso spurio (%) |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | 10 · 20 · 40 · 130 | 0,5 | 4 | 50 | 3 | 1,82 |
| T2 | 10 · 20 · 40 · 130 | 0,5 | 5 | 50 | 3 | 0,10 |
| T3 | 10 · 20 · 40 · 130 | 0 | 4 | 50 | 3 | 0,85 |
| T4 | 10 · 20 · 40 · 130 | 0,5 | 4 | 100 | 3 | 1,68 |
| T5 | 20 · 40 · 140 | 0,5 | 4 | 50 | 2 | 1,10 |
| T6 | 5 · 10 · 20 · 165 | 0,5 | 4 | 50 | 3 | 1,82 |

Ogni riga è simulata con il numero di aggiornamenti della propria configurazione (T5 ne ha due), 4.000 problemi simulati, seme 2026: `node calibra_config.js`.

β = 1, γ = 0,5 e R = 1 restano fissi.

**Regola di scelta, fissata ora.** Vince la configurazione con più recuperi funzionali in-domain sui 60 problemi di sviluppo. A parità, quella con meno formule valutate in media. A parità ulteriore, quella con il numero più basso. Il budget per problema è lo stesso per tutte, quindi il costo in formule non può crescere oltre il limite; il tempo si riporta.

**Dopo la scelta.** I parametri si congelano con un hash e l'insieme di sviluppo non si usa più per decidere. I recuperi di A sull'insieme di sviluppo si riportano come riferimento. La prova sui problemi della Fase C si esegue una volta sola.

**Esito della taratura** (`node run_d.js sviluppo`, file `out_sviluppo/taratura.json`).

| Configurazione | Recuperi su 60 | Formule in media | Impulsi in media | Secondi |
| --- | --- | --- | --- | --- |
| A, costi fissi (riferimento) | 27 | 119.162 | 0 | 3 |
| T1 | 29 | 116.683 | 4,52 | 10 |
| **T2** | **31** | **110.555** | 3,15 | 9 |
| T3 | 31 | 115.746 | 3,37 | 9 |
| T4 | 30 | 110.955 | 5,75 | 9 |
| T5 | 31 | 110.772 | 3,48 | 9 |
| T6 | 31 | 114.956 | 4,60 | 6 |

Quattro configurazioni recuperano 31 problemi; la regola assegna la scelta a T2 per il minor numero di formule. Parametri congelati: `parametri_congelati.json`, hash del genoma `b07a3fcd…f569`.

**Come leggere questi numeri.** Sono numeri di taratura, non un risultato.

- Il vantaggio di T2 su A è di 4 problemi su 60 (5 recuperati solo da T2, 1 solo da A), ed è il migliore di sei tentativi sullo stesso insieme: è una stima ottimistica.
- Le sei configurazioni stanno fra 29 e 31: la taratura non distingue davvero fra loro.
- Il tempo di E è circa tre volte quello di A, per il calcolo di firme e correlazioni. Con formule in calo e tempo in aumento, la regola della sezione 9 vieta di dichiarare un vantaggio di efficienza.
- Gli impulsi sui problemi veri (da 3 a 6 per problema) sono molto più frequenti che nella simulazione nulla (meno di 0,02): le forme migliori non sono un campione casuale. Questo dice che il segnale non è rumore, non che sia utile.

**Insieme di conferma.** 240 problemi dalla distribuzione alterata della Fase C, generatore invariato, seme 2026120701, senza funzioni in comune con addestramento, prova IID, prova alterata e sviluppo. Hash `dc4d12ee…bc36`, definizione in `insieme_conferma.json`. Serve a dare potenza al test primario: con 60 problemi una differenza di 5 contro 1 non è significativa. Non serve a misurare la generalizzazione ad altre distribuzioni. Nessuna ricerca vi è stata eseguita.

**Collaudo del programma di prova.** Dopo il congelamento l'insieme di sviluppo è stato usato una volta ancora, al posto dei problemi di prova, per collaudare `run_d.js` dall'inizio alla fine (modalità pilota). Nessun parametro è cambiato. In quel collaudo F, con cinque semi, recupera in media 20,5 problemi contro i 31 di E e i 27 di A: l'evidenza assegnata al simbolo sbagliato peggiora la ricerca rispetto ai costi fissi. F è quindi un controllo severo sull'associazione fra evidenza e simbolo, ma superare F non dimostra che la regolazione aiuti: quello lo dice solo il confronto con A.

Dopo l'aggiunta dell'insieme di conferma il programma è stato collaudato una seconda volta, sui 60 problemi di addestramento della Fase C al posto di tutti gli insiemi di prova. Esito, dichiarato nella preregistrazione perché è un'informazione vista prima della prova: A 28, E 35, F circa 21 in media, C 34,8. Nessun parametro è cambiato.

## 12. Ordine dei lavori

| N. | Lavoro | Stato |
| --- | --- | --- |
| 1 | Quattro precisazioni della revisione | fatto, questa versione |
| 2 | Motore con chiavi esatte per i doppioni e test di integrazione | fatto: 20 test su 20 |
| 3 | Seconda implementazione in Python | fatto: 540 esiti su 540 identici, `verifica_python/REPORT_VERIFICA_D.md` |
| 4 | Taratura sulle sei configurazioni | fatto: T2 |
| 5 | Congelamento dei parametri | fatto: `parametri_congelati.json` |
| 6 | Preregistrazione | scritta, **in attesa di approvazione**: `PREREG_ESML_D1.md` |
| 7 | Esecuzione unica sui problemi di conferma e della Fase C | **non autorizzata** |

Il motore non ha mai visto i problemi di prova. `run_d.js` li rifiuta finché non esiste la preregistrazione congelata (test di integrazione 19).

## 13. Stato delle decisioni

| N. | Questione | Stato |
| --- | --- | --- |
| 1 | Round 10 · 20 · 40 · 130 | approvata come riferimento; T5 e T6 la variano in taratura |
| 2 | Punteggio: correlazione assoluta | approvata |
| 3 | k = 50 e forme distinte | approvata con la nuova definizione della sezione 3 |
| 4 | Parametri dinamici | approvati; θ₀ = δ = 5 dopo la taratura (T2) |
| 5 | Taratura su insieme di sviluppo | eseguita sulle sei configurazioni approvate |
| 6 | Margine 0,05 | approvata |
| 7 | Cinque semi per F | approvata |
| 8 | G, E1, E2 | rimandati |

## 14. Previsioni della bozza 0.3

Scritte prima della taratura. Quelle valide per la prova sono nella preregistrazione.

1. E contro A sulla prova alterata: incerto, con una leggera attesa di nessun vantaggio. E spende il 35% del budget prima di usare i costi finali, e con la soglia a 4 gli impulsi saranno pochi. (Sui problemi di sviluppo gli impulsi non sono stati pochi: da 3 a 6 per problema.)
2. E contro F: E fa meglio.
3. Conservazione sulla prova IID: il criterio non è soddisfatto. C dispone di priorità apprese e dell'intero budget.
4. Con tre aggiornamenti per problema, refrattarietà e soglia adattativa contano poco.

## 15. Se E fallisce

Tre ipotesi restano distinte e non vanno confuse: adattamento delle priorità fra problemi (Fase C, verificato sulla distribuzione di addestramento); modifica delle priorità durante un problema (questa fase); riconoscimento del contesto con scelta fra genomi già adattati (fase successiva). Un fallimento di E lascerebbe aperta la terza, e sarebbe un risultato utile.

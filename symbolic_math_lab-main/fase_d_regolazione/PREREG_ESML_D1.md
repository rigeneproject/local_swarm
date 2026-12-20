# PREREG-ESML-D1 — Regolazione dei costi durante la ricerca di un problema

**Stato: bozza 0.2, in attesa di approvazione. Non congelata. Nessun problema di prova o di conferma è stato usato in una ricerca, e il programma li rifiuta.**

Il congelamento (`node congela_prereg.js APPROVATA`) calcola gli hash di questo file, della specifica, del codice, dei parametri e dell'insieme di conferma, e scrive `prereg_esml_d1.json`. Il comando rifiuta di procedere finché questa riga di stato contiene la parola «bozza». Dopo il congelamento, ogni modifica a un file elencato blocca l'esecuzione.

Modifiche rispetto alla bozza 0.1: insieme di conferma da 240 problemi come sede del test primario; ipotesi numerate; esclusioni, risultati mancanti e deviazioni; tabella di concordanza fra specifica, codice e protocollo; dati del collaudo dichiarati; previsioni riscritte.

## 1. Domanda

L'adattamento dei costi dei simboli durante la ricerca di un singolo problema, guidato soltanto dai dati del problema e dalle formule candidate della ricerca stessa, migliora il recupero rispetto alle strategie di riferimento, senza usare informazioni sul risultato corretto?

Contesto: nella Fase C costi adattati fra problemi aiutano sulla distribuzione di addestramento (41,4 recuperi contro 31 su 60) e non su una distribuzione alterata (35,0 contro 37).

## 2. Ipotesi

| Sigla | Enunciato | Tipo | Insieme |
| --- | --- | --- | --- |
| H1 | E recupera più problemi di A | primaria, confermativa | conferma (240) |
| H2 | E recupera più problemi di F | primaria, confermativa (controllo del segnale) | conferma (240) |
| H3 | E non è inferiore a C oltre il margine di 0,05 | secondaria, confermativa | prova IID della Fase C (60) |
| S1 | E contro A ed E contro F sui 60 problemi alterati della Fase C | secondaria, descrittiva | prova alterata della Fase C (60) |
| S2 | Formule valutate, tempo di CPU, recuperi per secondo, impulsi | descrittiva | tutti |

Nessun'altra ipotesi verrà presentata come confermativa.

## 3. Cosa è fissato

| Elemento | Valore | Dove |
| --- | --- | --- |
| Meccanismo | specifica 0.5 | `SPEC_REGOLAZIONE_D.md` |
| Configurazione | T2, scelta sull'insieme di sviluppo con la regola dichiarata | `parametri_congelati.json` |
| Parametri | round 10.000 · 20.000 · 40.000 · 130.000; α 0,5; β 1; θ₀ = δ = 5; γ 0,5; R 1; k 50 | hash del genoma `b07a3fcd3fd02a8dac8d11ee9f1377ba283107d1ee04ac4905e5996ae2f3d569` |
| Costi iniziali di E e F | 2 per tutti i 13 simboli, come A | |
| Budget | 200.000 formule per problema, riesplorate comprese; nessun limite di tempo | `PD.budget` |
| Recupero | recupero funzionale in-domain, come nella Fase C | `judge` in `../fase_c_esml/src/enginec.js` |
| Unità statistica | il problema | |
| Motore | ricerca a round, chiavi esatte per i doppioni | `src/engine_d.js` |

## 4. Insiemi di problemi

| Insieme | Problemi | Distribuzione | Seme | Uso |
| --- | --- | --- | --- | --- |
| Addestramento (Fase C) | 60 | IID | 2026120501 | solo collaudo del programma |
| Sviluppo | 60 | frequenze uniformi | 2026120601 | taratura di T1–T6; chiuso |
| **Conferma** | **240** | **alterata della Fase C** | **2026120701** | **H1 e H2** |
| Prova IID (Fase C) | 60 | IID | 2026120502 | H3 |
| Prova alterata (Fase C) | 60 | alterata | 2026120503 | S1 |

### 4.1 Definizione dell'insieme di conferma

- **Funzione.** Conferma indipendente della Fase D sulla distribuzione alterata, con più problemi per dare potenza al test primario. Non serve a misurare la generalizzazione ad altre distribuzioni: quella sarebbe una domanda diversa e richiederebbe un altro esperimento.
- **Distribuzione.** La distribuzione alterata della Fase C, senza modifiche: da 5 a 11 nodi; probabilità di operatore unario 0,3; terminali x₁ 0,30, x₂ 0,30, 2 0,10, π 0,30; unari √ 0,10, |·| 0,30, sin 0,20, cos 0,35, quadrato 0,05; binari + 0,15, − 0,35, · 0,15, / 0,35.
- **Generatore.** `makeProblems` della Fase C, invariato, con le sue regole di scarto in generazione; 200 punti per problema.
- **Indipendenza.** Nessuna funzione in comune con addestramento, prova IID, prova alterata e sviluppo: la generazione li esclude tutti e quattro (`confProblems`, test di integrazione 20). In particolare nessun problema usato per scegliere fra T1 e T6 vi compare.
- **Hash.** SHA-256 della scrittura canonica (numero, formula generatrice e tutti i punti di ogni problema): `dc4d12eea3c5cdf53a657eafc7987d21c9335fb448d94afaa06a1417baf6bc36`. Definizione ed elenco delle generatrici: `insieme_conferma.json`. Il programma ricalcola l'hash prima di ogni esecuzione e si ferma se non coincide.
- **Composizione per numero di nodi.** 5: 31; 6: 34; 7: 39; 8: 30; 9: 32; 10: 32; 11: 42.
- **Accesso.** L'insieme è stato generato una volta per calcolarne l'hash. Nessuna ricerca vi è stata eseguita, con nessun braccio. Il seme è stato scelto prima della generazione e non è stato cambiato.

## 5. Bracci

| Braccio | Configurazione | Esecuzioni | Conferma (240) | Prova IID e alterata (60 + 60) |
| --- | --- | --- | --- | --- |
| A | costi fissi a 2 | 1 | eseguito ora | recuperi registrati nella Fase C |
| C | i 5 genomi evoluti della Fase C | 5 | eseguito ora, solo descrittivo | recuperi registrati nella Fase C |
| E | costi a 2 + regolazione | 1, deterministico | eseguito ora | eseguito ora |
| F | come E, evidenza permutata | 5, semi 3301–3305 | eseguito ora | eseguito ora |

Sui 60 + 60 problemi della Fase C, A e C vengono anche rieseguiti con il motore della Fase D per misurare formule e tempo nelle stesse condizioni. Gli esiti rieseguiti non sostituiscono quelli registrati; il numero di celle diverse viene riportato. Attesa: zero.

F: una permutazione senza punti fissi per problema e per seme, riusata in tutti gli aggiornamenti; algoritmo nella specifica, sezione 7. Codici degli insiemi: 1 prova IID, 2 prova alterata, 4 conferma.

## 6. Analisi

**H1.** Sui 240 problemi di conferma, d_j = E_j − A_j. Statistica: media di d_j. Test appaiato a scambio di segno, bilaterale, 100.000 permutazioni, seme 41001.

**H2.** d_j = E_j − F_j, con F_j media dei cinque semi. Stesso test, seme 41002.

**Confronti multipli.** Holm sui due test H1 e H2, e solo su quelli, soglia 0,05. Un confronto è vinto da E se il p corretto è sotto 0,05 e la differenza media è positiva.

**H3.** Sui 60 problemi della prova IID, d_j = E_j − C_j, con C_j frazione dei cinque genomi registrati che recuperano il problema. Limite inferiore unilaterale al 95% della media, 10.000 ricampionamenti appaiati, seme 41003. Soddisfatta se il limite è sopra −0,05. Non entra nella famiglia di Holm: è un criterio distinto con il suo margine.

**S1.** Stessi test di H1 e H2 sui 60 problemi alterati della Fase C (semi 41004 e 41005), con A registrato. Valori p riportati senza correzione e senza valore di decisione.

**S2.** Per ogni braccio e insieme: formule valutate in media, secondi di CPU in esecuzione sequenziale sulla stessa macchina, recuperi per secondo; impulsi per problema in E e F; recuperi di F per seme; problemi recuperati solo da E e solo da A.

## 7. Criteri di successo e di fallimento

| H1 | H2 | Conclusione consentita |
| --- | --- | --- |
| vinta | vinta | evidenza a favore della regolazione guidata dai dati, sulla distribuzione alterata |
| vinta | non vinta | il meccanismo aiuta, ma il valore del segnale non è dimostrato |
| non vinta | qualsiasi | ipotesi primaria non sostenuta |

- H3 si riporta a parte come soddisfatta o non soddisfatta. Non cambia la conclusione primaria.
- Se H1 non è vinta e la differenza è negativa con p corretto sotto 0,05, si dichiara che la regolazione peggiora il recupero.
- Nessun vantaggio di efficienza si dichiara se formule e tempo non vanno nella stessa direzione.
- S1 non può ribaltare né rafforzare la conclusione primaria; se va in direzione opposta a H1 lo si riporta come incoerenza.

## 8. Esclusioni, risultati mancanti, deviazioni

- **Esclusioni.** Nessuna. Tutti i 240 + 60 + 60 problemi entrano nell'analisi. Nessun problema viene tolto dopo la generazione.
- **Budget esaurito.** Conta come mancato recupero.
- **Formula trovata ma non equivalente** alla generatrice secondo `judge`: conta come mancato recupero, come nella Fase C.
- **Risultati mancanti.** Non sono ammessi. Se un braccio non termina per un errore del programma o della macchina, l'intera esecuzione è nulla: nessuna analisi parziale, nessuna sostituzione di valori.
- **Riesecuzione.** Se la causa è esterna al codice (interruzione, spegnimento), si rilancia lo stesso comando con gli stessi file congelati; E, F, A e C sono deterministici e il risultato non dipende dal tentativo. Se la causa è un difetto del codice, si documenta e la correzione richiede una nuova preregistrazione.
- **Tempo.** I tempi dipendono dalla macchina; si riportano con il nome dell'ambiente. Non entrano in alcun criterio.
- **Deviazioni.** Qualsiasi scostamento da questo protocollo si elenca nei risultati, in una sezione dedicata, prima delle conclusioni.

## 9. Concordanza fra specifica, codice e protocollo

| Elemento | Specifica 0.5 | Codice | Verifica |
| --- | --- | --- | --- |
| Round e budget | § 1 | `searchD`, `CONFIG_D.T2`, `PD.budget` | test di integrazione 2, 3, 4, 5 |
| Confine dell'informazione | § 2 | `searchD` riceve solo X e Y | test 11 |
| Firma, forma, presenza | § 3 | `regSignature`, `regCollector` | test del meccanismo 12–15 |
| Evidenza, k_eff, varianza nulla | § 3 | `regEvidence`, `finish` | test del meccanismo 15, 16 |
| Dinamica | § 4 | `regStep`, `paramsD` | test del meccanismo 1–11; integrazione 6, 7 |
| Limite sui falsi impulsi | § 5, § 11 | `regNullSimulation`, `calibra_config.js` | test del meccanismo 18, 19; T2: 0,10% |
| Permutazione di F | § 7 | `permF`, `regDerangement`, `regPermute` | test 12, 13 |
| Doppioni con chiavi esatte | § 12 | `roundSearch` | test 10; confronto Python |
| Parametri congelati | § 11 | `parametri_congelati.json`, `genoma.js` | test 15, 16, 17 |
| Insieme di conferma | § 11 | `confProblems`, `setCanonical` | test 20 |
| Test H1, H2, Holm | § 10 | `run_d.js report`, `signFlipTest` | collaudo sui problemi di addestramento |
| H3 | § 10 | `bootstrapLCB` | test 18 |
| Blocco prima del congelamento | § 12 | `checkFreeze` | test 19 |
| Seconda implementazione | § 12 | `verifica_python/esml_d_check.py` | 540 esiti su 540 identici |

Differenze note fra documenti e codice: nessuna. `RD` in `regolazione.js` contiene i valori di riferimento (θ₀ = 4); l'esecuzione usa sempre `paramsD(CONFIG_D.T2)`, che li sostituisce con quelli congelati (test 17).

## 10. Cosa si sa prima della prova

Tutto ciò che il motore con regolazione ha prodotto finora, su problemi che non sono di prova né di conferma.

**Insieme di sviluppo** (60 problemi, usato per scegliere T2).

| Braccio | Recuperi su 60 | Formule in media |
| --- | --- | --- |
| A | 27 | 119.162 |
| E (T2) | 31 | 110.555 |
| F, seme 3301 | 22 | 142.397 |

Solo E 5, solo A 1; p = 0,22. T2 è la migliore di sei configurazioni su questi problemi: stima ottimistica. Un primo collaudo del programma, su questo stesso insieme, ha eseguito F con cinque semi: in media 20,5 recuperi.

**Problemi di addestramento della Fase C** (60 problemi, distribuzione IID; secondo collaudo del programma, eseguito una volta dopo l'aggiunta dell'insieme di conferma).

| Braccio | Recuperi su 60 | Secondi |
| --- | --- | --- |
| A | 28 | 3,4 |
| C, media dei 5 genomi (addestrati su questi problemi) | 34,8 | 2,4 |
| E (T2) | 35 | 7,0 |
| F, media dei 5 semi | circa 21 | 8,3 |

Solo E 8, solo A 1; p = 0,039 non corretto. Questo insieme non è servito a scegliere parametri, ma non è un test: è un'unica osservazione su 60 problemi di un'altra distribuzione, fatta per collaudare il codice. Nessun parametro, soglia o analisi è cambiato dopo averla vista. La dichiaro perché ha modificato le mie attese.

**Costanti nei due insiemi.** Sui problemi recuperati da entrambi E valuta più formule di A. F fa peggio di A. E impiega da 2 a 3 volte il tempo di A.

## 11. Previsioni

Scritte dopo i due collaudi e prima di qualsiasi ricerca sui problemi di prova o di conferma.

1. **H1: incerta.** Probabilità che sia vinta: circa 50%. Differenza attesa fra +2 e +6 punti percentuali, cioè fra 5 e 14 problemi su 240. Motivo dell'incertezza: nella Fase C i costi fissi andavano meglio sulla distribuzione alterata (37 su 60) che su quella IID (31), quindi c'è meno margine.
2. **H2: vinta.** Probabilità circa 97%.
3. **H3: non soddisfatta.** Sulla prova IID i genomi evoluti recuperano in media 41,4 problemi. Probabilità che sia soddisfatta: circa 5%.
4. **S1:** stessa direzione di H1, non significativa con 60 problemi.
5. **Tempo di E** fra 2 e 3 volte quello di A; recuperi per secondo di E inferiori a quelli di A.

## 12. Potenza

Con 240 problemi il test primario rileva differenze dell'ordine di 16 problemi recuperati solo da E contro 5 solo da A. Un effetto come quello dell'insieme di sviluppo (5 contro 1 su 60, cioè circa 20 contro 4 su 240) sarebbe rilevato. Un effetto vero di 2 punti percentuali, con ogni probabilità, no: in quel caso l'esito «non sostenuta» andrebbe letto come «nessun effetto grande».

## 13. Cosa non si farà

- Nessuna modifica di parametri, soglie, insiemi o analisi dopo il congelamento.
- Nessuna seconda esecuzione con file diversi sugli stessi problemi.
- Nessun braccio aggiunto a posteriori. G, E1 ed E2 restano per un esperimento successivo.
- Nessuna modifica ai file o all'interpretazione della Fase C.
- Nessun collegamento con le idee candidate N0–N3: non entrano in questo esperimento in alcuna forma.

## 14. Esecuzione, dopo l'approvazione

```
node congela_prereg.js APPROVATA
node run_d.js prova E F1 F2 F3 F4 F5 A C1 C2 C3 C4 C5
node run_d.js report
```

Durata stimata: circa 7 minuti su un core. Risultati in `out/risultati_fase_d.json`, con l'hash della preregistrazione.

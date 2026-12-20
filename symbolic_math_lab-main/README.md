# Symbolic Math Lab

Percorso sperimentale del Rigene Project: da una rete neurale scritta in un foglio di calcolo a un laboratorio di ricerca simbolica con strategie evolute, un esperimento alla volta.

Regola del progetto: ogni capacità dichiarata ha un test che può fallire, un riferimento di confronto e soglie fissate prima dell'esecuzione.

## Direzione di ricerca

Il progetto esplora un possibile percorso verso capacità generali: reti auto-organizzate di agenti matematici ispezionabili, attivati a eventi, che comunicano con vettori e migliorano ricorsivamente strategie e struttura. È la direzione, non lo stato: la tabella qui sotto dice cosa è stato fatto e verificato, e `ROADMAP.md` dice in quale ordine si intende procedere e a quali condizioni.

## Stato

| Fase | Cosa verifica | Esito |
| --- | --- | --- |
| 0 · Rete XOR | Una rete 2-4-1 addestrata con sole formule di foglio di calcolo | Impara XOR; coincide con una riscrittura in Python |
| A · Math Lab | Una rete 2-16-16-1 impara cinque funzioni di due variabili | Supera le soglie prefissate su 1 funzione su 5; fallisce fuori dal dominio dei dati |
| B · Symbolic Math Lab | Ricerca esaustiva di formule con primitive esatte | Recupera 5 formule su 5 con tre semi; le funzioni erano scrivibili con le primitive della ricerca |
| C · Evolutionary Symbolic Math Lab | Un vettore di 13 costi evoluto migliora la ricerca? Preregistrato | Sì sulla distribuzione di addestramento, anche contro la ricerca casuale a pari costo; no su una distribuzione alterata; si ripaga dopo circa 5.700 problemi |
| C · Verifica Python | Seconda implementazione del motore | Esiti identici in 1440 celle su 1440; trovato e documentato un difetto nel riconoscimento dei doppioni, senza effetto sulle conclusioni |
| D · Regolazione per problema | Costi regolati durante la ricerca con potenziale, soglia e periodo refrattario | Motore a round, 39 test, seconda implementazione in Python (540 esiti su 540 identici), parametri tarati e congelati sui problemi di sviluppo; preregistrazione in bozza; nessuna prova sui problemi di test |
| E · Automiglioramento ricorsivo, modalità 1 | Ciclo che propone e verifica miglioramenti della strategia, con cancello di promozione su problemi nuovi | Solo proposta; da avviare dopo la fase D |
| F · Architettura a più agenti | Agenti con instradamento, attivazione a eventi e protocollo vettoriale minimo | Pianificata |
| G · Automiglioramento ricorsivo, modalità 2 | Il sistema modifica topologia, soglie e formule assegnate | Pianificata; parte solo se la fase F mostra un vantaggio |

Nessuno di questi risultati dimostra capacità generale di scoperta matematica, AGI o ASI.

## Contenuto

| Cartella | Contenuto |
| --- | --- |
| `fase_0_rete_xor/` | Il foglio di calcolo con la rete e la pagina per usarla |
| `fase_a_math_lab/` | Pagina dell'esperimento e risultati |
| `fase_b_symbolic_math_lab/` | Pagina dell'esperimento e risultati |
| `fase_c_esml/` | Protocollo preregistrato, codice congelato, risultati, pagina, verifica Python |
| `fase_d_regolazione/` | Specifica, motore, test, taratura, parametri congelati, bozza di preregistrazione e verifica Python della fase D |
| `fase_e_meta/` | Proposta di meta-adattamento della strategia di apprendimento |
| `ROADMAP.md` | Direzione di ricerca e sequenza dei lavori |
| `docs/` | Documento di lavoro scientifico e ingegneristico, in inglese, in Markdown e PDF, con lo script che rigenera il PDF |

Le pagine `.html` si aprono con un doppio clic: contengono dati e codice, e rieseguono i controlli nel browser.

## Documento di lavoro

`docs/SYMBOLIC_MATH_LAB_WORKING_DRAFT.md` descrive metodo, risultati, limiti e fonti di tutte le fasi. Va aggiornato a ogni sviluppo, seguendo le regole della sua sezione 2; il PDF si rigenera con `python3 docs/build_pdf.py` (serve `reportlab`).

## Fase C in breve

- Protocollo: `fase_c_esml/PREREG_ESML_C1.md`. Congelato prima delle corse, hash in `fase_c_esml/prereg_esml_c1.json`.
- Risultati: `fase_c_esml/out/risultati_fase_c.json`.
- Recuperi funzionali in-domain sulla prova IID, su 60: genoma iniziale 31, ricerca esaustiva 32, genoma evoluto 41,4 (media di 5 corse), migliore fra genomi casuali 34,6.
- Sulla prova con distribuzione alterata il vantaggio scompare: 35,0 contro 37.
- Errata e verifica indipendente: `fase_c_esml/verifica_python/REPORT_VERIFICA_PYTHON.md`.

## Rieseguire

Serve Node 18 o successivo. Per la verifica Python servono Python 3 e numpy.

```
cd fase_c_esml
node test_c.js          # controlli del motore
node run_c.js report    # ricalcola le statistiche dai risultati archiviati
cd ../fase_d_regolazione
node test_regolazione.js
node test_engine_d.js
```

`run_c.js` rifiuta di partire se un file congelato è stato modificato. Il file `.gitattributes` impedisce a git di cambiare i fine riga, che altererebbe gli hash.

## Limiti generali

- I problemi delle Fasi B e C sono generati dalla stessa grammatica usata dalla ricerca, e i dati sono senza rumore.
- Il recupero dichiarato nella Fase C è funzionale e sul dominio dei dati, non recupero esatto della formula.
- Le implementazioni JavaScript e Python hanno lo stesso autore.

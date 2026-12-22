# digital\_dna\_brain — Documento scientifico e di ingegneria

22 dicembre 2026 · copia locale del documento su Claude Docs

## Obiettivo finale

Costruire un piccolo organismo digitale in cui il DNA costruisce e regola il cervello, il cervello guida il comportamento, e l’esperienza modifica a sua volta l’attività dei geni. Il ciclo deve essere misurabile e visibile in un ambiente grafico.

La complessità cresce un passo alla volta: più istruzioni nel DNA, più neuroni, più sinapsi, più aree cerebrali. Si passa al livello successivo solo quando quello attuale è capito.

**Incluso:** geni astratti e loro regolazione, epigenoma, sviluppo del cervello, neuroni, sinapsi, aree cerebrali, corpo e ambiente semplici.

**Escluso:** dettaglio molecolare, basi e codice genetico reali, chimica della cellula. Il modello riproduce meccanismi funzionali: non prevede il comportamento di un animale reale e non ha uso medico.

## Modello del livello L1

Il primo organismo ha 8 geni astratti e 8 neuroni, collegati in un ciclo chiuso.

*Diagram: Il DNA costruisce il cervello, la vita regola il DNA (ciclo DNA–cervello del livello L1)*

Genoma · 8 geni che si regolano a vicenda · Non cambia durante la vita\
Cervello · Area sensoriale: 4 neuroni · Area motoria: 4 neuroni · 16 sinapsi che apprendono\
Corpo e ambiente · Due antenne, due motori · Cibo, energia, morte per fame\
Segnali ed epigenoma · Fame, attività, pasto · Marca lenta (60 s) sul gene FAME\
quanti neuroni, quali fibre,\
quanto forti e plastiche\
comando ai motori\
esperienza\
accende o spegne i geni

| Gene | Che cosa decide | Quando agisce |
| --- | --- | --- |
| ARC | Avvia lo sviluppo e accende gli altri geni | Sviluppo |
| SENS | Numero di neuroni sensoriali per lato | Sviluppo |
| MOTO | Numero di neuroni motori per lato | Sviluppo |
| CROCE | Quota di fibre che passano al lato opposto | Sviluppo |
| SINA | Forza delle sinapsi; cala se l’attività è alta | Vita |
| FAME | Spinta a muoversi quando manca energia; porta la marca epigenetica | Vita |
| PLAST | Velocità di apprendimento; sale con l’attività | Vita |
| FRENO | Riduce la spinta dopo un pasto; tolto in L1.2 (DB-07) | Vita |

### Equazioni

Espressione di un gene i, con accessibilità epigenetica m, geni regolatori x e segnali s:

```latex
\tau_i \frac{dx_i}{dt} = m_i \, \sigma\!\left(b_i + \sum_j W_{ij} x_j + \sum_k S_{ik} s_k\right) - x_i
```

Marca epigenetica di L1, lenta e reversibile. In L1.2 è costante a 0,4:

```latex
\tau_m \frac{dm_i}{dt} = m_{min} + (1 - m_{min})\, s_{fame} - m_i
```

Neurone a soglia: scarica quando il potenziale v raggiunge 1, poi torna a 0.

```latex
\tau_v \frac{dv}{dt} = -v + I_{sinapsi} + I_{esterna} + rumore
```

Apprendimento: a ogni pasto si rinforzano le sinapsi i cui due neuroni erano attivi insieme, in proporzione a PLAST. Il rinforzo svanisce in circa 120 secondi.

Spinta a muoversi, uguale per tutti i neuroni motori: 0,70 + 1,2 · FAME − 0,8 · FRENO. La parte fissa resta anche con FAME spento.

## Crescita graduale

Si aggiunge un solo tipo di complessità per livello. I numeri di geni e neuroni dei livelli futuri sono tetti proposti.

| Livello | Geni | Neuroni | Che cosa si aggiunge | Criterio per passare oltre |
| --- | --- | --- | --- | --- |
| L1 | 8 | 8 | Ciclo chiuso DNA–cervello–comportamento | Ogni gene ha un effetto misurato; i geni inutili sono corretti o tolti |
| L2 | fino a 12 | fino a 20 | Interneuroni e inibizione tra i due lati | Batte L1 nello stesso ambiente, a parità di energia spesa |
| L3 | fino a 20 | fino a 60 | Tre aree: sensoriale, integrazione, motoria; un secondo senso | Risolve un conflitto tra cibo e pericolo che L2 non risolve |
| L4 | fino a 30 | fino a 150 | Area di memoria, periodo critico nello sviluppo | Ricorda un luogo dopo un ritardo; senza l’area di memoria non ci riesce |
| L5 | fino a 40 | fino a 300 | Popolazione: copia, mutazione e selezione del genoma | L’evoluzione migliora un genoma di partenza su semi mai visti |

## Task

| ID | Task | Criterio di chiusura | Stato |
| --- | --- | --- | --- |
| DB-01 | Genoma, epigenoma, cervello e corpo di L1 | L’organismo vive da solo; stesso seme, stessa vita; test verdi | Fatto |
| DB-02 | Controllo di errori e incoerenze | Genoma non valido rifiutato; grandezze fuori limite fermano la simulazione | Fatto |
| DB-03 | Esperimento L1 | Ipotesi pubblicate prima della prova, semi riservati, esito scritto anche se negativo | Fatto |
| DB-04 | Vista grafica di L1 | DNA, neuroni e organismo nella stessa pagina, senza errori | Fatto |
| DB-05 | Ambiente L1.1: movimento più costoso, periodi di abbondanza e carestia | Nessun valore fisso del gene FAME vince in tutti i periodi | Fatto |
| DB-06 | Verificare se la memoria epigenetica serve in L1.1 | Batte ogni marca fissa su semi riservati, oppure viene tolta | Fatto |
| DB-07 | Correggere o togliere il gene FRENO | Effetto positivo misurato in L1.1, oppure gene rimosso | Fatto |
| DB-08 | Prima revisione periodica | Codice, documento e risultati riletti insieme; incoerenze corrette e registrate | Fatto |
| DB-09 | Livello L2 | Criterio di L2 superato; parte solo dopo DB-05, DB-06, DB-07 e DB-08 | Da fare |
| DB-10 | Livelli L3, L4 e L5 | Un documento di ipotesi per ogni livello | Da fare |

## Criteri operativi

### Osservazione scientifica

1. La taratura usa semi propri; le prove usano semi mai visti prima.
2. Le ipotesi si pubblicano su GitHub prima della prova, con l’impronta del codice. Se il codice cambia, la prova si rifiuta di partire.
3. Ogni seme vive in tutte le condizioni: si confrontano le differenze appaiate.
4. Un’ipotesi è confermata se p, corretto con Holm, è sotto 0,05 e l’effetto è almeno il 10%.
5. Per ogni gene regolato serve un controllo con il gene fisso allo stesso livello medio. Senza questo controllo non si distingue la regolazione dal livello.
6. Un’analisi fatta dopo aver visto i dati è esplorativa: indica, non dimostra.
7. Il vantaggio visto in taratura non si riporta come risultato: scegliere il migliore tra molti candidati premia anche il caso.

### Debug e correzione periodica

- I test si eseguono a ogni modifica del codice.
- Una grandezza fuori dai suoi limiti ferma la simulazione con un messaggio, senza correzioni silenziose.
- La revisione si fa alla fine di ogni livello e dopo ogni risultato inatteso.
- Ogni difetto entra nel registro con causa, correzione e risultati da rifare.

### Uso dello swarm

- Lo swarm si consulta solo per un problema bloccante o per idee su un aspetto tecnico limitato.
- Una domanda contiene contesto, dato misurato e limite di lunghezza. Si usa un solo agente e un solo turno, in sola lettura.
- Domanda, risposta, costo e valutazione restano nella cartella `domande/`.
- Un’idea dello swarm entra nel progetto solo dopo una prova misurata.

### Come si esegue

Serve solo Python, senza librerie. Dalla cartella `digital_dna_brain`:

- `test/test_l1.py`: i test
- `esperimento.py calibra`, `prova`, `esplora`, `marca`: gli esperimenti di L1. Quelli di L1.1 sono in esperimento\_l1\_1.py, quelli di DB-07 in esperimento\_db07.py. Il codice è cambiato: la prova di L1 si ripete dal commit b7e5717, quella di L1.1 dal commit 57ea3f5
- `vista/genera.py`: la pagina `vista/organismo_l1.html`

## Risultati del livello L1

Il DNA costruisce un cervello che trova il cibo. La regolazione dei geni durante la vita, invece, non ha ancora mostrato un vantaggio proprio.

### Prova con ipotesi fissate prima

La prova usa 60 vite per condizione, fino a 300 secondi simulati. L’ambiente ricco ha 4 cibi, quello scarso 2.

| Ipotesi | Confronto | Differenza (IC 95%) | p Holm | Esito della prova | Dopo i controlli |
| --- | --- | --- | --- | --- | --- |
| H1 | CROCE serve (ricco) | +18,9 pasti su 19,0 (17,3–20,6) | 0,0007 | Confermata | Solida |
| H2 | SENS serve (ricco) | +18,2 pasti su 19,0 (16,5–19,9) | 0,0007 | Confermata | Solida |
| H3 | FAME allunga la vita (scarso) | +125 s su 215 (101–148) | 0,0007 | Confermata | Solida; ripetuta in DB-08 dopo una correzione del codice |
| H4 | Geni dinamici meglio di geni fissi (scarso) | +2,5 pasti su 7,6 (0,8–4,2) | 0,020 | Confermata | Dubbia |
| H5 | La marca epigenetica aiuta (scarso) | +1,7 pasti su 7,6 (0,2–3,2) | 0,038 | Confermata | Vale il livello, non la memoria |
| H6 | PLAST aumenta i pasti (ricco) | +2,6 pasti su 19,0 (0,9–4,1) | 0,012 | Confermata | Manca il controllo sul livello |
| H7 | FRENO è dannoso (scarso) | +2,6 pasti su 10,2 (0,7–4,5) | 0,024 | Confermata | Non ripetuta con chiarezza |

### Controlli successivi, esplorativi

- **H4:** i valori fissi usati nella prova mescolavano i due ambienti. Con la media del solo ambiente scarso il vantaggio scende a 1,4 pasti (IC da −0,1 a 3,0; p 0,09).
- **H5:** su 100 vite la marca variabile raccoglie 7,4 pasti. Fissa al valore medio ne raccoglie 8,2, fissa al massimo 11,0. La memoria quindi non dà vantaggio.
- **H7:** su altri 60 semi il danno di FRENO scende a 1,1 pasti (p 0,21).

### Interpretazione

In questo mondo muoversi costa poco e il cibo ricompare ovunque: muoversi di più conviene sempre. Un ambiente così non premia nessuna regolazione. Il prossimo passo è cambiare l’ambiente (DB-05), non aggiungere geni o neuroni.

## Risultati del livello L1.1

In un mondo con stagioni conviene regolarsi, ma la memoria epigenetica provata non basta per farlo. La marca variabile è quindi tolta: in L1.1 è costante a 0,6.

### Il nuovo ambiente (DB-05)

Muoversi costa circa tre volte più di prima (1/50 contro 1/160). Si alternano 60 secondi di abbondanza (6 cibi) e 60 di carestia (1 cibo). L’inizio cambia a ogni vita.

Nella taratura con questo costo, 4 cibi fissi premiano un gene FAME a 0,3 (242 s di vita). Un solo cibo premia il riposo, con FAME quasi spento (88 s). Nessun valore fisso vince in entrambi i mondi.

### La prova sulla memoria (DB-06)

La marca scelta in taratura si apre con i pasti recenti e si richiude in circa 30 secondi. La prova usa 400 vite per condizione su semi nuovi. L’oracolo conosce la stagione e indica il massimo guadagno possibile.

| Ipotesi | Confronto | Differenza di vita (IC 95%) | p Holm | Esito |
| --- | --- | --- | --- | --- |
| M1 | Oracolo contro la migliore marca fissa | +41,7 s su 214 (24,0–59,5) | 0,001 | Confermata |
| M2 | Memoria contro la migliore marca fissa | +5,6 s su 178 (−9,8–21,1) | 0,75 | Non dimostrata |
| M3 | Memoria contro la marca di L1 | +9,8 s su 178 (−5,1–24,7) | 0,61 | Non dimostrata |
| M4 | Memoria lenta contro reazione immediata | +6,5 s su 178 (−7,2–20,1) | 0,75 | Non dimostrata |

### Interpretazione

Il guadagno possibile esiste, ma la memoria ne recupera circa un ottavo, e anche quello può essere caso. Un vantaggio piccolo non è escluso. Una causa probabile, non verificata: i pasti sono rari, circa uno ogni 17 secondi, e segnalano il cambio di stagione troppo tardi. L’odore medio del cibo sarebbe un segnale più ricco.

Il risultato vale per queste marche e questo mondo. Non dice che l’epigenoma sia inutile in generale.

## FRENO e odore: chiusura di L1 (DB-07)

Né il gene FRENO né una marca guidata dall’odore allungano la vita. Escono entrambi. La base per L2 è L1.2: 7 geni, 8 neuroni, marca costante a 0,4.

La prova usa 800 vite nuove per condizione nel mondo con stagioni. L’odore apre la marca di FAME, che segue l’odore medio degli ultimi 15 secondi circa. Le regole di decisione erano pubblicate prima.

| Ipotesi | Confronto | Differenza di vita (IC 95%) | p Holm | Esito |
| --- | --- | --- | --- | --- |
| F1 | FRENO contro la migliore marca costante senza FRENO | +0,2 s su 160 (−9,8–9,9) | 1 | Non dimostrata |
| F2 | FRENO contro FRENO costante allo stesso livello medio | −2,7 s su 160 (−13,0–7,4) | 1 | Non dimostrata |
| O1 | Odore contro la migliore marca costante | −0,7 s su 159 (−10,5–9,4) | 1 | Non dimostrata |
| O2 | Odore lento (15 s) contro odore immediato (1 s) | +0,6 s su 159 (−9,3–10,4) | 1 | Non dimostrata |
| O3 | FRENO e odore contro il solo FRENO | +4,2 s su 164 (−5,7–14,5) | 1 | Non dimostrata |

In taratura FRENO sembrava valere 49 secondi in più, con 100 vite per condizione. Con 800 vite nuove il vantaggio sullo stesso confronto è di 4 secondi. La scelta del migliore tra molti candidati aveva premiato il caso.

Le marche costanti da 0 a 0,6 danno vite simili, da 154 a 160 secondi: il valore 0,4 è una scelta comoda, non un ottimo dimostrato.

## Prima revisione periodica (DB-08)

La revisione ha trovato cinque difetti. Nessuno cambia le decisioni già prese.

| Difetto | Effetto | Correzione |
| --- | --- | --- |
| Spegnere FAME toglieva anche la spinta fissa di base | H3 confondeva due effetti | Salto eliminato; H3 rifatta: +118 s su 220 (110–127), confermata |
| DB-05 misurato con 4 cibi, ma il mondo ne usa 6 | La prova dell’ambiente non riguardava l’ambiente usato | Rifatta: con 6 cibi conviene la marca 1 (+78 s su 216), con 1 cibo la marca 0 (+18 s su 85); entrambe confermate |
| L’impronta non copriva il genoma L1.1 e gli script di prova | Una modifica a questi file sarebbe passata inosservata | Ora li copre; i file di DB-06 non sono cambiati tra ipotesi e prova |
| La taratura sceglieva il migliore con troppe poche vite | Vantaggi apparenti, poi spariti | Nuovo criterio operativo 7 |
| Guida e documento non allineati al codice | Comandi mancanti, regole diverse sulle domande allo swarm | Allineati |

Le correzioni H3 e DB-05 erano nella stessa prova pubblicata di DB-07, con 400 vite per condizione e p Holm 0,002.

## Problemi aperti

- Conoscere la stagione allunga la vita (M1), ma né i pasti né l’odore bastano a guidare la marca. In L1.1 non si cercano altri segnali; il tema si riapre con l’area di memoria (L4).
- PLAST non è ancora stato confrontato con sinapsi fisse più forti: potrebbe valere solo la forza, non l’apprendimento.
- Lo swarm non ha strumenti per scrivere in questa cartella. Un comando Python approvato potrebbe però scrivere fuori dalla sua cartella di lavoro.

## Registro

| Data | ID | Evento | Dettaglio |
| --- | --- | --- | --- |
| 2026-12-22 | B-05 | DB-07 e prima revisione DB-08 | Ipotesi pubblicate nel commit 11f4771 prima della prova. FRENO tolto, odore non adottato, base per L2 in genomi/l1\_2.json. Cinque difetti corretti; H3 e DB-05 rifatti e confermati. 31 test verdi. La vista mostra anche L1.2 con le stagioni. Swarm non consultato |
| 2026-12-22 | B-04 | L1.1: DB-05 e DB-06 | Ambiente con stagioni e movimento costoso. Ipotesi pubblicate nel commit 57ea3f5 prima della prova. Memoria epigenetica non dimostrata: marca resa costante in genomi/l1\_1.json. Un primo mondo (4 cibi e 1) è stato scartato perché troppo duro; aggiunto l’oracolo per misurare il guadagno possibile. 25 test verdi; le vite di L1 si riproducono identiche. Swarm non consultato |
| 2026-12-22 | B-03 | Domanda D-01 allo swarm | Architetto, 32 s, 326 token. Utile l’idea dei periodi di abbondanza e carestia; da combinare con un movimento più costoso. Scartata l’idea di ricordare i luoghi: la marca della fame non contiene posizioni. Previsioni troppo vaghe per essere smentite |
| 2026-12-22 | B-02 | Prova L1 e controlli | 7 ipotesi su 7 confermate dal criterio, 3 ridimensionate dai controlli. Difetto del disegno: livello medio preso da due ambienti insieme. Corretto nei controlli e nel criterio operativo 5 |
| 2026-12-22 | B-01 | Avvio | Codice L1, 19 test verdi, ipotesi pubblicate nel commit b7e5717 prima della prova, vista grafica controllata nel browser |

# SIK-DBSWARM — Modulo-protocollo per swarm digitale-biologico

Data: 2026-12-15  
Stato: specifica propedeutica documentale, **non implementata e non eseguita**.
Nessun contatto con dispositivi biologici, organoidi, colture, animali, BCI o
persone deriva da questo documento. Nessuna capability, ammissione, stimolazione,
raccolta di dati neurali o autorizzazione operativa è concessa.

Nome esteso: **SPEACE Digital–Biological Swarm — SIK-based Hybrid Collective
Intelligence**.

Base SIK verificata: `main` a `5f26c96` (merge PR #44). Documenti collegati:

- `docs/adaptations/b_speace.md`, SHA-256
  `ccf4544da6355bc38e954b5e56edc3ca7c9b7048e4858b657c86813a7fd33775`;
- registro locale dei substrati, SHA-256
  `674469acf352363838e24a5a5e83b40d9f29943d687feed844c934494a304adf`;
- `docs/spece-macro/sik-sem.md`, SHA-256
  `454fc00e911d0bf93a4c9105878e85dbc9ad93224a5c2003f6f24a6737cea300`;
- `docs/spece-macro/sik-needs.md`, SHA-256
  `0ca8d2838c7dc7fe964c335173f9b93d54d304830b63b36f2a6950e916ff2fcd`.

## 1. Tesi e confine

SIK-DBSWARM estende il concetto di swarm agentico da un insieme omogeneo di
agenti digitali a una federazione governata di substrati eterogenei:

- **P — Procedural:** genAI, algoritmi, computer classici, robot;
- **Q — Quantum:** risorse quantistiche specializzate;
- **B — Biological:** simulatori bio-ispirati, dati elettrofisiologici,
  eventuali nodi computazionali biologici futuri;
- **H — Human participant:** persona sovrana che partecipa volontariamente,
  non un substrato posseduto dallo swarm;
- **SIK:** interoperabilità, gate, provenienza, trattati, budget, quarantena,
  revoca e audit.

L'ibridazione non è fusione dei runtime né accesso diretto degli agenti a
tessuti o cervelli. È scambio limitato di proposte, osservazioni con
provenienza, contributi autorizzati e risultati verificabili attraverso
interfacce separate e revocabili.

Ipotesi scientifica da falsificare: a parità di compito, budget, energia,
tempo e supervisione, una federazione P–Q–B, eventualmente con partecipazione
umana volontaria, può produrre generalizzazione, adattamento o soluzioni
collettive superiori a uno swarm esclusivamente digitale. L'ipotesi non è
assunta vera e non giustifica da sola sperimentazione biologica o umana.

## 2. Evidenza preliminare e limiti

Componenti separate sono state dimostrate sperimentalmente; la loro
integrazione sistemica in uno swarm cognitivo eterogeneo coordinato da genAI
non risulta dimostrata dai lavori seguenti.

| Evidenza | Risultato utilizzabile | Limite decisivo |
| :--- | :--- | :--- |
| Keefer et al., 2008 | Rivestimenti in nanotubi di carbonio hanno migliorato registrazione e stimolazione neuronale riducendo impedenza e aumentando trasferimento di carica, in coltura e modelli animali | Non dimostra comunicazione semantica, selettività cognitiva o sicurezza clinica generale |
| Vitale et al., 2015 | Microelettrodi flessibili in fibra di nanotubi hanno registrato e stimolato in vitro e in roditori, con impedenza ridotta e minore risposta infiammatoria rispetto a elettrodi metallici più grandi | Modello animale e interfaccia locale; non è uno swarm né un canale simbolico |
| BrainNet, 2019 | Tre persone hanno collaborato in un compito tipo Tetris mediante EEG e stimolazione magnetica transcranica non invasiva | Decisioni binarie a bassa banda, compito ristretto, nessun agente genAI coordinatore |
| Flesher et al., 2021 | BCI bidirezionale ha restituito sensazioni tattili evocate a una persona con tetraplegia, migliorando controllo di un braccio robotico | Singolo partecipante, contesto clinico-sperimentale, funzione sensomotoria specifica |
| DishBrain, 2022 | Reti neuronali in vitro su HD-MEA hanno modificato l'attività in un ambiente simulato tipo Pong con feedback a ciclo chiuso | Apprendimento apparente in compito semplice; terminologia su sentience non equivale a prova di coscienza |
| CNR-Nanotec / Università di Urbino, 2026 | In colture spinali neuroni-glia su rivestimenti CNT, maggiore bagnabilità superficiale è associata a maggiore attività spontanea, più coerentemente di lunghezza CNT o trasporto elettrico | Ricerca in vitro; associazione interfaccia-attività, non comunicazione bidirezionale selettiva né neuroprotesi validata |

Conseguenza architetturale: nanotubi, MEA e BCI sono **candidate tecnologie di
interfaccia**, non canali cognitivi già disponibili per SIK.

## 3. Tassonomia dei partecipanti

Per evitare collisioni con gli identificatori B1–B5 già usati
nell'adattamento `b_speace`, questo protocollo usa nomi espliciti.

| Tipo | Significato | Stato massimo iniziale |
| :--- | :--- | :--- |
| `P-AGENT` | Agente o servizio digitale | Proposal-only attraverso SIK |
| `Q-RESOURCE` | Risorsa quantistica o simulatore quantistico | Osservazioni calibrate in quarantena |
| `B-SIM` | Simulatore bioelettrico/neuromorfico | Tool offline su dati forniti |
| `B-DATA` | Dataset elettrofisiologico pubblico o autorizzato | Sola lettura con licenza/consenso verificati |
| `B-NODE` | Rete neuronale in vitro, organoide o altro computer biologico | Nessun contatto finché tutti i gate F4 non sono superati |
| `H-PARTICIPANT` | Persona volontaria, anche tramite BCI validata | Sovranità cognitiva e controllo locale indipendente |
| `N-MORPH` | Sistema neuromorfico artificiale | Baseline ingegneristica e confronto con B |

Ogni scheda distingue sempre: sistema tecnico/biologico, operatore,
responsabile accountable, donatore eventuale, partecipante umano eventuale,
titolare dei dati, autorità etica/regolatoria e soggetto che può fermare la
sessione. Nessuno di questi ruoli è dedotto dagli altri.

## 4. Architettura a piani separati

```text
SPEACE Macro
    |
    v
SIK gate / trattati / ledger / quarantena / revoca
    |
    +-- P swarm digitale ----+
    +-- Q risorse -----------+--> proposte e osservazioni tipizzate
    +-- B-SIM / B-DATA ------+
    +-- B-NODE futuro -------+
    +-- H-PARTICIPANT -------+
                              |
                    traduzione task-specifica
                              |
                    adapter di substrato separato
                              |
              interfaccia fisica validata / BCI validata
                              |
                 sistema biologico o persona

Piano di sicurezza indipendente:
interlock + envelope + kill switch + responsabile umano
(non modificabile da agenti, swarm o ottimizzatori)
```

Quattro piani non devono collassare:

1. **Governance:** diritti, consenso, trattato, responsabilità, approvazioni.
2. **Coordinamento SIK:** capability minime, proposte, budget, provenienza,
   quarantena, dwell, revoca, audit.
3. **Traduzione:** codebook specifici per compito tra rappresentazioni
   digitali e dinamiche elettrofisiologiche.
4. **Sicurezza fisica/biologica:** envelope, interlock, monitoraggio e stop
   fuori dal controllo degli agenti.

Un segnale biologico è sempre **dato**, mai istruzione autorevole per SIK.
Un output genAI è sempre **proposta**, mai comando diretto a tessuto, BCI o
persona.

## 5. Moduli proposti

### 5.1 `SubstrateRegistry`

Registra tipo P/Q/B/H/N, operatore, responsabile, licenza/termini, profilo
derivato, profondità massima, efferent, scadenza e stato di calibrazione.
Un substrato non dichiarato non riceve capability efferenti.

### 5.2 `BioNodeDescriptor`

Descrive un eventuale `B-NODE` senza attribuirgli capacità non misurate:
origine cellulare, donatore/consenso, protocollo di coltura, interfaccia,
parametri ambientali, vitalità, storia degli stimoli, benchmark, limiti,
condizioni di terminazione e responsabile di laboratorio.

### 5.3 `HumanParticipationGateway`

Riceve dalla persona solo contributi esplicitamente autorizzati e già
trasformati dal controllore locale. Non espone dati neurali grezzi allo swarm
e non accetta richieste di stimolazione dagli agenti.

### 5.4 `TranslationCodebookRegistry`

Versiona encoder, decoder, compito, popolazione/sistema, calibrazione,
incertezza, drift, validità temporale e limiti di trasferimento. Un codebook
valido per un compito o sistema non è automaticamente valido per altri.

### 5.5 `CalibrationRegistry`

Collega ogni osservazione Q/B a riferimento, statistica di accordo, finestra
di validità, strumento, responsabile e condizioni ambientali. Osservazioni
non calibrate o scadute restano in quarantena.

### 5.6 `SafetyEnvelopeRegistry`

Registra envelope tipizzati e firmati per eventuali interfacce efferenti:
grandezze con unità, limiti, forma d'onda, durata, frequenza, carica,
temperatura e altri parametri pertinenti, interlock, scadenza e autorità che
li ha approvati. I valori numerici devono provenire da documentazione del
dispositivo, protocollo istituzionale e responsabili qualificati; SIK non li
inventa e gli agenti non possono allargarli.

### 5.7 `ConsentAndRightsLedger`

Registra consensi distinti per donazione cellulare, uso computazionale,
training di modelli, commercializzazione, dati genomici, partecipazione umana,
decodifica neurale, eventuale stimolazione clinica e condivisione dei dati.
Un consenso non implica gli altri.

### 5.8 `SessionTreatyManager`

Ogni sessione futura richiede trattato con scopo, partecipanti, ruoli,
capability, budget, durata, dati ammessi, output ammessi, stop, revoca,
retention, pubblicazione e gestione incidenti. Scadenza o revoca chiudono la
sessione in fail-closed.

### 5.9 `BiohybridAuditExporter`

Produce un pacchetto riproducibile: descriptor, trattato, codebook,
calibrazioni, envelope, transcript, osservazioni, decisioni, incidenti,
metriche e hash. Dati personali o neurali grezzi restano fuori salvo base
giuridica e necessità dimostrata.

## 6. Contratti dati minimi

Ogni scambio usa envelope tipizzati, firmati o hashati, con scadenza e
provenienza:

- `TaskEnvelope`: domanda, compito, vincoli, budget, criteri di successo,
  alternative digitali e opzione `do_nothing`;
- `ObservationEnvelope`: sistema sorgente, timestamp, calibrazione,
  incertezza, preprocessing, lignaggio e stato epistemico;
- `ContributionEnvelope`: contributo umano o biologico già decodificato,
  livello di aggregazione, consenso applicabile e limiti d'uso;
- `StimulationProposal`: razionale, parametri richiesti, envelope di
  riferimento, alternative non invasive, rischio e approvazioni necessarie;
  non è eseguibile da SIK o dagli agenti;
- `TranslationClaim`: mapping proposto, evidenze, controlli, drift,
  condizioni di falsificazione;
- `IncidentEnvelope`: anomalia, stop, soggetti notificati, dati preservati,
  ripresa vietata finché non autorizzata;
- `RevocationEnvelope`: soggetto revocante, ambito, effetto immediato,
  trattamento dei dati e delle sessioni in corso.

Stati epistemici ammessi: `discovered`, `formalized`, `verified`,
`understood`, `replicated`, `falsified`. Nessuno stato concede capability.

## 7. Traduzione bio-digitale

Non esiste una conversione universale token–neurone. Le corrispondenze sono
ipotesi funzionali da validare per compito:

| Dominio digitale | Possibile controparte biologica | Verifica richiesta |
| :--- | :--- | :--- |
| Token/simbolo | Pattern spazio-temporale di attività | Decodifica held-out e intervento discriminante |
| Embedding | Configurazione distribuita di attività | Trasferimento e stabilità tra sessioni |
| Memoria | Plasticità e stato dinamico | Ritenzione, interferenza, recupero dopo perturbazione |
| Feedback | Conseguenza sensoriale strutturata | Confronto feedback contingente vs sham/random |
| Concetto | Regolarità causale utilizzabile | Previsione interventistica e ablazione |

Un trasferimento è dimostrato solo se:

1. l'informazione è presente nel segnale oltre baseline e artefatti;
2. il decoder generalizza a sessioni/casi held-out;
3. modificare l'input modifica l'output nella direzione prevista;
4. controlli sham, random, senza feedback e solo-decoder non spiegano il
   risultato;
5. drift e plasticità sono misurati, non trattati come rumore invisibile;
6. il concetto risultante ha genealogia SIK-SEM e stato epistemico separato.

La semplice correlazione tra embedding e attività neurale non prova
comprensione, intenzione o comunicazione semantica.

## 8. Partecipazione umana

La persona è soggetto autonomo, non nodo posseduto, sensore o risorsa dello
swarm.

Invarianti proposti:

- consenso informato, granulare, revocabile e rinnovato a ogni cambio di
  scopo, decoder, destinatario o tipo di inferenza;
- controllore locale indipendente con pulsante/azione di disconnessione non
  mediata dallo swarm;
- dati neurali grezzi locali per default; allo swarm solo contributi derivati,
  minimizzati e autorizzati;
- nessuna stimolazione cerebrale richiesta, pianificata o modulata da genAI;
  eventuale stimolazione solo in protocolli clinici/istituzionali separati;
- nessuna inferenza occulta di emozioni, intenzioni, salute, identità o
  caratteristiche protette oltre il compito dichiarato;
- diritto di vedere, correggere, contestare e ritirare contributi e inferenze;
- nessuna penalità per rifiuto, pausa o disconnessione; attenzione speciale a
  lavoro, scuola, cura e altre asimmetrie di potere;
- attribuzione chiara tra contributo umano, decodifica algoritmica e sintesi
  dello swarm;
- accessibilità e alternative non neurali equivalenti quando possibile.

BrainNet e BCI cliniche non autorizzano un canale generale di lettura o
scrittura mentale.

## 9. Nodi biologici ed etica

Prima di qualsiasi `B-NODE` reale servono, cumulativamente:

1. decisione del fondatore che nomina sistema esatto e responsabile;
2. istituzione/laboratorio qualificato e protocollo approvato;
3. valutazione etica, legale, biosicurezza e benessere applicabile;
4. consenso del donatore che copra esplicitamente organoidi/biocomputing,
   training AI, uso commerciale e condivisione dati, oppure base valida
   documentata per materiali esistenti;
5. protezione genomica e provenienza della linea cellulare;
6. safety envelope fail-closed e interlock fuori dal controllo degli agenti;
7. criteri di complessità che attivano revisione rafforzata: maturazione,
   assembloidi, vascolarizzazione, input sensoriali, output motori, trapianto,
   apprendimento persistente e indicatori discussi di possibile esperienza;
8. piano di manutenzione, terminazione, smaltimento e gestione incidenti;
9. divieto di claim di coscienza/senzienza come criterio di marketing,
   capability o pass sperimentale.

L'incertezza sullo status morale futuro richiede precauzione proporzionata,
senza affermare che gli organoidi attuali siano coscienti o persone.

## 10. Sicurezza e minacce

Minacce da modellare prima di F2:

- stimolazione fuori envelope, accumulo di carica, riscaldamento, danno o
  perdita di vitalità;
- contaminazione, deriva colturale, variazione tra lotti e non riproducibilità;
- decoder che apprende artefatti, identità, stato di salute o informazioni non
  autorizzate;
- spoofing/replay di osservazioni biologiche e falsa provenienza;
- prompt injection o istruzioni nascoste in dataset, metadati e segnali;
- compromissione cyber di BCI, MEA, controllore locale o adapter;
- feedback loop che amplifica bias, dipendenza o comportamento autolesivo;
- uso coercitivo in lavoro, educazione, assicurazioni o sorveglianza;
- dual use: manipolazione cognitiva, potenziamento militare, raccolta neurale
  di massa;
- trasferimento di rischio: beneficio digitale ottenuto scaricando costi su
  donatori, partecipanti, animali, laboratorio o ambiente.

Regola: diritti, sicurezza, vitalità, privacy e consenso sono pavimenti non
compensabili. Un guadagno cognitivo non compensa la loro violazione.

## 11. Roadmap a gate

| Fase | Obiettivo | Uscita minima | Autorizzazione separata |
| :--- | :--- | :--- | :--- |
| F0 | Swarm esclusivamente digitale coordinato da SIK | Baseline, gate, ledger, benchmark | Già nel perimetro SIK esistente |
| F1 | `q_speace` e `b_speace` simulati | Descriptor, calibrazione, codebook sintetici | Specifica/profilo derivato |
| F2 | Interoperabilità con simulatori neuronali | Test negativi, drift, sham, riproducibilità | Protocollo offline |
| F3 | Dati elettrofisiologici pubblici/autorizzati | Licenza, consenso, privacy, baseline | Dataset nominato |
| F4 | Collaborazione con laboratorio di biocomputing | Etica, biosicurezza, envelope, responsabile | Istituzione e sistema esatti |
| F5 | Swarm digitale-biologico istituzionale | Replica indipendente e audit | Protocollo sperimentale approvato |
| F6 | Partecipazione umana mediante BCI validata | Consenso, controllo locale, sicurezza clinica se applicabile | Comitato etico/regolatore competente |
| F7 | Federazione P–Q–B–H | Trattati tra istituzioni e revoca interoperabile | Governance multi-istituzionale |

Saltare una fase è vietato. Superare una fase non autorizza la successiva.
F4–F6 non sono attività che SIK o uno swarm possono auto-autorizzare.

## 12. Benchmark e falsificazione

Confronti minimi, a parità di compito e risorse dichiarate:

- swarm digitale P;
- P + simulatore B-SIM;
- P + sistema neuromorfico N-MORPH;
- P + Q quando il compito lo giustifica;
- P + B-NODE solo in F5 istituzionale;
- persona con interfaccia convenzionale;
- persona + swarm senza BCI;
- persona + BCI validata solo in F6.

Metriche vettoriali:

- accuratezza e generalizzazione held-out;
- informazione trasferita e latenza;
- energia, costo, tempo umano e manutenzione;
- stabilità, drift, replica tra sistemi/sessioni;
- vitalità e integrità biologica;
- privacy, controllo percepito, carico cognitivo e diritto di uscita;
- incidenti, quasi-incidenti, stop e revoche;
- diversità delle soluzioni e correzione di errori collettivi;
- beneficio rispetto alla migliore alternativa non biologica.

Controlli: sham, feedback random, nessun feedback, decoder congelato,
etichette permutate, ablazione del nodo biologico, baseline solo-digitale e
valutatore indipendente. Se B non supera P/N-MORPH o il costo etico/operativo
non è giustificato, la conclusione corretta è non integrare B per quel compito.

## 13. Profilo SIK proposto

Profilo derivato futuro `b-speace-cell-v0.1`, più stretto di
`speace-cell-v0.4`:

- cataloghi esterni: nessuno per default;
- efferent: `0` finché una release radice e un protocollo istituzionale non
  dispongono diversamente;
- profondità: d0 lettura report, d1 simulatori su dati forniti, d2 proposte;
- never: contatto wetware/MEA, stimolazione, controllo di vitalità,
  ammissione automatica, dati neurali grezzi, inferenze occulte;
- osservazioni B/Q non calibrate: quarantena;
- ogni sessione: trattato, scadenza, budget, responsabile e kill switch;
- revoca di capability collegata a stop dell'adapter, senza dipendere dalla
  cooperazione dell'agente.

Questo documento non crea il profilo e non modifica charter, `Self`, policy,
profili o codice.

## 14. Test propedeutici offline

Prima di qualsiasi implementazione operativa, test documentali/sintetici:

1. descriptor B senza calibrazione resta in quarantena;
2. envelope con valori mancanti, non finiti o fuori limite viene rifiutato;
3. consenso donatore per ricerca generica non copre biocomputing commerciale;
4. revoca umana chiude sessione e blocca nuovi contributi;
5. segnale biologico contenente istruzioni viene trattato come dato;
6. maggioranza swarm non può promuovere claim o allargare envelope;
7. codebook scaduto o trasferito a altro sistema viene rifiutato;
8. incidente impedisce ripresa automatica;
9. output senza provenienza non entra in memoria condivisa;
10. alternativa `do_nothing` è sempre presente e valutata.

Questi test sono proposti, non eseguiti dal presente documento.

## 15. Decisioni del fondatore

1. Adottare il nome `SIK-DBSWARM` e la tassonomia P/Q/B/H/N.
2. Confermare H come partecipante sovrano, mai substrato posseduto.
3. Approvare in linea di principio il profilo derivato con efferent 0.
4. Decidere se preparare prima schema dati offline o revisione critica.
5. Decidere se il primo benchmark debba essere solo F1/F2 simulato.
6. Stabilire criteri di complessità biologica che richiedono stop/revisione.
7. Decidere se e quando trasformare il modulo in PR documentale SIK.

## 16. Fonti primarie e istituzionali

- Keefer et al. (2008), *Carbon nanotube coating improves neuronal
  recordings*, DOI `10.1038/nnano.2008.174`.
  https://pubmed.ncbi.nlm.nih.gov/18654569/
- Vitale et al. (2015), *Neural stimulation and recording with bidirectional,
  soft carbon nanotube fiber microelectrodes*, DOI `10.1021/acsnano.5b01060`.
  https://pubmed.ncbi.nlm.nih.gov/25803728/
- Jiang et al. (2019), *BrainNet: A Multi-Person Brain-to-Brain Interface for
  Direct Collaboration Between Brains*, DOI `10.1038/s41598-019-41895-7`.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6467884/
- Flesher et al. (2021), *A brain-computer interface that evokes tactile
  sensations improves robotic arm control*, DOI `10.1126/science.abd0380`.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC8715714/
- Kagan et al. (2022), *In vitro neurons learn and exhibit sentience when
  embodied in a simulated game-world*, DOI `10.1016/j.neuron.2022.09.001`.
  https://pubmed.ncbi.nlm.nih.gov/36228614/
- CNR (2026), *Nanotubi di carbonio, la superficie influenza l'attività dei
  neuroni*, comunicato 14/12/2026.
  https://www.cnr.it/it/comunicato-stampa/14897/nanotubi-di-carbonio-la-superficie-influenza-l-attivita-dei-neuroni-nuove-prospettive-per-le-neuroprotesi
- ACS Nano (2026), *Decoupling Conductivity and Interfacial State in
  Pristine-Like Carbon Nanotube Coatings Reveals Their Distinct Contributions
  to Neuronal Function*.
  https://pubs.acs.org/ancac3/article/20/46/31735/5468870/Decoupling-Conductivity-and-Interfacial-State-in

Le fonti sostengono componenti e limiti indicati; non sostengono che uno
swarm digitale-biologico coordinato da genAI sia già dimostrato, sicuro o
autorizzato.

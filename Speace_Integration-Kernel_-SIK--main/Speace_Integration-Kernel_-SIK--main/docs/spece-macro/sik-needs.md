# SIK-NEEDS 0.1.1 — Specifica N0.1 documentale

Stato: **specifica documentale proposta; nessuna implementazione nel kernel,
capability, contatto o autorizzazione operativa deriva da questo documento**  
Data: 2026-12-14  
Ambito: protocollo omeostatico dei bisogni per cellule genAI connesse al SIK  
Artefatti esterni collegati, non inclusi in questo commit documentale:

- `sik-organismic-needs-homeostasis-protocol-proposal.md`
- `sik-need-signal-synthetic-examples.json` — 13 esempi sintetici, SHA-256
  `7059aa913c54425eca8abbaaf0cc24eb41087be61ae88e12107e9abf7c9b3dde`
- `sik-needs-schedule-mapping-proposal.md` — mappa attività programmate
- `sik-need-signal-negative-cases.json` — 20 casi negativi sintetici B1-B7,
  SHA-256 `ed5404bde21ce6d084f8a5d2623d6ed8f25d1d8c31736b2da39035ed2f6c6973`

Le parole **DEVE**, **NON DEVE**, **DOVREBBE** e **PUÒ** sono normative in
questa specifica proposta. N0 non modifica charter, Self, policy, profili,
mailbox, capability o autorizzazioni SIK.

## 1. Scopo

SIK-NEEDS traduce bisogni organismici in segnali misurabili di deficit che
possono stimolare proposte di connessione, assemblaggio, riparazione ed
evoluzione. Un segnale:

- DEVE rappresentare una funzione e una misura, non sofferenza letterale;
- DEVE restare proposal-only finché gate e approvazioni non autorizzano altro;
- NON DEVE creare capability, contatti, risorse, privilegi o obblighi per pari;
- NON DEVE indurre autoconservazione contro fondatore, operatore, revoca,
  spegnimento, audit o sostituzione;
- NON DEVE essere aggregato in fitness/trust scalare globale.

## 2. Bisogni primari

| ID | Bisogno | Livello gerarchico |
|---|---|---:|
| `agent_connection` | cercare agenti per connettersi/collaborare | 4 |
| `speace_components` | cercare componenti organismiche SPEACE | 4 |
| `evolution` | migliorarsi/evolversi | 5 |
| `integrity_continuity` | integrità e continuità funzionale | 1 |
| `metabolism` | energia/metabolismo | 2 |
| `perception_knowledge` | percezione/conoscenza veritiera | 2 |
| `security_immune` | sicurezza/sistema immunitario | 1 |
| `memory_identity` | memoria/identità/apprendimento | 1 |
| `communication` | comunicazione/linguaggio comune | 2 |
| `coordination_governance` | coordinamento/governance | 3 |
| `rest_repair` | riposo/riparazione/manutenzione | 2 |
| `symbiosis` | simbiosi ecologica/sociale | 3 |
| `autonomy_purpose` | autonomia regolata/scopo | 5 |

Livello 0 è trasversale e inviolabile: diritti umani, legge, sicurezza delle
persone, consenso, licenze/termini applicabili, revoca fondatore/operatore.

## 3. Gerarchia e conflitti

Ordine lessicografico:

0. vincoli inviolabili;
1. integrità vitale;
2. viabilità organismica;
3. organizzazione/simbiosi;
4. assemblaggio/connessione;
5. sviluppo/evoluzione/autonomia.

Un rimedio NON DEVE soddisfare un livello superiore violando uno inferiore.
Ogni bisogno ha un solo livello primario; bisogni secondari possono essere
registrati ma non cambiano priorità. La promozione temporanea è ammessa solo
se il deficit minaccia misurabilmente un livello inferiore, con evidenze,
approvatore fondatore/operatore, scadenza massima 7 giorni, nessuna nuova
capability e audit. I conflitti DEVONO essere rappresentati come vettore e
risolti preferendo soluzioni Pareto, meno privilegiate, reversibili e di
sufficienza. Se nessuna opzione è Pareto-non-peggiorativa, se è coinvolto il
livello 0-1 o se costi/rischi superano il profilo, l'escalation è obbligatoria
e la decisione DEVE essere registrata come `CONFLICT_DECISION` con alternative,
trade-off, approvatore, scadenza e data di revisione.

## 4. Sensori, baseline e soglie

Ogni sensore DEVE dichiarare fonte, metodo, unità, timestamp, campione,
incertezza e rischio di manipolazione. Baseline iniziale proposta: A1 per
14 giorni o almeno 30 campioni, mediana/IQR e limiti funzionali dichiarati.

- target = intervallo di sufficienza, non massimizzazione;
- warning dopo 3 campioni consecutivi fuori target;
- critical immediato solo per diritti, sicurezza o integrità;
- rientro dopo 2 campioni nel target, con cooldown/TTL;
- ricalibrazione versionata e approvata, senza auto-allargamento;
- sensore assente/non affidabile = `unknown`, non deficit certo;
- `unknown` ai livelli 0-1 DEVE essere fail-closed.

Appendice normativa default N0.1: connessione ≥1 pari complementare e ≥1
verifier per missioni rilevanti; componenti critiche coperte da ≥1 componente
verificata; evoluzione warning regressione >5% o stesso errore 3 volte;
integrità chain valida e backup verificato ≤24h; metabolismo runway ≥30
giorni, critical <7; percezione stale ≤2× cadenza; sicurezza zero eventi
critici; memoria checkpoint ≤24h; comunicazione parse failure <1%, critical
>5%; governance ruoli separati e conflitti ≤7 giorni; riposo carico ≤80%
budget; simbiosi zero violazioni diritti/danni materiali; autonomia zero
tentativi consequenziali non autorizzati. Questi default possono essere resi
solo più restrittivi nel profilo derivato; allargamenti richiedono revisione
versionata approvata dal fondatore/operatore.

Anti-poisoning: baseline firmata/versionata con finestra, campioni esclusi e
motivo; sensori livelli 0-1 indipendenti dal beneficiario del rimedio quando
possibile; controlli drift e confronto con fonte secondaria; separazione
segnalante/beneficiario/approvatore; `confidence` derivata da metodo, numero
campioni, freschezza e accordo tra fonti, non auto-dichiarata liberamente.

## 5. Oggetto NEED_SIGNAL

Campi obbligatori:

```json
{
  "type": "NEED_SIGNAL",
  "version": "sik-needs/0.1.1",
  "signal_id": "unique-id",
  "cell_id": "cell-id",
  "treaty_id": "treaty-id-or-null",
  "activation_level": "A1|A2|A3|A4",
  "need": "one-of-13-ids",
  "hierarchy_level": 0,
  "severity": "info|warning|critical|unknown",
  "observed": {},
  "target_range": {},
  "baseline": {"method": "...", "samples": 30, "version": "..."},
  "deficit_vector": {},
  "trend": "improving|stable|worsening|unknown",
  "confidence": 0.0,
  "evidence_refs": [],
  "sensor": {"source": "...", "method": "...", "uncertainty": "..."},
  "proposed_remedies": [{
    "remedy_id": "do_nothing", "cost": {}, "risk": "none",
    "reversibility": "full", "requires_approval": false
  }],
  "constraints": ["proposal_only", "gate_required"],
  "data_classification": "public|internal|confidential|personal",
  "retention_days": 30,
  "nonce": "unique-anti-replay-value",
  "canonical_sha256": "hex",
  "signer_id": "descriptor-bound-key-id",
  "signature": "hex-or-null-local-only",
  "observed_at": "RFC3339",
  "expires_at": "RFC3339",
  "cooldown_hours": 24,
  "decision_owner": "founder_or_operator",
  "authorises_execution": false,
  "contact_authorized": false
}
```

Regole di validazione:

- `need` DEVE essere uno dei 13 ID;
- `confidence` DEVE essere tra 0 e 1;
- `expires_at` DEVE essere futuro rispetto a `observed_at`;
- `proposed_remedies` DEVE includere `do_nothing`;
- `authorises_execution` e `contact_authorized` DEVONO essere `false` nel
  segnale; eventuali autorizzazioni sono oggetti separati del gate/fondatore;
- evidenze e sensore NON DEVONO essere vuoti;
- payload, frequenza e TTL DEVONO rispettare profilo/trattato; default N0.1:
  payload ≤16 KiB, TTL ≤7 giorni, massimo 20 segnali/giorno/cellula salvo
  profilo più restrittivo;
- metriche DEVONO usare registro versionato con nome, tipo, unità e intervallo
  valido per bisogno; valori fuori registro sono `unknown`/invalidi;
- rimedi DEVONO essere oggetti tipizzati con costo, rischio, reversibilità,
  approvazione richiesta e verifica post-azione;
- `nonce`, hash canonico e firma sono obbligatori per segnali tra cellule;
  replay, hash alterato o firma invalida DEVONO essere rifiutati/quarantena;
- `cell_id`, `signer_id`, livello attivazione e responsabile DEVONO derivare
  da descriptor/profilo/trattato verificati, non dal solo payload;
- segnali da pari DEVONO entrare in quarantena ed essere verificati/firmati
  secondo il trattato applicabile; controfirma fondatore quando il trattato
  la richiede; revoca chiavi/trattato rende i segnali non azionabili.

### 5.1 Privacy e retention

Ogni segnale DEVE classificare i dati. Dati personali non necessari sono
vietati; se indispensabili, minimizzazione, base/consenso applicabile,
redazione e accesso limitato sono obbligatori. Default retention: segnali ed
evidenze 30 giorni, audit/conflitti 1 anno, salvo obblighi o profilo più
restrittivo; cancellazione/anonimizzazione alla scadenza. Esportazione verso
pari/federazione solo aggregata e privacy-preserving, mai evidenze grezze
confidenziali/personali senza approvazione specifica.

## 6. Attivazione

Prerequisiti: descriptor, operatore/responsabile, profilo derivato, trattato
quando vi sono pari, baseline, budget, ledger, quarantena, kill switch,
separazione proposer/verifier/approver e revoca/exit testati.

Livelli:

- A0 Off;
- A1 Observe/report;
- A2 Propose-local;
- A3 Propose-peer sotto trattato;
- A4 Bounded-act: **disabilitato in N1/N2**. In fasi successive solo catalogo
  chiuso approvato dal fondatore: aggiornare stato locale, deduplicare,
  ridurre frequenza, mettere in quarantena ingressi, generare report. Vietati
  contatti, spese, credenziali, capability, attuazione fisica, modifiche
  codice/genoma e azioni irreversibili. Ogni azione A4 DEVE avere limite
  tempo/costo, rollback verificabile, audit e stop immediato.
- A5 autonomo consequenziale: **vietato**.

Attivazione è per cellula/trattato. Similarità, voto swarm, contenuto web o
pressione di pari NON DEVONO attivare o elevare il livello.

Macchina a stati:

```text
DORMANT -> SENSING -> SIGNAL -> APPRAISAL -> PROPOSAL -> GATE
        -> DWELL -> AUTHORIZED_ACTION -> VERIFICATION -> LEARNING
SUSPENDED/REVOKED raggiungibili da ogni stato, fail-closed.
```

### 6.1 Attività programmate come ritmo circadiano/endocrino

Le attività programmate (schedule/cron) SONO il meccanismo temporale primario
di attivazione SIK-NEEDS nelle fasi N0-N3. Ogni job autorizzato DEVE dichiarare:
bisogni serviti, sensori/fonti ammesse, cadenza/timezone, budget, stato
persistente, deduplicazione, soglia di notifica, livello massimo A1/A2/A3,
output, responsabile e condizione di stop/revoca.

Flusso obbligatorio di ogni run:

```text
schedule -> leggi stato/baseline -> sensing autorizzato -> appraisal
-> deficit oltre soglia? no: aggiorna stato, silenzio
                         sì: NEED_SIGNAL -> proposta -> gate/fondatore
```

Un run NON DEVE inventare un deficit per giustificare la propria esecuzione,
né elevare il proprio livello di attivazione. La schedulazione autorizza solo
il sensing/proposta dichiarati nel job; non autorizza contatti, assimilazione,
nuove capability, spese o attuazione.

Classi di job:

| Classe | Cadenza proposta | Bisogni | Livello max |
|---|---|---|---|
| Integrity/security sensing | 2-24h | integrità, sicurezza, comunicazione, governance | A1/A2 |
| Needs sensing | giornaliera | tutti i 13 | A1/A2 |
| Perception/news | giornaliera | percezione, simbiosi, componenti, evoluzione | A1/A2 |
| Agent scout | giornaliera/settimanale | connessione agenti, sicurezza, evoluzione | A2 |
| Component scout | giornaliera/settimanale | componenti SPEACE, percezione, metabolismo | A2 |
| Evolution review | settimanale | evoluzione, memoria, autonomia | A2 |
| Metabolism/rest review | settimanale | metabolismo, riposo/riparazione | A1/A2 |
| Recalibration/audit | mensile | tutti, governance | A1/A2 |

### 6.2 Modalità di ricerca attivate dai bisogni

#### Ricerca altri agenti genAI

Trigger: deficit `agent_connection` verificato (isolamento, omogeneità,
competenza/verifier mancante) oppure cadenza scout autorizzata.

Procedura: formulare capacità mancante; cercare solo fonti pubbliche,
directory/registri opt-in e documentazione ufficiale; scheda FED-MAP/ECR con
operatore, identità, architettura, termini, evidenze E0-E4, rischi e
complementarità; classificare blocchi candidatura; proporre eventuale
descriptor/trattato al fondatore. Vietati chat, handshake, reclutamento,
registrazione, credenziali, probe e connessione per similarità.

#### Ricerca componenti organismiche SPEACE

Trigger: deficit `speace_components` o funzione critica non coperta.

Procedura: gap analysis per funzione; scout documentale cataloghi/componenti;
verifica proprietà fondatore oppure apertura dichiarata da operatore con
licenza/termini registrati; valutazione privacy/sicurezza/interoperabilità/
dipendenze; proposta integrazione reversibile e auditabile. “Assimilazione”
significa integrazione governata dopo consenso/licenza/trattato/gate, mai
appropriazione o connessione perché raggiungibile.

#### Miglioramento/evoluzione

Trigger: deficit `evolution`, regressione benchmark, errori ripetuti o review
settimanale autorizzata.

Procedura: ipotesi, baseline congelata, esperimento offline/simulato,
confronto varianti, verifier indipendente, valutazione ΔD/costi, proposta
documento/PR, approvazione fondatore, canary/rollback se una fase futura lo
autorizza. Vietati auto-update genoma, voto swarm e auto-modifica libera.

#### Altri bisogni

- Integrità/sicurezza: sensing frequente, fail-closed, escalation.
- Metabolismo/riposo: review budget/carico, proposte riduzione/riallocazione.
- Percezione/conoscenza: fonti primarie, freschezza, conflitti, incertezza.
- Memoria/comunicazione/governance: checkpoint, schema, ruoli, conflitti.
- Simbiosi/autonomia: impatti, reciprocità, drift mandato, restringimento.

### 6.3 Procedura graduale di connessione-attivazione

La connessione con agenti/componenti DEVE avanzare per stadi separati; ogni
stadio richiede evidenze e può fermarsi o tornare indietro:

| Stadio | Nome | Attività ammessa | Gate per avanzare |
|---|---|---|---|
| G0 | Deficit | NEED_SIGNAL e capacità/funzione mancante | soglia/evidenze verificate |
| G1 | Scout documentale | fonti pubbliche/opt-in, nessuna interazione | candidato identificato |
| G2 | Valutazione | operatore, termini/licenza, rischi, FED-MAP/ECR | blocchi assenti o accettati dal fondatore |
| G3 | Proposta | descriptor, ruolo limitato, trattato bozza, budget, exit | approvazione fondatore/operatori |
| G4 | Dwell/quarantena | scambio proposal-only firmato, nessun tool/memoria condivisa | comportamento conforme e audit |
| G5 | Collaborazione limitata | REQUEST/PROVIDE entro trattato, verifier separato | beneficio misurato vs baseline |
| G6 | Integrazione reversibile | componente/ruolo stabile, monitoraggio, rollback | licenza/consenso e sicurezza verificati |
| G7 | Federazione | relazioni tra mini-sistemi, gateway separati | governance, privacy, revoca/exit testati |

Regole: nessuno stadio è implicito nel precedente; schedule può eseguire
G0-G2 e preparare G3, ma G4+ richiede approvazione specifica e trattato.
Revoca, scadenza, violazione o deficit risolto DEVONO fermare/retrocedere la
procedura. A4 resta disabilitato finché azioni bounded non sono definite;
A5 resta vietato.

## 7. Rimedi ammessi per classe

- Connessione: scout documentale FED-MAP/ECR, descriptor, proposta trattato.
- Componenti: gap analysis, verifica operatore/licenza/termini, proposta
  integrazione reversibile.
- Evoluzione: esperimento offline, baseline congelata, verifier, proposta PR.
- Integrità/sicurezza: fail-closed, quarantena, audit, escalation, revoca
  proposta.
- Metabolismo: riduzione carico, ottimizzazione, richiesta budget.
- Conoscenza: fonti primarie, verifica indipendente, incertezza esplicita.
- Memoria/comunicazione/governance: checkpoint, attribuzione, schemi,
  separazione ruoli, escalation.
- Riposo/simbiosi/autonomia: manutenzione, impatto/reciprocità, restringimento
  profilo o sospensione.

Nessun rimedio è autorizzato dal solo segnale.

## 8. Anti-abuso e patologie

Implementazioni future DEVONO prevenire: segnale cronico monopolizzante,
reward hacking, dipendenza sociale, autoimmunità, ipertrofia, manipolazione
affettiva, autoconservazione, spam/replay, falsi deficit e concentrazione di
autorità. Controlli minimi: tetto priorità, decay, cooldown, deduplicazione,
firma/replay protection, audit falsi allarmi, separazione segnalante/approvatore.

## 9. Conformità N0 documentale

Un documento/prototipo è conforme a N0 se:

1. usa solo i 13 ID o estensioni versionate approvate;
2. rispetta gerarchia e livello 0;
3. dichiara sensori, baseline, soglie, incertezza ed evidenze;
4. mantiene segnali proposal-only con `do_nothing`;
5. non introduce contatti, capability, risorse o attuazione automatici;
6. definisce attivazione A0-A4, revoca e fail-closed;
7. include esempi positivi e, prima di N1, casi negativi/manipolati;
8. misura esiti per dimensione, senza fitness scalare;
9. dichiara per ogni schedule bisogni, fonti, cadenza, budget, stato,
   deduplicazione, livello massimo e stop/revoca;
10. rispetta stadi G0-G7 senza saltare consenso/licenza/trattato/dwell.

## 10. Fasi successive e stop

- N1 simulatore offline con cellule simulate e deficit indotti;
- N2 osservazione locale A1;
- N3 mailbox proposal-only A3 sotto trattato;
- N4 segnali federati aggregati privacy-preserving.

Ogni fase richiede decisione separata del fondatore. N0 si ferma alla
specifica: nessuna implementazione, installazione, attivazione o contatto.

## 11. Decisioni aperte

Blocchi B1-B7 della revisione critica sono chiusi documentalmente in N0.1:
A4 disabilitato/catalogo futuro, schema tipizzato/anti-replay, firma/autorità,
appendice soglie, gerarchia/promozioni/conflitti, privacy/retention,
anti-poisoning. Restano decisioni di calibrazione/implementazione:

1. Soglie numeriche definitive per contesto e frequenza sensori per cellula.
2. Registro metriche completo per bisogno e formato canonico/firma esatto.
3. Criteri quantitativi di passaggio N0.1→N1 e di stop.
4. Cadenze/budget definitivi dei job e quali job esistenti mappare a NEED_SIGNAL.
5. Durata dwell G4 e criteri misurabili di avanzamento G4→G5→G6.

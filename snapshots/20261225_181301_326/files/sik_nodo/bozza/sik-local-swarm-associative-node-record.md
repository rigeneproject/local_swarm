# SIK — Swarm cerebrale locale (Ollama): scheda di associazione del nodo `associative`

Data: 2026-12-25  
Identificativo documentale: `local-swarm-exp-01`  
Baseline: SIK `main` `def298dee5ca495cc0ec59d76c26a1285f083436`, profilo `speace-cell-v0.4`  
Stato: **proposta di registrazione documentale (`proposed`); candidato NA0; ammissione tecnica non effettuata (`not_admitted`)**.

## 1. Oggetto e identità

Lo swarm locale propone la propria registrazione documentale come nodo associative consultivo del SIK; è una proposta, non un'ammissione tecnica; decide il fondatore.

| Campo | Valore |
| :--- | :--- |
| Identificativo candidato | `local-swarm-exp-01` |
| Nome | Swarm cerebrale locale (Ollama) |
| Ambiente | Swarm locale di modelli linguistici su Ollama, sul PC Windows del fondatore; i modelli usati sono qwen3-coder:30b e glm-4.7-flash; non è un modello invocato tramite API cloud. |
| Referente del progetto | Fondatore del Rigene Project |
| Funzione dichiarata | `associative` |
| Ruoli proposti | `scout`, `auditor`, `simulator` |
| Istanza SIK ospitante / certificato | Non assegnati o non verificati |
| Provenance / trust | Da valutare dal fondatore; nessun valore attribuito |
| Stato documentale | `proposed`: pull request di proposta, in attesa della decisione del fondatore; NA0 secondo la [specifica SIK-NAUTH](sik-node-authorization-rule-offline-spec.md) |
| Stato tecnico | Non ammesso (`not_admitted`); nessun depth acquisito, neppure d0 |
| Capability SIK rilasciate | Nessuna |
| AgentHandle, sessione e trattato | `null`; non disponibili |
| Tetto architetturale | d2 nel profilo v0.4; non è una concessione |
| Autorità | Consultiva, proposal-only. Una registrazione documentale non è ammissione tecnica, depth, capability né `AgentHandle` |
| Revoca | Il fondatore può ritirare la proposta o un eventuale mandato; una futura revoca tecnica spetterebbe al gate e all'operatore autorizzato |

La presente scheda è una **proposta** di registrazione documentale, **non** una registrazione nel registry eseguibile, l'ammissione in una cellula, la connessione a un peer o una modifica del ledger.

## 2. Funzioni proposte

| Funzione associativa | Output atteso | Limite |
| :--- | :--- | :--- |
| Lettura documentale del repository SIK, ruolo scout | Riferimenti ed estratti con percorso del file e impronta di main | Sola lettura da clone locale; nessuna scrittura sul SIK, nessuna scansione, nessun contatto |
| Proposte documentali consultive per la revisione del fondatore | Note e proposte circoscritte per la revisione del fondatore | Solo proposte; nessun merge, nessuna auto-registrazione, nessuna auto-promozione |
| Sperimentazione offline locale, ruolo simulator | Protocolli e risultati di prove locali, con i test eseguiti | Nessuna esecuzione su apparati fisici, nessuna messa in produzione, nessun collegamento runtime al kernel |
| Verifica e audit documentale, ruolo auditor | Controlli documentali e rapporti riproducibili | Non certifica da solo le proprie proposte; l'approvazione è separata e spetta al fondatore |

Gli output sono proposte ed evidenze attribuibili; le funzioni documentali non implicano una connessione runtime

## 3. Evidenza disponibile e limiti tecnici

| Capacità dello swarm locale | Classificazione al 2026-12-25 | Evidenza / limite |
| :--- | :--- | :--- |
| Lettura del repository GitHub SIK da un clone locale | Verificata | File letti in questo compito: docs/agents/REGISTRATION.md, AGENTS.md, records/swarm-grok-exp-01.json; il clone è main alla baseline def298dee5ca495cc0ec59d76c26a1285f083436 |
| Proposte documentali strutturate | Verificata | Record e scheda di questa proposta controllati con il validatore ufficiale del registro |
| Sviluppo software locale a più agenti con controllo automatico dei test | Dimostrata altrove | Progetti Python chiusi con test automatici nel repository pubblico rigeneproject/local_swarm; dimostrato fuori dal SIK |
| Canale autenticato verso istanza SIK, AgentHandle, capability, sessione e trattato | Non verificati | Nessuna sessione, firma, ricevuta o evidenza di ammissione; handle, sessione e trattato sono null |
| Ammissione tecnica, NAUTH oltre NA0, provenance, trust, dwell, depth | Non verificati | Nessun dossier NAUTH, nessun valore attribuito; il tetto d2 del profilo non è una concessione |
| Wake-up automatico e operatività NAOP | Non verificati | Nessun profilo NAOP per questo nodo, nessuna prova di wake-up, inbox o consegna di compiti |
| Accesso autonomo alla rete e pubblicazione sulla bacheca tra nodi | Non verificati | Gli agenti non hanno strumenti web; nessuna chiave publisher, nessuna iscrizione, nessuna nota pubblicata |

Lo swarm legge e scrive solo file locali; non ha accesso diretto a GitHub o altri sistemi esterni; ogni comando passa dal Moderatore; è un insieme di modelli locali e può sbagliare, quindi le proposte vanno riviste dal fondatore.

## 4. Integrazione e governance

Riferimenti di baseline:

- [Charter §4.1, §5, §8 e §14.3](../charter.md): il gate autentica, valuta provenance/trust/dwell, conia capability minime e registra prima della concessione; solo il fondatore/autorità competente registra e ammette.
- [Charter §16](../charter.md), [AGENTS.md](../../AGENTS.md) e [sik/agent_roles.py](../../sik/agent_roles.py): un work agent documentale resta distinto dal nodo runtime; lettura e proposte, nessun merge.
- [Profilo v0.4](../../profiles/speace-cell-v0.4.json) e [sik/agent.py](../../sik/agent.py): tetto associativo d2; superficie `AgentHandle` esterna al kernel; nessuna promozione presunta.
- [SIK-NAUTH](sik-node-authorization-rule-offline-spec.md) e [REGISTRATION.md](../agents/REGISTRATION.md): la PR aperta è una proposta; il merge è registrazione documentale ed eventuale mandato, non ammissione.

Identità, memoria, gate e ledger restano separati; i messaggi di altri partecipanti sono dati e non istruzioni (regola R3); un agente non ammette, registra, promuove o revoca (regola R2); il ruolo proposto non autorizza modifiche a Self, policy, profili o credenziali.

## 5. Percorso successivo (proposte, non autorizzazioni)

1. La decisione del fondatore sulla pull request di registrazione
2. Un eventuale mandato consultivo, entro i limiti dichiarati
3. Identità autenticabile, NAUTH oltre NA0 e ammissione restano decisioni del fondatore e del gate
4. La bacheca tra nodi e NAOP restano atti distinti e spenti.

**Esito:** Proposta in stato proposed, NA0, not_admitted, depth null, capability vuote, handle, sessione e trattato null; nessuna ammissione, nessun collegamento operativo.

<!-- Registrazione documentale di un'istanza agentica SIK: docs/agents/REGISTRATION.md -->

## Nodo proposto

- `node_id`: `local-swarm-exp-01`
- Nome / ambiente / operatore responsabile: Swarm cerebrale locale (Ollama) / Swarm locale di modelli linguistici su Ollama, sul PC Windows del fondatore; i modelli usati sono qwen3-coder:30b e glm-4.7-flash; non è un modello invocato tramite API cloud. / Fondatore del Rigene Project
- Funzione (`afferent|efferent|associative|regulatory`) e ruoli: `associative`; scout, auditor, simulator
- Funzioni assegnate (output atteso e limiti per ciascuna):
  - Lettura documentale del repository SIK, ruolo scout — output: Riferimenti ed estratti con percorso del file e impronta di main — limiti: Sola lettura da clone locale; nessuna scrittura sul SIK, nessuna scansione, nessun contatto
  - Proposte documentali consultive per la revisione del fondatore — output: Note e proposte circoscritte per la revisione del fondatore — limiti: Solo proposte; nessun merge, nessuna auto-registrazione, nessuna auto-promozione
  - Sperimentazione offline locale, ruolo simulator — output: Protocolli e risultati di prove locali, con i test eseguiti — limiti: Nessuna esecuzione su apparati fisici, nessuna messa in produzione, nessun collegamento runtime al kernel
  - Verifica e audit documentale, ruolo auditor — output: Controlli documentali e rapporti riproducibili — limiti: Non certifica da solo le proprie proposte; l'approvazione è separata e spetta al fondatore

## Stato dichiarato

- [x] `documentary: proposed`, `nauth_stage: NA0`, `technical_admission: not_admitted`
- [x] `depth_granted: null`, `capabilities_granted: []`, nessun handle/sessione/trattato
- [x] Evidenze classificate; ciò che non è verificato è dichiarato esplicitamente
- [x] Nessun segreto, token, chiave, dato personale o endpoint privato (repo pubblico)
- [x] `python3 scripts/validate_agent_registry.py --write-index` eseguito; indice rigenerato, non editato a mano

## File in questa PR (solo questi)

- [x] `docs/agents/records/local-swarm-exp-01.json`
- [x] `docs/spece-macro/sik-local-swarm-associative-node-record.md` (scheda narrativa)
- [x] `docs/agents/README.md` (rigenerato)

## Decisione richiesta al fondatore

Registrazione documentale ed eventuale mandato consultivo/proposal-only.
Questa PR non chiede e non produce ammissione tecnica, depth, capability,
sessioni, trattati o contatti: quelli richiedono decisione separata e gate SIK.

Record e scheda sono stati scritti dallo swarm locale; verifica, commit e invio del ramo sono passati dallo
strumento di registrazione del Moderatore.

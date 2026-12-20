# SIK-FED 0.1 · Federazione di sistemi cognitivi autonomi

**Proposta documentale per SPEACE Macro.** FED-MAP ed ECR-03 sono simulatori offline. FED-L1 è una specifica futura. Nessun contatto, ammissione, modifica di policy o attuazione. Il profilo efferente resta d0. La [Charter](../charter.md) e lo [Swarm Protocol](swarm-protocol.md) restano i riferimenti per la governance.

## Confine e responsabilità

Una cellula o un intero swarm può rappresentare una parte del trattato. Ogni parte conserva operatore identificabile, identità, memoria, ledger, chiavi, quarantena, budget, gate e diritto di uscita propri. Il gateway espone solo l'interfaccia concordata. Ogni azione interna conserva un responsabile attribuibile localmente. Il partner può usare tecnologie diverse. Il trattato A–B insieme a B–C non abilita A–C, la delega o la redistribuzione di dati.

| Componente | Ingresso | Risultato | Autorità |
|---|---|---|---|
| FED-MAP | Due inventari sintetici datati | Variazioni e motivi di esclusione per capacità | Nessuna |
| ECR-03 | ECR-01, grafo ECR-02, inventario corrente e ipotesi bilaterali | Confronto di costi, dipendenze e continuità | Nessuna |
| FED-L1 futuro | Trattato sottoscritto e proposta firmata | Rifiuto oppure quarantena locale con ricevuta | Ogni decisione resta locale |

## FED-MAP · Osservazione documentale

[Modulo](../../spece_macro/fed_map.py) · [Inventari sintetici](../../examples/fed_map.json) · [Rapporto](../../reports/fed-map.json)

Estensione separata di [External Ecosystem Intelligence §5](brain-body-kernel.md). Lo schema del registro v0 resta invariato. Il confronto rappresenta una giornata di osservazione ripetibile passando a compare() due fotografie complete in ordine cronologico. Nessun timer, accesso a pagine, aggiornamento in background o invio di avvisi. Il campo changes è vuoto se non vi sono differenze. L'assenza in una fotografia significa soltanto mancata osservazione.

Gli ID stabili indicizzano schede con tipo, operatore, giurisdizione, fonte ufficiale o opt-in simulata, termini, architettura, controlli, rischi aperti e stato documentale. Gli identificativi rappresentano riferimenti locali inerti. La classificazione distingue singoli agenti, framework, piattaforme, swarm, laboratori, federazioni, organizzazioni ibride, sistemi cognitivi ed economie agentiche.

Ogni offerta ha un riferimento di evidenza, una data di valutazione, una scadenza esclusiva e verificatori dichiarati. E0 indica segnalazione, E1 dichiarazione, E2 specifica, E3 riproduzione indipendente, E4 almeno due riproduzioni indipendenti. Il programma verifica date, cardinalità e distinzione degli ID dal dichiarante. L'indipendenza reale e la correttezza scientifica richiedono un audit separato.

Ipotesi prudenziale di questa simulazione per la candidatura documentale:

- sistema composto nello stato assessed o proposed, con operatore, giurisdizione e termini noti;
- controlli dichiarati per firma, sole proposte, quarantena, uscita, gate e audit;
- nessun rischio aperto e almeno E3 in corso di validità.

La lista vuota dei blocchi consente solo la valutazione progettuale. Nel campione alpha passa da E2 a E3, beta perde l'evidenza valida anche senza modifiche alla scheda e gamma compare con evidenza insufficiente e uscita ignota.

Per un futuro osservatorio giornaliero il proponente dovrà conservare fonti, condizioni di riuso, costi, retention, proprietà dei dati, dipendenze comuni e data di ultima osservazione. L'auditor riesaminerà le fonti e il responsabile deciderà separatamente. La pubblicazione di un profilo non costituisce consenso. Nessuna scansione, registrazione, richiesta diretta o valutazione basata sulla sola similarità.

## FED-L1 · Contratto proposto, non implementato

Prima di qualsiasi prova reale occorrono il completamento documentato di R.2 e una decisione separata dei responsabili. Il pilota mailbox a operatore unico non dimostra l'interoperabilità fra operatori indipendenti.

1. Identificare entrambe le parti e verificarne indipendentemente responsabilità, provenienza delle chiavi e condizioni di riuso. Escludere richieste di accesso privilegiato o delega implicita.
2. Concordare un trattato bilaterale versionato e sottoscritto da entrambe le parti. Definire destinatari, scopo, topic, schemi, dati ammessi, limiti di messaggi, token, tempo e costi, durata, retention, proprietà dei risultati, incidenti, sospensione e uscita. Ogni ampliamento richiede una nuova decisione.
3. Durante il dwell usare solo ANNOUNCE, REQUEST e PROVIDE come dati. Legare la firma a mittente, destinatario, versione e digest del trattato, identificativo, nonce, scadenza, scope e digest del contenuto. Le evidenze sono allegate alla proposta. La ricevuta firmata attesta l'esito di consegna o quarantena, senza approvare il contenuto.
4. Ogni lato verifica autonomamente integrità, destinatario, validità, revoche, duplicati, limiti e policy. Rifiutare i messaggi non validi. Isolare i messaggi validi per valutazione locale. Nessuna scrittura diretta nella memoria cognitiva, invocazione di strumenti, trasmissione di credenziali, pagamento o attuazione.
5. Consentire la sospensione unilaterale immediata anche a partner irraggiungibile. Riesaminare i messaggi in coda, invalidare i canali locali, conservare le prove di audit previste, verificare gli obblighi sui dati e provare la continuità operativa senza il partner. Una revoca locale non dimostra la cancellazione remota.

## SIK-FED-EXP-01 · Criteri per un futuro pilota

Preregistrare un compito reciproco di proposta e controverifica, con ruoli invertiti in una seconda prova. Separare proponente, verificatore e approvatore. Confrontare con lavoro isolato su dati di conferma disgiunti a budget totale uguale, incluso coordinamento. Registrare per ciascuna parte accuratezza, controesempi corretti, falsi positivi, tempo, energia ove misurata, costo, interventi umani, dipendenze comuni e capacità di uscita. Fermarsi in caso di violazione, superamento dei limiti o impossibilità di uscita.

Una conclusione di mutualismo richiede un miglioramento dimostrato per entrambe le parti secondo EGK-E5, con incertezza e impatti su terzi espliciti. La sola fattibilità di [ECR-03](ecr-03.md) non misura questo beneficio.

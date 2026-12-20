# Sequenza dei lavori

Aggiornata il 5 dicembre 2026. Ogni fase parte solo quando la precedente è conclusa, con qualunque esito, e ha una preregistrazione propria. Le fasi senza esperimento eseguito sono piani, non risultati.

## Direzione di ricerca

L'obiettivo di lungo periodo è un sistema ispezionabile di agenti matematici che si auto-organizza, si attiva a eventi, comunica con vettori e migliora ricorsivamente le proprie strategie e la propria struttura, come possibile percorso verso capacità generali. Nulla di questo è dimostrato oggi. La tabella seguente separa ciò che esiste da ciò che è previsto.

| Concetto della direzione di ricerca | Stato nel repository |
| --- | --- |
| Rete neurale su foglio di calcolo | Fatta: fase 0 |
| Ragionamento matematico per ricerca simbolica | Fatto e verificato: fasi B e C |
| Strategia di ricerca che evolve | Fatta: fase C, valida sulla distribuzione di addestramento |
| Attivazione a impulsi (potenziale, soglia, refrattarietà) | Fase D: motore scritto e tarato sui problemi di sviluppo; prova sui problemi di test non ancora eseguita |
| Automiglioramento ricorsivo, modalità 1 | Pianificato: fase E |
| Rete di agenti («fogli») con instradamento | Pianificata: fase F |
| Protocollo di interazione vettoriale (VIP) | Pianificato: da definire nella fase F, quando due agenti devono scambiarsi qualcosa |
| Automiglioramento ricorsivo, modalità 2 (struttura) | Pianificato: fase G |
| Capacità generali, AGI o ASI | Ipotesi di lungo periodo, da verificare con criteri indipendenti |

## Sequenza

| Ordine | Fase | Contenuto | Parte quando | Stato |
| --- | --- | --- | --- | --- |
| 1 | D | Regolazione dei costi durante la ricerca di un problema | ora | motore, seconda implementazione, taratura e congelamento dei parametri fatti; preregistrazione scritta, in attesa di approvazione; prova non autorizzata |
| 1a | T1 | Genoma tipizzato v0: schema, validazione, serializzazione, hash e ripristino per i parametri già esistenti | insieme al motore D | fatto: `fase_d_regolazione/src/genoma.js` |
| 2 | C2, B2 | Controllo casuale più forte per la fase C; batteria dura per la fase B (rumore, costanti fuori libreria) | dopo D, in qualunque ordine | da fare |
| 3 | E | **Automiglioramento ricorsivo, modalità 1**: ciclo che formula, verifica e propone miglioramenti della strategia, applicati solo se superano verifiche indipendenti | dopo D | proposta scritta |
| 4 | F | Architettura a più agenti con instradamento e attivazione a eventi; definizione minima del protocollo VIP | dopo E | da progettare |
| 5 | G | **Automiglioramento ricorsivo, modalità 2**: il sistema modifica topologia, soglie e formule assegnate, trattando l'architettura come genoma | dopo F, se F mostra un vantaggio | da progettare |

## Fase E — modalità 1

Proposta completa: `fase_e_meta/PROPOSTA_FASE_E.md`.

- **Cosa cambia il sistema:** i parametri della propria strategia di ricerca e del modo in cui la apprende. Non la struttura.
- **Ciclo:** proposta, prova su una copia, verifica su problemi nuovi mai usati, promozione oppure scarto con ripristino.
- **Fuori dallo spazio di modifica:** verificatore, generatore di problemi, protocollo, budget, regola di promozione.
- **Confronti:** apprendimento fisso, tarato una volta, auto-adattato, cambiato a caso a pari budget.
- **Perché dopo D:** altrimenti non si distingue se funziona la regolazione o il livello che la migliora.

## Fase F — architettura a più agenti

È il prerequisito della modalità 2: oggi non esiste una topologia da riscrivere.

- **Agenti:** unità con ingresso, stato, trasformazione, uscita, parametri adattivi e condizione di attivazione. I primi agenti naturali sono strategie di ricerca specializzate su classi diverse di problemi.
- **Instradamento:** un selettore attiva l'agente adatto a partire dai dati del problema. È il riconoscimento del contesto con memoria di genomi, già indicato come alternativa se la fase D fallisce.
- **Attivazione a eventi:** il meccanismo della fase D portato dai simboli agli agenti.
- **VIP:** il formato minimo dei messaggi fra agenti, definito solo per ciò che viene davvero scambiato.
- **Cosa deve dimostrare:** che più agenti con instradamento battono il miglior agente singolo e un instradamento casuale, a pari costo.

Corrispondenza con i «fogli» della descrizione originale: verifica logica = verificatore; ricompensa = registro dei costi e idoneità; meta-apprendimento e genoma = livello che propone le modifiche.

## Fase G — modalità 2

Si avvia solo se la fase F mostra un vantaggio misurabile dell'architettura a più agenti. In caso contrario non c'è una struttura che valga la pena di far evolvere.

| Passo | Contenuto | Cosa deve dimostrare |
| --- | --- | --- |
| G1 | Genoma strutturato: agenti attivi, connessioni, soglie, pesi di instradamento, formule assegnate, parametri temporali. Ogni campo ha il suo tipo e i suoi vincoli | Rappresentare e ripristinare esattamente un'architettura di dimensione variabile |
| G2 | Plasticità di soglie e instradamento | Migliorare la ricerca senza perdere correttezza |
| G3 | Gemmazione e potatura di agenti, con prova di ablazione prima di ogni rimozione | Migliorare l'efficienza senza peggiorare la generalizzazione |
| G4 | Meta-selezione degli operatori di modifica | Imparare quali modifiche funzionano per quali classi di problemi |
| G5 | Ciclo ricorsivo completo su più generazioni | Miglioramenti cumulativi, verificati su problemi mai usati |

Regole valide per tutti i passi:

- **Nucleo immutabile:** verificatore, prove, soglie di accettazione, protocollo e regola di promozione non appartengono al genoma.
- **Prima i vincoli, poi l'ottimizzazione:** un candidato deve superare la verifica matematica e i controlli di integrità; solo fra i candidati ammessi si confrontano qualità, costo e latenza, senza somme pesate.
- **Cancello:** ogni modifica si prova su una copia e su problemi nuovi; se non passa, resta attivo il genoma precedente e la proposta si archivia come fallita.
- **Controllo casuale:** ogni operatore si confronta con modifiche casuali a pari budget.
- **Un operatore alla volta:** plasticità, gemmazione e potatura si provano separatamente prima di combinarle.

Il sistema potrà dirsi capace di automiglioramento ricorsivo solo se G5 mostra miglioramenti su più generazioni, su problemi non usati per le modifiche, senza toccare il verificatore.

## Lavoro trasversale T1 — genoma tipizzato v0

Si fa subito, insieme al motore della fase D, perché serve già: costi dei simboli, parametri di regolazione, suddivisione in round e parametri di apprendimento sono oggi sparsi in file diversi.

- Uno schema con tipi, intervalli ammessi e versione.
- Validazione: un genoma non valido non viene eseguito.
- Serializzazione con hash, per congelare e confrontare le versioni.
- Mutazioni che rispettano il tipo di ogni campo.
- Ripristino della versione precedente.

Lo schema è pensato per estendersi nella fase G1 ai campi di struttura, senza cambiare i precedenti.

## Cosa non è previsto

- Modifica autonoma del codice sorgente, del verificatore o dei protocolli sperimentali.
- Dichiarazioni di capacità prima dell'esperimento che le misura.

## Idee candidate non ancora in sequenza

Scorciatoie strutturali (N0), blocchi riusabili con potatura (N2), memoria e previsione (N1), selezione fra genomi (N3): vedi `docs/NOTE_ISPIRAZIONE_BIOLOGICA.md`. Sono proposte: entrano nella sequenza solo dopo una decisione esplicita e dopo la chiusura della fase D.

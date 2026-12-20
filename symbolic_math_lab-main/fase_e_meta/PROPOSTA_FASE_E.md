# Fase E — Meta-adattamento della strategia di apprendimento

Proposta, 5 dicembre 2026. Non è una specifica né una preregistrazione. Nessun codice esiste e nulla è stato eseguito.

## Decisione

Sì, ma non ora e non nella forma di «automiglioramento ricorsivo» generale.

- **Quando:** dopo la conclusione della Fase D. Introdurlo prima confonderebbe due ipotesi: se la regolazione per problema funziona, e se un livello superiore riesce a migliorarla.
- **Cosa:** due soli livelli di adattamento sopra il motore di ricerca, con un livello superiore fisso.
- **Come si chiama:** meta-adattamento della strategia di apprendimento. Il nome «automiglioramento ricorsivo» promette più di quanto il meccanismo faccia.

## Cosa esiste già

La Fase C contiene un ciclo proponi, valuta, seleziona sui 13 costi: è già ottimizzazione iterativa della strategia di ricerca. La novità reale di questa proposta è un livello in più: adattare il modo in cui le proposte vengono generate e valutate.

Il punto debole misurato della Fase C è il costo dell'apprendimento: circa 140 milioni di formule per corsa, con pareggio dopo circa 5.700 problemi. La domanda utile per il livello superiore è quindi precisa: **il sistema può imparare a imparare spendendo meno?**

## Livelli

| Livello | Cosa adatta | Stato |
| --- | --- | --- |
| 0 · Ricerca | cerca formule con una strategia θ: i 13 costi, più i parametri di regolazione se la Fase D ha esito positivo | esiste |
| 1 · Apprendimento | adatta θ sui problemi di addestramento, con parametri φ | esiste nella Fase C, con φ fisso |
| 2 · Meta-adattamento | adatta φ durante l'apprendimento | da costruire |
| Ψ · Livello fisso | verificatore, generatore di problemi, protocollo, budget, regola di promozione | non modificabile dal sistema |

φ comprende: probabilità di mutazione, numero di figli per generazione, numero di problemi di addestramento usati per valutare un genoma, budget di formule per problema in addestramento.

È la struttura dei documenti del laboratorio-cervello: la regola Λ che cambia genoma ed epigenoma può cambiare, il criterio Ψ resta fisso e sta fuori.

## Meccanismo proposto per il livello 2

Auto-adattamento: φ viene aggiunto al vettore ereditato. Ogni figlio riceve una copia mutata sia di θ sia di φ, e usa il proprio φ per generare i figli successivi. Le strategie di apprendimento che producono genomi migliori si propagano insieme a quei genomi.

È il modo più semplice di trattare la strategia come un vettore manipolabile, ed è una tecnica nota delle strategie evolutive: qui la novità sarebbe la misura, non il meccanismo.

## Cancello di promozione

Un genoma candidato sostituisce quello in carica solo se, su un lotto di problemi nuovi mai usati prima, recupera almeno altrettanti problemi e in più o recupera di più o costa meno. Altrimenti si scarta.

- Ogni lotto di convalida si usa una volta sola. Il generatore produce problemi nuovi a volontà, quindi non serve riusare un insieme: è la difesa contro l'adattamento al verificatore.
- Il costo dei lotti di convalida entra nel costo di apprendimento.
- Il sistema non può cambiare la regola del cancello né il verificatore.
- Ogni proposta, promossa o scartata, resta in un archivio.

## Esperimento

Budget totale di apprendimento uguale per tutti i bracci, in formule valutate, convalida compresa. Valore da fissare; un quarto di quello della Fase C metterebbe al centro l'efficienza.

| Braccio | Sistema |
| --- | --- |
| A | genoma iniziale, nessun apprendimento |
| M0 | apprendimento della Fase C, φ fisso |
| M1 | φ scelto una volta fra sei configurazioni dichiarate, con il costo della scelta contato |
| M2 | φ auto-adattato |
| M3 | φ cambiato a caso con la stessa frequenza, a pari budget |

| Ipotesi | Confronto | Cosa mostrerebbe |
| --- | --- | --- |
| H1 | M2 contro M0 | adattare φ serve |
| H2 | M2 contro M3 | serve l'adattamento, non il semplice cambiamento |
| H3 | M2 contro M1 | la ricorsione aggiunge qualcosa a una taratura fatta una volta |

H3 è il confronto discriminante. Esito primario: recuperi funzionali in-domain sulla prova IID a pari budget totale. Secondari: prova alterata, curva di apprendimento, pareggio.

## Previsioni

1. M1 batte M0 con margine: valutare i genomi su meno problemi e con meno budget riduce molto il costo.
2. M2 è vicino a M1. La maggior parte del guadagno viene dalla taratura fatta una volta.
3. M2 contro M3: incerto.

Se le previsioni 1 e 2 si avverano, il risultato dirà che su questo problema conviene tarare l'apprendimento una volta, e che la ricorsione non paga.

## Perché non un terzo livello

A ogni livello le osservazioni disponibili diminuiscono di circa un ordine di grandezza. Una corsa di apprendimento valuta un centinaio di genomi; il livello 2 osserva una decina di cambi di φ; un livello 3 osserverebbe due o tre cambi della regola che cambia φ. Con così pochi dati un effetto non si distingue dal caso.

Il terzo livello si considera solo se H3 è confermata.

## Cosa non si adotta

| Proposta | Motivo |
| --- | --- |
| Riscrittura della topologia, gemmazione e potatura di fogli | Non esiste ancora una topologia di agenti: non c'è nulla da riscrivere né un test per misurarne l'effetto |
| Plasticità hebbiana dei pesi di instradamento | Non esiste un instradamento; va prima dimostrato che un instradamento serve |
| Ricompensa che premia la scarsità degli impulsi | Premia l'attività ridotta, non la correttezza. Il costo è già misurato in formule valutate |
| Cancello basato su identità algebriche invarianti | Dice che il sistema non si è rotto, non che è migliorato. Il cancello deve misurare problemi nuovi |
| Obiettivo come somma pesata di recupero, costo ed errore | Una media può nascondere un peggioramento. Si usano vincoli dichiarati prima |
| Modifica del proprio codice, del verificatore o del protocollo | Fuori dallo spazio di adattamento, senza eccezioni |
| Stato del sistema ridotto a sei indicatori aggregati | Troppo poca informazione per guidare un vettore di 13 o più parametri in pochi cicli |

Un principio delle proposte esaminate si adotta per intero: il sistema può proporre qualunque modifica dentro il proprio spazio di ricerca, ma non può certificarla da solo.

## Prerequisiti

1. Fase D conclusa, con qualunque esito.
2. Motore con chiavi esatte per i doppioni e confronto permanente con l'implementazione Python.
3. Specifica matematica del livello 2 con test unitari, come per la Fase D.
4. Preregistrazione propria.

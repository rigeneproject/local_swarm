# D-01 – Quando serve una memoria lenta della fame?

Data: 22/12/2026. Destinatario: Architetto, chat diretta in sola lettura, un turno.

## Domanda inviata

Brainstorming breve, un solo turno: non leggere file, non scrivere codice, rispondi solo a parole. Contesto: un organismo simulato cerca cibo in un mondo 2D quadrato. Il gene FAME lo spinge a muoversi; una marca epigenetica lenta (60 secondi) rende FAME più attivo dopo una fame lunga. Fatto misurato su 100 vite: la marca variabile non batte una marca fissa al suo valore medio (7,4 pasti contro 8,2), e una marca fissa al massimo vince (11,0). Motivo probabile: muoversi costa poco e il cibo è distribuito a caso in modo uniforme, quindi muoversi di più conviene sempre. Domanda: proponi al massimo 3 modifiche dell'AMBIENTE o dei COSTI, non dei geni, in cui una memoria lenta della fame batta ogni valore fisso. Per ciascuna scrivi: la modifica in una frase, perché una memoria lenta serve e una reazione immediata non basta, e una previsione misurabile che potrebbe smentirla. Massimo 200 parole.

## Risposta (qwen3-coder:30b, 32 s di cui 17 di caricamento, 326 token), in sintesi

1. Cibo raro e concentrato in zone: la memoria farebbe ricordare le zone. Previsione: più sopravvivenza dove il cibo è poco denso.
2. Costo del movimento crescente (stanchezza). Previsione: meno pasti al crescere del costo.
3. Cambiamenti periodici, cibo temporaneo. Previsione: ricerca più efficiente quando il cibo è temporaneo.

## Valutazione

- Idea 1 scartata: la marca registra la fame, non le posizioni. Un luogo si potrà ricordare solo con un'area di memoria (L4).
- Idea 2 utile a metà: un movimento più costoso toglie il vantaggio di muoversi sempre al massimo, ma da solo non premia una memoria.
- Idea 3 utile: con periodi di abbondanza e carestia più lunghi della marca (60 s) la fame passata informa sul presente.
- Nessuna previsione confronta la memoria con i valori fissi, come chiesto: le previsioni di DB-06 le scrive Claude.
- Decisione: DB-05 unisce le idee 2 e 3.

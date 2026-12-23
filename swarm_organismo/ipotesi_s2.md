# S2: ipotesi fissate prima della prova (23 dicembre 2026)

Fenotipo di partenza: rapido `qwen3:4b` con 500 token di ragionamento, poi esperto `qwen2.5-coder:14b`, un tentativo ciascuno,
nessun esempio, riflesso acceso.

- **H1**: dopo un ciclo di esperienza e sonno, il fenotipo in vigore risolve piu' compiti di prova di quello di partenza
  (48 compiti x 3 ripetizioni, confronto a coppie per compito, p a una coda < 0,05), **oppure** ne risolve almeno
  altrettanti con almeno il 10% di energia netta in meno.
- **H2**: ripetendo compiti di esperienza gia' risolti, il riflesso li risolve senza accendere modelli.
- La prova finale si guarda solo per il fenotipo di partenza e per quello finale, mai per scegliere le modifiche.
- Soglie del sonno in `genoma/genoma.json`: 3 ripetizioni delle 32 sentinelle; +6 punti con p <= 0,10, oppure nessuna
  perdita con almeno il 10% di energia in meno. Il sonno prova fino a 7 modifiche: qualche promozione puo' essere un caso,
  percio' decide la prova.

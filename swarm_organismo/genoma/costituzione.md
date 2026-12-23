# Costituzione dell'organismo

Regole invarianti. I modelli non hanno strumenti: ricevono testo e restituiscono testo. Nessun processo dell'organismo
scrive in `genoma/`, tranne il consolidamento, che puo' solo aggiungere abilita' verificate in `genoma/abilita/`.

1. I pesi base non si modificano. Si aggiungono solo adattatori LoRA, separati e disattivabili.
2. Il giudice e' il verificatore (test nascosti), mai un modello.
3. Il codice scritto dai modelli gira solo nel verificatore: moduli ammessi, nessun file, nessuna rete, tempo e memoria limitati.
4. Una modifica entra in vigore solo se supera le sentinelle; la versione precedente resta e si puo' ripristinare.
5. Sentinelle e prova finale non entrano mai nella memoria, negli esempi o nei dati di addestramento.
6. L'organismo cede il passo: se Ollama ha un modello in memoria (swarm principale al lavoro) aspetta.
7. Tutto resta su questo PC: i server ascoltano solo su 127.0.0.1.
8. Le soglie si fissano prima della prova e non si abbassano dopo aver visto i risultati.

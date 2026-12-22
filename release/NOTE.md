Prima release dell'interfaccia browser dello swarm cerebrale, avviabile su Windows, Linux e macOS.

**Servono** Python 3.10 o più recente, [Ollama](https://ollama.com/download) e i modelli `qwen3-coder:30b` e `glm-4.7-flash` (circa 19 GB ciascuno). PC di sviluppo: 32 GB di RAM e GPU NVIDIA da 12 GB.

1. Scarica `swarm-cerebrale-0.1.0.zip` ed estrailo.
2. Esegui `ollama pull qwen3-coder:30b` e `ollama pull glm-4.7-flash`.
3. Windows: doppio clic su `avvia.bat`. Linux e macOS: `sh avvia.sh` nel terminale.

Con un PC meno potente si possono scegliere altri modelli: `--modelli NOME`. La guida completa è in `LEGGIMI.md`, dentro lo zip.

**Limiti.** Installazione e interfaccia sono provate in automatico sui tre sistemi con un servizio finto al posto dei modelli; l'uso reale con i modelli è avvenuto solo su Windows 11 con GPU NVIDIA. Gli agenti eseguono codice sul tuo PC con i permessi del tuo utente: leggi i comandi prima di approvarli.

*English: first release of the browser UI (in Italian) for the local Ollama swarm. Needs Python 3.10+, Ollama and the two models above. Start with `avvia.bat` on Windows or `sh avvia.sh` on Linux and macOS.*

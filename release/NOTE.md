Lo swarm cerebrale ora si può usare anche con Docker: gli agenti lavorano in un contenitore e del tuo PC vedono solo la cartella `dati/`.

**Con Docker.** Installa [Ollama](https://ollama.com/download) sul PC e scarica i modelli `qwen3-coder:30b` e `glm-4.7-flash` (circa 19 GB ciascuno). Scarica `compose.yml` in una cartella nuova e lì esegui:

```
mkdir dati
docker compose up
```

Poi apri http://127.0.0.1:8766. Su Linux servono due passi in più: vedi «Docker» in `LEGGIMI.md`, dentro lo zip.

**Senza Docker.** Come nella 0.1.0: Python 3.11 o più recente, estrai lo zip, `avvia.bat` su Windows o `sh avvia.sh` su Linux e macOS.

**Limiti.** L'immagine è provata in automatico solo su Linux (amd64 e arm64) con un servizio finto al posto dei modelli; non con Docker Desktop. Il contenitore ha accesso a internet. Nell'interfaccia non si vede la GPU.

*English: the swarm now also runs in Docker, so agents only see the `dati/` folder. Ollama stays on the host. Download `compose.yml`, run `mkdir dati` and `docker compose up`, then open http://127.0.0.1:8766. On Linux, Ollama must also listen on the Docker bridge address.*

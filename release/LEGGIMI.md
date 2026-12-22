# Swarm cerebrale locale

Uno swarm di modelli locali (Ollama) organizzato per aree, come un cervello: il Talamo smista la richiesta, l'Architetto pianifica, il Coder scrive il codice, il Revisore lo controlla e il server esegue i test. Tutto gira sul tuo PC; tu segui e decidi dal browser.

*English: a local multi-agent swarm on Ollama models, driven from a browser UI (in Italian). Install Python 3.11+ and Ollama, run `ollama pull qwen3-coder:30b` and `ollama pull glm-4.7-flash`, then start `avvia.bat` (Windows) or `sh avvia.sh` (Linux, macOS).*

## Che cosa serve

| | |
|---|---|
| Python | 3.11 o più recente, da [python.org](https://www.python.org/downloads/) |
| Ollama | installato e avviato, da [ollama.com](https://ollama.com/download) |
| Modelli | `qwen3-coder:30b` e `glm-4.7-flash`, circa 19 GB ciascuno |
| Disco | circa 45 GB liberi |
| Memoria | PC su cui lo swarm è stato sviluppato: 32 GB di RAM e GPU NVIDIA da 12 GB. Un solo modello alla volta sta in memoria |
| Internet | solo per scaricare dipendenze e modelli |

Con meno memoria si possono usare modelli più piccoli (vedi sotto).

## Avvio

1. Estrai lo zip in una cartella tua.
2. Scarica i modelli:

   ```
   ollama pull qwen3-coder:30b
   ollama pull glm-4.7-flash
   ```

3. Avvia:
   - **Windows**: doppio clic su `avvia.bat`. Se Windows avvisa che il file viene da internet, controlla di averlo scaricato dalla pagina delle release del progetto.
   - **Linux e macOS**: nel terminale, dentro la cartella, `sh avvia.sh`. Su Debian e Ubuntu può servire prima `sudo apt install python3-venv`.

Il primo avvio crea l'ambiente Python nella cartella `.venv` e scarica le dipendenze. Poi si apre http://127.0.0.1:8766. Per fermare lo swarm: Ctrl+C nella finestra.

| Opzione | Che cosa fa |
|---|---|
| `--controlla` | controlla ambiente, risorse, Ollama e modelli, senza avviare |
| `--scarica-modelli` | scarica i modelli che mancano, poi avvia |
| `--modelli CODER [REVISORE]` | usa altri modelli Ollama, poi avvia; la scelta resta salvata |
| `--senza-browser` | non apre il browser |

Esempio: `sh avvia.sh --modelli qwen2.5-coder:14b`. I modelli devono saper usare gli strumenti (sulla pagina del modello in Ollama: «tools»). Lo swarm è stato misurato solo con i due modelli predefiniti: con altri i risultati possono essere molto peggiori.

## Docker

Con Docker gli agenti lavorano in un contenitore: del tuo PC vedono solo la cartella `dati/`, non il resto. Ollama e i modelli restano installati sul PC. Servono [Docker](https://docs.docker.com/get-started/get-docker/) e il file `compose.yml`, che sta anche nella pagina della release.

**Windows e macOS** (Docker Desktop), nella cartella con `compose.yml`:

```
mkdir dati
docker compose up
```

**Linux**:

```
mkdir dati
SWARM_UID=$(id -u) SWARM_GID=$(id -g) docker compose up
```

Su Linux Ollama ascolta solo su 127.0.0.1 e il contenitore non lo raggiunge. Fallo ascoltare sulla rete di Docker, che di solito è `172.17.0.1`: `OLLAMA_HOST=172.17.0.1 ollama serve`. Se Ollama è un servizio di sistema, usa `sudo systemctl edit ollama.service`, aggiungi `Environment="OLLAMA_HOST=172.17.0.1"` sotto `[Service]` e riavvialo. Poi il comando `ollama` vuole la stessa variabile. Non usare `0.0.0.0` senza un firewall: aprirebbe Ollama a tutta la tua rete.

Poi apri http://127.0.0.1:8766. Per fermare: Ctrl+C.

| Variabile | Che cosa cambia |
|---|---|
| `SWARM_MODELLI` | i modelli, per esempio `"qwen2.5-coder:14b"` oppure `"coder revisore"` |
| `SWARM_OLLAMA` | l'indirizzo di Ollama |
| `SWARM_PORTA` | la porta sul PC |

I progetti sono in `dati/workspace/`. Le opzioni di `avvia.py` qui non valgono.

Limiti: il contenitore ha accesso a internet e a Ollama. La GPU non compare nell'interfaccia, e con Docker Desktop RAM e disco sono quelli della macchina virtuale di Docker. Non togliere `127.0.0.1` da `ports`: lo swarm non ha una password.

## Primo compito

Nella chat di gruppo scrivi, per esempio: «Crea il progetto somma: una funzione somma(a, b) in Python con i test». Gli agenti lavorano in `workspace/`. Quando vogliono eseguire un comando compare una richiesta: la approvi o la rifiuti tu.

## Sicurezza

- Gli agenti eseguono sul tuo PC codice scritto da un modello, con i permessi del tuo utente. Leggi i comandi prima di approvarli. Il controllo del rischio riduce gli errori, ma non è un isolamento: per più prudenza usa Docker (sopra) o una macchina virtuale.
- **Approvazione automatica** e **autonomia** sono spente. Con la prima accesa, gli script Python nel workspace partono senza chiederti nulla.
- Gli strumenti sui file leggono e scrivono solo in `workspace/`. Le cartelle si cambiano nelle Impostazioni.
- Il server ascolta solo su 127.0.0.1 e accetta collegamenti solo dalla propria pagina. Non esporlo in rete: non ha una password.

## Che cosa è stato provato

- A ogni release, su Windows, Linux e macOS: installazione da zero, interfaccia, un compito completo, comandi e test. In queste prove un servizio finto risponde al posto dei modelli.
- L'immagine Docker, a ogni release, su Linux (amd64 e arm64), con lo stesso servizio finto. Con Docker Desktop su Windows e macOS non è stata provata.
- L'uso reale con i modelli è avvenuto solo su Windows 11 con GPU NVIDIA.
- Su Linux e macOS i comandi passano dalla shell di sistema invece che da PowerShell. L'autonomia non può misurare se stai usando tastiera e mouse: guarda solo memoria, CPU e, se c'è, GPU NVIDIA.
- Uso ed energia della GPU si vedono solo con schede NVIDIA.

## Se qualcosa non va

- **«Ollama non risponde»**: avvia Ollama e riprova. Se usa un altro indirizzo, cambia `ollama_host` in `swarm/config.json`.
- **«La porta è già in uso»**: lo swarm è già acceso, oppure cambia `port` in `swarm/config.json`.
- **RAM insufficiente**: chiudi altri programmi o scegli modelli più piccoli.
- **Ambiente Python rovinato**: cancella la cartella `.venv` e riavvia.

## Aggiornare

Estrai la nuova versione in una cartella nuova e copiaci `workspace/`, `memory/` e `sessions/`. Le impostazioni e la scelta dei modelli si rifanno. Con Docker basta il nuovo `compose.yml` accanto alla stessa cartella `dati/`.

Codice sorgente, documenti e segnalazioni: https://github.com/rigeneproject/local_swarm. Licenza MIT.

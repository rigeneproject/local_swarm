# Swarm organismo

Prototipo parallelo allo swarm principale: due modelli piccoli, un verificatore come unico giudice, miglioramento a cicli
misurato su compiti mai visti. Non usa e non modifica `swarm/`. Schema guida: https://claude.ai/artifact/VaWpjmNU8LBYkP8rBAoV68
(copia locale: `DOCUMENTO.md`).

Dalla cartella principale del progetto:

```powershell
.\.venv\Scripts\python.exe -X utf8 swarm_organismo\avvia.py vista
```

apre l'interfaccia di sola osservazione su http://127.0.0.1:9093. Gli altri comandi:

| Comando (dopo `avvia.py`) | Che cosa fa |
|---|---|
| `misura prova --volte 3` | misura il fenotipo in vigore sui compiti di prova; `--iniziale` misura quello di partenza |
| `esperienza` | risolve i 64 compiti di esperienza e ne conserva episodi, abilita' e lezioni per LoRA |
| `sonno` | prova una modifica alla volta sulle sentinelle e promuove solo quelle che superano le soglie |
| `ripristina N` | torna al fenotipo della generazione N |

Test: `python -X utf8 swarm_organismo\prove\test_*.py`, un file alla volta, senza modelli.

Cartelle: `genoma/` (regole, limiti, abilita' verificate), `epigenoma/` (cio' che cambia), `nucleo/` (codice),
`risultati/` (misure), `vivo/` (stato in tempo reale, non pubblicato).

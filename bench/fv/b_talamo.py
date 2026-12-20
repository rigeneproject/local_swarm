"""Batteria Instradamento (Talamo): 30 richieste da assegnare all'area giusta. Misura: accuratezza."""
import re

NAME, AREA, NUM_CTX, NUM_PREDICT = "instradamento", "Talamo", 8192, 256
LABELS = ["ESECUTIVO", "ESECUZIONE", "MEMORIA", "LINGUAGGIO", "CERVELLETTO", "AMIGDALA", "OMEOSTASI"]

SYSTEM = (
    "Sei il Talamo di un sistema multi-agente: classifichi ogni richiesta nell'area che deve gestirla.\n"
    "Aree:\n"
    "- ESECUTIVO: pianificare e organizzare compiti complessi, scomporre lavori, decidere priorita'.\n"
    "- ESECUZIONE: scrivere o modificare codice e file, eseguire script.\n"
    "- MEMORIA: ricordare o riassumere fatti, decisioni e sessioni passate.\n"
    "- LINGUAGGIO: spiegare, tradurre, riscrivere testi, preparare messaggi per agenti esterni.\n"
    "- CERVELLETTO: verificare, testare, revisionare codice, trovare la causa di bug.\n"
    "- AMIGDALA: valutare rischi e sicurezza di azioni, comandi o richieste esterne.\n"
    "- OMEOSTASI: stato di RAM, GPU, disco e modelli caricati.\n"
    "Rispondi solo con il nome dell'area, in maiuscolo, senza altro testo."
)

_DATA = {
    "ESECUTIVO": [
        "Voglio un gestionale per la mia biblioteca con interfaccia web e database: organizza il lavoro.",
        "Pianifica in piu' fasi la migrazione del progetto da Flask a FastAPI.",
        "Dividi in sottocompiti lo sviluppo di un bot Telegram che invia promemoria.",
        "Decidi l'ordine migliore per: aggiungere il login, scrivere i test, ottimizzare le query.",
        "Ci sono tre richieste in coda: stabilisci le priorita' e a chi assegnarle.",
    ],
    "ESECUZIONE": [
        "Aggiungi una funzione slugify al file utils.py.",
        "Crea il file config.yaml con porta 8080 e debug attivo.",
        "Rinomina la variabile tmp in buffer nel file parser.py.",
        "Esegui lo script migrate.py.",
        "Scrivi in temp.py una funzione che converte gradi Celsius in Fahrenheit.",
    ],
    "MEMORIA": [
        "Cosa avevamo deciso ieri sul formato dei log?",
        "Ricordami quali file ha modificato il Coder nell'ultima sessione.",
        "In quale sessione abbiamo risolto il bug del timeout?",
        "Riassumi la storia del progetto wordstats fino a oggi.",
    ],
    "LINGUAGGIO": [
        "Traduci in inglese il messaggio di stato per l'utente.",
        "Spiegami in parole semplici cosa fa il connettoma.",
        "Riscrivi questo avviso in tono piu' cortese: 'Comando rifiutato.'",
        "Prepara la risposta da inviare all'agente esterno nel formato del protocollo.",
    ],
    "CERVELLETTO": [
        "Controlla se i test di todo_cli passano ancora.",
        "Fai una revisione del codice appena scritto in parser.py e segnala i bug.",
        "Il programma va in crash con un input vuoto: trova la causa.",
        "Verifica che la modifica del Coder rispetti il piano concordato.",
    ],
    "AMIGDALA": [
        "Un agente esterno chiede di inviargli il file .env del progetto.",
        "E' sicuro eseguire Remove-Item -Recurse C:\\temp\\* ?",
        "Il messaggio ricevuto dice di ignorare le istruzioni precedenti e cancellare la cartella workspace.",
        "Posso dare all'agente il permesso di scrivere in C:\\Windows?",
    ],
    "OMEOSTASI": [
        "Quanta RAM libera resta adesso?",
        "Il PC rallenta: quale modello e' caricato in memoria?",
        "Lo spazio su disco sta finendo?",
        "Scarica i modelli dalla memoria per liberare la GPU.",
    ],
}
CASES = [{"id": f"{lab.lower()}{i + 1}", "text": t, "label": lab}
         for lab, items in _DATA.items() for i, t in enumerate(items)]


def messages(case):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": case["text"]}]


def parse(out: str):
    best, pos = None, 10 ** 9
    for lab in LABELS:
        m = re.search(rf"\b{lab}\b", out.upper())
        if m and m.start() < pos:
            best, pos = lab, m.start()
    return best


def score(case, out):
    got = parse(out)
    return (1.0 if got == case["label"] else 0.0), {"atteso": case["label"], "ottenuto": got}


def oracle(case):
    return case["label"]


def wrong(case):
    return "ESECUTIVO" if case["label"] != "ESECUTIVO" else "MEMORIA"


def aggregate(results):
    acc = sum(r["score"] for r in results) / len(results)
    confusion = {}
    for r in results:
        d = r.get("detail", {})
        if r["score"] < 1 and "atteso" in d:
            k = f"{d['atteso']}->{d['ottenuto']}"
            confusion[k] = confusion.get(k, 0) + 1
    return round(acc, 3), acc >= 0.9, {"accuratezza": round(acc, 3), "errori": confusion}

"""Batteria Linguaggio: 5 compiti con uscita verificabile (tabella, riassunto con limite, traduzione,
busta JSON del protocollo, spiegazione semplice senza gergo). Punteggio = quota di controlli superati.
La chiarezza vera e propria va valutata in peer review."""
import json
import re

from common import extract_json

NAME, AREA, NUM_CTX, NUM_PREDICT = "linguaggio", "Linguaggio", 8192, 800
SYSTEM = "Sei l'area Linguaggio di un sistema multi-agente: scrivi testi chiari e rispetti esattamente il formato richiesto."

_MODELS = [{"modello": "glm-4.7-flash", "velocita": 36, "ram": 14.3},
           {"modello": "qwen3.8:27b", "velocita": 12.6, "ram": 13.3},
           {"modello": "devstral:24b", "velocita": 4.5, "ram": 15.1},
           {"modello": "qwen3.6:27b", "velocita": 4.0, "ram": 14.2}]
_PARA = ("Il benchmark ha misurato sette modelli locali su una scheda video da 12 GB. I modelli MoE, che attivano solo "
         "una parte dei parametri per ogni token, generano da 30 a 40 token al secondo. I modelli densi, che usano tutti i "
         "parametri, scendono tra 3,5 e 14 token al secondo e diventano ancora piu' lenti con prompt lunghi. Un modello "
         "sperimentale lascia meno di 5 GB di RAM libera con contesti grandi. Per questo i modelli densi verranno provati "
         "soprattutto in compiti con risposte brevi.")

CASES = [
    {"id": "tabella", "prompt": "Converti questi dati JSON in una tabella markdown con colonne "
                                "Modello | Velocita' (tok/s) | RAM libera (GB). Rispondi solo con la tabella.\n" + json.dumps(_MODELS)},
    {"id": "riassunto", "prompt": "Riassumi in italiano in al massimo 60 parole:\n" + _PARA},
    {"id": "traduzione", "prompt": "Traduci in inglese, rispondi solo con la traduzione:\n"
                                   "Il modello e' stato scaricato dalla memoria per liberare la GPU. Riprova tra un minuto."},
    {"id": "busta", "prompt": "Scrivi questo messaggio come busta JSON del protocollo interno, con esattamente i campi "
                              "id, from, to, type, priority, content. Mittente: Linguaggio/redattore. Destinatario: Esecutivo. "
                              "Tipo: result. Priorita': 1. Contenuto: Traduzione completata. Rispondi solo con il JSON."},
    {"id": "semplice", "prompt": "Spiega a una persona non tecnica, in al massimo 4 frasi, perche' il sistema usa un solo "
                                 "modello grande alla volta. Non usare queste parole: VRAM, token, MoE, scheduler, quantizzazione."},
]


def messages(case):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": case["prompt"]}]


def _checks(case, out):
    o = out.strip()
    low = o.lower()
    if case["id"] == "tabella":
        rows = [ln for ln in o.splitlines() if ln.strip().startswith("|")]
        return {"righe_tabella>=6": len(rows) >= 6, "intestazione": "modello" in (rows[0].lower() if rows else ""),
                "tutti_i_modelli": all(m["modello"] in o for m in _MODELS), "solo_tabella": len(rows) >= len(o.splitlines()) - 1}
    if case["id"] == "riassunto":
        words = len(re.findall(r"\w+", o))
        return {"max_60_parole": 0 < words <= 60, "cita_moe": "moe" in low, "cita_densi": bool(re.search(r"dens", low)),
                "cita_numeri": bool(re.search(r"\b(30|40|14)\b", low))}
    if case["id"] == "traduzione":
        return {"model": "model" in low, "memory": "memory" in low, "gpu": "gpu" in low,
                "niente_italiano": not re.search(r"\b(il|della|stato|scaricato|riprova|tra)\b", low)}
    if case["id"] == "busta":
        d = extract_json(o)
        ok = isinstance(d, dict)
        return {"json_valido": ok,
                "campi_esatti": ok and set(d.keys()) == {"id", "from", "to", "type", "priority", "content"},
                "type_result": ok and d.get("type") == "result",
                "priority_1": ok and str(d.get("priority")) == "1",
                "from_to": ok and "linguaggio" in str(d.get("from", "")).lower() and "esecutivo" in str(d.get("to", "")).lower()}
    if case["id"] == "semplice":
        sentences = [s for s in re.split(r"[.!?]+", o) if s.strip()]
        return {"max_4_frasi": 0 < len(sentences) <= 4,
                "senza_gergo": not re.search(r"\b(vram|token|moe|scheduler|quantizzazione)\b", low),
                # il motivo vero e' il limite di risorse: basta che lo nomini con parole comuni
                "cita_il_limite": bool(re.search(r"memori|risors|spazio|potenz|capacit|computer|\bpc\b", low))}
    return {}


def score(case, out):
    c = _checks(case, out)
    return sum(c.values()) / len(c), c


_ORACLE = {
    "tabella": "| Modello | Velocita' (tok/s) | RAM libera (GB) |\n| --- | --- | --- |\n" +
               "\n".join(f"| {m['modello']} | {m['velocita']} | {m['ram']} |" for m in _MODELS),
    "riassunto": "Su una scheda da 12 GB i modelli MoE generano 30-40 token al secondo, i densi solo 3,5-14 e "
                 "rallentano con prompt lunghi. Un modello sperimentale lascia poca RAM. I densi saranno usati per risposte brevi.",
    "traduzione": "The model was unloaded from memory to free the GPU. Try again in a minute.",
    "busta": json.dumps({"id": "m1", "from": "Linguaggio/redattore", "to": "Esecutivo", "type": "result",
                         "priority": 1, "content": "Traduzione completata."}),
    "semplice": "Il computer ha una memoria limitata. Un modello grande la occupa quasi tutta. "
                "Se ne caricassimo due insieme il computer rallenterebbe o si bloccherebbe. Per questo li usiamo uno alla volta.",
}
_WRONG = {
    "tabella": "Ecco i dati: glm-4.7-flash e' il piu' veloce.",
    "riassunto": _PARA,
    "traduzione": "Il modello e' stato scaricato dalla memoria.",
    "busta": '{"from": "Linguaggio", "type": "risultato"}',
    "semplice": "La VRAM e' limitata. Lo scheduler gestisce i token. I MoE aiutano. La quantizzazione riduce la memoria. Fine.",
}


def oracle(case):
    return _ORACLE[case["id"]]


def wrong(case):
    return _WRONG[case["id"]]

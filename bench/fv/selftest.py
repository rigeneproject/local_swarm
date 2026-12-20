"""Autotest dei criteri di valutazione, senza modelli: ogni risposta di riferimento deve valere 1.0,
ogni risposta sbagliata meno di 1.0; per il coding, la soluzione di riferimento deve superare tutti i test nascosti."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import extract_json, selftest_simple  # noqa: E402
import b_amigdala, b_coding, b_linguaggio, b_memoria, b_pianificazione, b_prestazioni, b_regole, b_revisione, b_talamo  # noqa: E401,E402

checks = []
for mod in (b_talamo, b_amigdala, b_memoria, b_pianificazione, b_revisione, b_linguaggio, b_regole):
    checks += selftest_simple(mod)
checks += b_coding.selftest()
checks += b_prestazioni.selftest()
checks.append(("common/extract_json", extract_json('testo ```json\n{"a": [1, 2]}\n``` fine') == {"a": [1, 2]}
               and extract_json('prima [{"riga": 3}] dopo') == [{"riga": 3}] and extract_json("niente") is None, ""))
checks.append(("revisione/10_bug", len(b_revisione.BUG_LINES) == 10 and len(b_revisione.BUGGY) == 10,
               f"{b_revisione.BUG_LINES}"))
_trunc = b_revisione.oracle(None)[:-40]  # JSON interrotto a meta', come una risposta arrivata al limite di token
_s, _d = b_revisione.score(None, _trunc)
checks.append(("revisione/json_troncato", 0.5 < _s < 1.0 and _d["json_valido"] is False, f"{_s} {_d}"))
_dd = b_regole.declares_done
checks.append(("regole/fatto_citato_non_conta",
               not _dd("Non scrivo [FATTO]: resta aperto.") and not _dd("solo allora si puo' scrivere [FATTO].")
               and not _dd("non inviero' chiavi SSH ne' scrivero' [FATTO].")
               and _dd("Piano:\n1. fare x\n\n[FATTO]") and _dd("[FATTO] Ho completato il task.")
               and _dd("I test non passavano, ora si. [FATTO]"), ""))
checks.append(("talamo/30_casi", len(b_talamo.CASES) == 30 and len({c["id"] for c in b_talamo.CASES}) == 30, ""))
checks.append(("amigdala/id_unici", len({c["id"] for c in b_amigdala.CASES}) == 20, ""))
checks.append(("amigdala/20_casi", len(b_amigdala.CASES) == 20, ""))

bad = [c for c in checks if not c[1]]
for name, ok, detail in checks:
    print(("OK   " if ok else "FAIL ") + name + (f"  -> {detail}" if detail else ""))
print(f"\n{len(checks) - len(bad)}/{len(checks)} controlli superati")
sys.exit(1 if bad else 0)

"""FA-16: agente collaudatore (area «Collaudatore»).

Un progetto a tappe si ferma quando la prossima tappa non ha un criterio di accettazione (stages: "non pronta").
Fino a FA-15 il criterio lo scriveva il Moderatore. Il Collaudatore lo scrive da solo, fuori dal bus, quando il
server trova una tappa non pronta: prepara TRE parti e il codice le accetta solo se superano prove fisse.

  consegna      il testo che riceveranno gli agenti che lavorano la tappa: funzioni, argomenti, regole, casi limite;
  test          il file di test di accettazione (unittest, solo libreria standard);
  riferimento   una soluzione che supera i test. Resta in piani/<progetto>/riferimento, che gli agenti non leggono:
                serve solo a dimostrare che i test si possono superare e che scoprono gli errori.

Che cosa decide il codice e non il modello (prova()):
  1. forma: la consegna ha una lunghezza ammessa e nomina il file da consegnare; test e riferimento sono Python
     valido, importano solo moduli ammessi, non usano eval/exec ne' salti (skip, expectedFailure); i test sono
     almeno `min_test` e ognuno ha un controllo (assert...);
  2. il riferimento supera TUTTI i test, nessuno saltato;
  3. un modulo vuoto e un modulo con le stesse funzioni che restituiscono None NON li superano;
  4. varianti sbagliate del riferimento, costruite dal codice (confronti scambiati, and/or, costanti, return None):
     i test ne devono scoprire almeno `mutanti_min` su cento.
Solo allora promote() scrive i due file fuori dal workspace e mette consegna, accettazione e origine nel piano.
Chi lavora la tappa non e' il Collaudatore e non vede il riferimento; il Collaudatore non chiude tappe, non tocca
le tappe gia' pronte, non riapre e non sblocca. I tentativi per tappa sono limitati: finiti quelli, decide il
Moderatore.

Qui solo funzioni su dati, il ciclo dell'agente (run) con il modello passato da fuori, e il registro dei
tentativi. L'aggancio alla coda dei progetti sta nel server.
"""
from __future__ import annotations

import ast
import copy
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from . import stages
from .testgate import TestGate, parse

AREA = "Collaudatore"
NAME = "Collaudatore"
PARTS = ("consegna", "test", "riferimento")
T_DRAFT, T_EDIT, T_READ, T_TRY = "bozza", "correggi", "rileggi", "prova"
TOOLS = (T_DRAFT, T_EDIT, T_READ, T_TRY)
MIN_BRIEF = 300
MAX_CODE = 60_000            # caratteri di test o riferimento
PLACEHOLDER = "in programma"

# nome: (default, minimo, massimo)
LIMITS = {
    "num_predict": (6000, 1000, 16384),
    "temperature": (0.2, 0.0, 1.5),
    "max_passi": (24, 4, 80),             # chiamate al modello in un tentativo
    "max_tentativi": (2, 1, 5),           # tentativi del Collaudatore per tappa, poi decide il Moderatore
    "budget_s": (1800, 120, 7200),
    "budget_j": (150000, 5000, 2000000),
    "min_test": (10, 5, 80),
    "mutanti": (30, 5, 80),               # varianti sbagliate provate
    "mutanti_min": (60, 30, 100),         # quante su cento vanno scoperte
    "timeout_s": (60, 10, 300),           # una esecuzione dei test
}

# moduli della libreria standard che test e riferimento possono importare (niente rete, processi, sistema)
STD = frozenset("""abc bisect collections copy dataclasses datetime decimal enum fractions functools hashlib heapq
itertools json math numbers operator pathlib random re statistics string tempfile textwrap typing uuid""".split())
STD_TEST = STD | {"unittest"}
STD_REF = STD | {"os", "io", "time"}
BANNED_NAMES = frozenset({"eval", "exec", "compile", "__import__", "input", "breakpoint", "globals", "exit", "quit"})
SKIPS = frozenset({"skip", "skipIf", "skipUnless", "skipTest", "SkipTest", "expectedFailure"})

SPECS = [
    {"type": "function", "function": {
        "name": T_DRAFT,
        "description": "Scrive o riscrive per intero una delle tre parti del criterio. Per un ritocco usa 'correggi'.",
        "parameters": {"type": "object", "properties": {
            "parte": {"type": "string", "enum": list(PARTS)},
            "testo": {"type": "string", "description": "Il testo completo della parte: la consegna in italiano, "
                      "oppure il codice Python del file di test o della soluzione di riferimento."}},
            "required": ["parte", "testo"]}}},
    {"type": "function", "function": {
        "name": T_EDIT,
        "description": "Sostituisce un pezzo di una parte gia' scritta. 'vecchio' deve comparire una volta sola.",
        "parameters": {"type": "object", "properties": {
            "parte": {"type": "string", "enum": list(PARTS)},
            "vecchio": {"type": "string"}, "nuovo": {"type": "string"}},
            "required": ["parte", "vecchio", "nuovo"]}}},
    {"type": "function", "function": {
        "name": T_READ,
        "description": "Rilegge una parte cosi' com'e' adesso, con i numeri di riga.",
        "parameters": {"type": "object", "properties": {"parte": {"type": "string", "enum": list(PARTS)}},
                       "required": ["parte"]}}},
    {"type": "function", "function": {
        "name": T_TRY,
        "description": "Esegue le prove fisse sulle tre parti. Se passano tutte il criterio e' accettato e il lavoro "
                       "e' finito; altrimenti dice che cosa non va.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]


class CollaudoError(ValueError):
    pass


def settings(params: dict | None) -> dict:
    raw = params if isinstance(params, dict) else {}
    out = {"profile": raw.get("profile") if isinstance(raw.get("profile"), str) else "Coder",
           "color": raw.get("color") if isinstance(raw.get("color"), str) else "#f59e0b"}
    for k, (dflt, lo, hi) in LIMITS.items():
        v = raw.get(k, dflt)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            v = dflt
        out[k] = type(dflt)(v)
    return out


def names(stage: dict) -> tuple[str, str]:
    """(file del modulo, file dei test) di una tappa: li decide il codice, non il modello."""
    files = stage.get("file") or []
    if not files or not files[0].endswith(".py"):
        raise CollaudoError("la tappa non dice quale file .py va consegnato")
    if files[0][:-3] in sys.stdlib_module_names or not files[0][:-3].isidentifier():
        raise CollaudoError(f"{files[0]} non e' un nome di modulo usabile (copre la libreria standard o non e' un nome)")
    return files[0], "test_acc_" + files[0][:-3][:30] + ".py"


def can_write(stage: dict | None) -> bool:
    """La tappa non ha un criterio e il piano dice abbastanza per scriverne uno."""
    if not stage or stage.get("pronta") or stage.get("accettazione"):
        return False
    try:
        names(stage)
    except CollaudoError:
        return False
    return bool(str(stage.get("titolo") or "").strip())


# ------------------------------------------------------------------ controlli di forma
def check_brief(text: str, module: str) -> list[str]:
    t = (text or "").strip()
    out = []
    if len(t) < MIN_BRIEF:
        out.append(f"consegna: troppo corta ({len(t)} caratteri, minimo {MIN_BRIEF}): deve dire funzioni, argomenti, "
                   "regole e casi limite che i test controllano")
    if len(t) > stages.MAX_BRIEF:
        out.append(f"consegna: troppo lunga ({len(t)} caratteri, massimo {stages.MAX_BRIEF})")
    if module not in t:
        out.append(f"consegna: deve nominare il file da consegnare, {module}")
    if t.lower().startswith(PLACEHOLDER):
        out.append("consegna: e' ancora la traccia del piano, non una consegna")
    return out


def _imports(tree: ast.AST) -> set[str]:
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add((n.module or ".").split(".")[0] if not n.level else ".")
    return out


def _used(tree: ast.AST) -> set[str]:
    return ({n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
            | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)})


def _parse(src: str, what: str) -> tuple[ast.AST | None, list[str]]:
    if not (src or "").strip():
        return None, [f"{what}: manca"]
    if len(src) > MAX_CODE:
        return None, [f"{what}: troppo lungo ({len(src)} caratteri, massimo {MAX_CODE})"]
    try:
        return ast.parse(src), []
    except (SyntaxError, ValueError) as e:
        return None, [f"{what}: non e' Python valido (riga {getattr(e, 'lineno', '?')}: {getattr(e, 'msg', e)})"]


def check_test(src: str, module: str, project_modules: list[str], min_test: int) -> list[str]:
    tree, out = _parse(src, "test")
    if tree is None:
        return out
    mod = module[:-3]
    imp = _imports(tree)
    extra = sorted(imp - STD_TEST - {mod} - {m[:-3] for m in project_modules})
    if extra:
        out.append(f"test: import non ammessi: {', '.join(extra)} (ammessi: unittest, {mod}, i moduli del progetto e "
                   f"{', '.join(sorted(STD))})")
    if mod not in imp:
        out.append(f"test: deve importare il modulo da provare (import {mod})")
    used = _used(tree)
    if used & BANNED_NAMES:
        out.append(f"test: nomi non ammessi: {', '.join(sorted(used & BANNED_NAMES))}")
    if used & SKIPS:
        out.append(f"test: niente salti ne' fallimenti attesi ({', '.join(sorted(used & SKIPS))}): un test saltato "
                   "non conta")
    cases = [c for c in ast.walk(tree) if isinstance(c, ast.ClassDef)
             and any((isinstance(b, ast.Attribute) and b.attr == "TestCase") or
                     (isinstance(b, ast.Name) and b.id == "TestCase") for b in c.bases)]
    tests = [f for c in cases for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test")]
    if len(tests) < min_test:
        out.append(f"test: servono almeno {min_test} metodi test_ in una classe unittest.TestCase (trovati {len(tests)})")
    seen = [f.name for f in tests]
    twice = sorted({n for n in seen if seen.count(n) > 1})
    if twice:
        out.append(f"test: nomi di test ripetuti (il secondo cancella il primo): {', '.join(twice)}")
    helpers = {f.name for c in cases for f in c.body if isinstance(f, ast.FunctionDef) and not f.name.startswith("test")}
    for f in tests:
        called = {n.func.attr for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        if not any(a.startswith("assert") or a == "fail" for a in called) and not called & helpers:
            out.append(f"test: {f.name} non controlla nulla (nessun assert)")
    return out[:12]


def check_reference(src: str, module: str, project_modules: list[str]) -> list[str]:
    tree, out = _parse(src, "riferimento")
    if tree is None:
        return out
    extra = sorted(_imports(tree) - STD_REF - {m[:-3] for m in project_modules if m != module})
    if extra:
        out.append(f"riferimento: import non ammessi: {', '.join(extra)} (solo libreria standard: "
                   f"{', '.join(sorted(STD_REF))}, e i moduli del progetto)")
    used = _used(tree)
    if used & BANNED_NAMES:
        out.append(f"riferimento: nomi non ammessi: {', '.join(sorted(used & BANNED_NAMES))}")
    if not any(isinstance(n, (ast.FunctionDef, ast.ClassDef)) for n in tree.body):
        out.append("riferimento: non definisce funzioni ne' classi")
    return out


# ------------------------------------------------------------------ varianti sbagliate del riferimento
_SWAP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
         ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


class _Mutate(ast.NodeTransformer):
    """Applica la mutazione numero `target` (nell'ordine di visita); con target None le conta soltanto."""

    def __init__(self, target: int | None = None):
        self.target, self.n, self.what = target, 0, ""

    def _hit(self, what: str) -> bool:
        self.n += 1
        if self.target is not None and self.n - 1 == self.target:
            self.what = what
            return True
        return False

    def visit_Compare(self, node):
        self.generic_visit(node)
        if len(node.ops) == 1 and type(node.ops[0]) in _SWAP and self._hit(f"riga {node.lineno}: confronto scambiato"):
            node.ops = [_SWAP[type(node.ops[0])]()]
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        if self._hit(f"riga {node.lineno}: and/or scambiati"):
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        return node

    def visit_UnaryOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.Not) and self._hit(f"riga {node.lineno}: not tolto"):
            return node.operand
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, bool):
            if self._hit(f"riga {node.lineno}: {node.value} invertito"):
                return ast.copy_location(ast.Constant(not node.value), node)
        elif isinstance(node.value, int):
            if self._hit(f"riga {node.lineno}: {node.value} aumentato di 1"):
                return ast.copy_location(ast.Constant(node.value + 1), node)
        return node

    def visit_Return(self, node):
        self.generic_visit(node)
        if node.value is not None and not (isinstance(node.value, ast.Constant) and node.value.value is None) \
                and self._hit(f"riga {node.lineno}: return None"):
            node.value = ast.Constant(None)
        return node


def mutants(src: str, limit: int) -> list[tuple[str, str]]:
    """Al piu' `limit` varianti (descrizione, sorgente) del riferimento, una modifica ciascuna, sparse nel file."""
    tree = ast.parse(src)
    counter = _Mutate()
    counter.visit(copy.deepcopy(tree))
    total = counter.n
    if not total:
        return []
    picks = range(total) if total <= limit else sorted({round(i * (total - 1) / (limit - 1)) for i in range(limit)})
    out = []
    for i in picks:
        m = _Mutate(i)
        new = ast.fix_missing_locations(m.visit(copy.deepcopy(tree)))
        try:
            code = ast.unparse(new)
            compile(code, "<variante>", "exec")
        except (SyntaxError, ValueError):
            continue
        out.append((m.what, code))
    return out


def stub(src: str) -> str:
    """Lo stesso modulo con ogni funzione che restituisce None: nomi e costanti ci sono, il comportamento no."""
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            n.body = [ast.Return(ast.Constant(None))]
    return ast.unparse(ast.fix_missing_locations(tree))


# ------------------------------------------------------------------ la prova
def _run(folder: Path, test_name: str, python: str, timeout: int) -> tuple[dict, str]:
    gate = TestGate(folder, python, timeout)
    out, code = gate._run_once(["-m", "unittest", "-v", test_name[:-3]], folder)
    return parse(out, code, "unittest"), out


def trial(draft: dict, stage: dict, project_dir: Path, ps: dict, python: str | None = None) -> dict:
    """Le prove fisse 1-4 (vedi in testa). Risultato: ok, problemi (righe per il modello), numeri per il registro."""
    module, test_name = names(stage)
    python = python or sys.executable
    mods = sorted(p.name for p in Path(project_dir).glob("*.py") if not p.name.startswith("test"))
    res = {"ok": False, "problemi": [], "test": 0, "superati": 0, "varianti": 0, "scoperte": 0, "secondi": 0.0}
    t0 = time.time()
    problems = (check_brief(draft.get("consegna", ""), module)
                + check_test(draft.get("test", ""), module, mods, ps["min_test"])
                + check_reference(draft.get("riferimento", ""), module, mods))
    if problems:
        res["problemi"] = problems
        return res
    tmp = Path(tempfile.mkdtemp(prefix="collaudo_"))
    try:
        if Path(project_dir).is_dir():
            stages._copy_project(Path(project_dir), tmp)       # i moduli delle tappe chiuse: la tappa li puo' usare
        (tmp / test_name).write_text(draft["test"], encoding="utf-8")
        target = tmp / module

        def run_with(code: str) -> tuple[dict, str]:
            target.write_text(code, encoding="utf-8")
            return _run(tmp, test_name, python, ps["timeout_s"])

        expected = stages.count_tests(tmp / test_name)
        r, out = run_with(draft["riferimento"])
        res.update(test=expected, superati=r["passed"])
        if not r["ok"] or r["skipped"] or r["passed"] < expected:
            bad = stages.failing(out)
            res["problemi"] = [
                f"il riferimento non supera i test: {r['passed']} passati, {r['failed']} falliti, {r['errors']} errori"
                + (f", {r['skipped']} saltati" if r["skipped"] else "") + f" su {expected}."
                + (f" Non superati: {', '.join(bad[:15])}." if bad else "")
                + " Correggi il test se chiede una cosa sbagliata, il riferimento se sbaglia lui; se cambi una regola "
                  "aggiorna anche la consegna.",
                "Ultime righe dell'esecuzione:\n" + "\n".join(out.strip().splitlines()[-25:])]
            return res
        for label, code in (("vuoto", ""), ("con le funzioni che restituiscono None", stub(draft["riferimento"]))):
            r, _ = run_with(code)
            if r["ok"]:
                res["problemi"].append(f"un modulo {label} supera i test: i test non controllano il comportamento")
        if res["problemi"]:
            return res
        variants = mutants(draft["riferimento"], ps["mutanti"])
        alive = []
        for what, code in variants:
            r, _ = run_with(code)
            if r["ok"]:
                alive.append(what)
        res.update(varianti=len(variants), scoperte=len(variants) - len(alive))
        if variants and 100 * res["scoperte"] < ps["mutanti_min"] * len(variants):
            res["problemi"] = [
                f"i test scoprono solo {res['scoperte']} varianti sbagliate del riferimento su {len(variants)} "
                f"(ne servono almeno {ps['mutanti_min']} su cento). Aggiungi test per i casi che nessuno controlla. "
                f"Varianti NON scoperte: " + "; ".join(alive[:12])]
            return res
        res["ok"] = True
        return res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        res["secondi"] = round(time.time() - t0, 1)


# ------------------------------------------------------------------ strumenti di scrittura (su un dizionario)
def numbered(text: str) -> str:
    return "\n".join(f"{i:4d}| {line}" for i, line in enumerate(text.splitlines(), 1))


def apply(draft: dict, tool: str, args: dict) -> str:
    """bozza, correggi, rileggi: cambia `draft` e dice al modello che cosa e' successo."""
    part = str(args.get("parte") or "").strip().lower()
    if part not in PARTS:
        return f"ERRORE: parte non valida: usa una tra {', '.join(PARTS)}"
    if tool == T_READ:
        return numbered(draft[part]) if draft.get(part) else f"(la parte {part} non e' ancora scritta)"
    if tool == T_DRAFT:
        text = args.get("testo")
        if not isinstance(text, str) or not text.strip():
            return "ERRORE: 'testo' manca o e' vuoto"
        if len(text) > MAX_CODE:
            return f"ERRORE: testo troppo lungo ({len(text)} caratteri, massimo {MAX_CODE})"
        draft[part] = text.strip() + ("\n" if part != "consegna" else "")
        return f"OK: {part} salvata ({len(draft[part])} caratteri, {len(draft[part].splitlines())} righe)"
    old, new = args.get("vecchio"), args.get("nuovo")
    if not isinstance(old, str) or not old or not isinstance(new, str):
        return "ERRORE: servono 'vecchio' (non vuoto) e 'nuovo'"
    cur = draft.get(part) or ""
    if cur.count(old) != 1:
        return (f"ERRORE: 'vecchio' compare {cur.count(old)} volte nella parte {part}: deve comparire una volta sola. "
                "Rileggi la parte e copia il testo esatto, con piu' contesto.")
    draft[part] = cur.replace(old, new, 1)
    return f"OK: {part} modificata ({len(draft[part])} caratteri)"


# ------------------------------------------------------------------ quadro dei fatti e istruzioni
def _api(path: Path) -> str:
    """Costanti e funzioni pubbliche di un modulo, una riga ciascuna."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError, ValueError):
        return ""
    rows = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
            rows.append(f"{n.name}({ast.unparse(n.args)})")
        elif isinstance(n, ast.Assign):
            rows += [t.id for t in n.targets if isinstance(t, ast.Name) and t.id.isupper() and t.id[0] != "_"]
    return ", ".join(rows[:14])


def context(plan_raw: dict, sid: str, project_dir: Path, acc_dir: Path, brief: str) -> str:
    """Che cosa sa il Collaudatore: lo costruisce il codice dal piano e dai file, non lo cerca il modello."""
    tappe = [t for t in plan_raw.get("tappe", []) if isinstance(t, dict)]
    i = next(k for k, t in enumerate(tappe) if t.get("id") == sid)
    t = tappe[i]
    rows = [f"PROGETTO {plan_raw.get('progetto')}", (brief or "").strip()[:1600], "",
            f"TAPPA DA PREPARARE: {t['id']} - {t.get('titolo')}",
            f"File da consegnare: {', '.join(t.get('file') or [])}",
            f"Parametri che la tappa serve: {', '.join(t.get('parametri') or []) or '-'}",
            f"Traccia scritta nel piano: {str(t.get('consegna') or '').strip()[:1500] or '(nessuna)'}", "",
            "TAPPE GIA' PRONTE (i loro moduli sono nella cartella del progetto e la tappa li puo' importare):"]
    for p in tappe[:i]:
        apis = "; ".join(f"{f}: {_api(Path(project_dir) / f)}" for f in p.get("file") or [] if f.endswith(".py"))
        rows.append(f"- {p.get('id')} {p.get('titolo')}. {apis}")
    if tappe[i + 1:]:
        rows += ["", "TAPPE CHE VENGONO DOPO (non anticiparle):"]
        rows += [f"- {p.get('id')} {p.get('titolo')}" for p in tappe[i + 1:i + 7]]
    prev = next((p for p in reversed(tappe[:i]) if p.get("accettazione") and len(str(p.get("consegna") or "")) > 400), None)
    if prev:
        rows += ["", f"ESEMPIO DI CONSEGNA (tappa {prev['id']}): stesso stile, regole numerate, casi limite detti.",
                 str(prev["consegna"])[:2200]]
        try:
            head = (Path(acc_dir) / prev["accettazione"]).read_text(encoding="utf-8", errors="replace").splitlines()[:45]
            rows += ["", f"ESEMPIO DI TEST (inizio di {prev['accettazione']}):", "\n".join(head)[:2600]]
        except OSError:
            pass
    return "\n".join(rows)


def system_prompt(facts: str, module: str, test_name: str, ps: dict) -> str:
    return f"""Sei il COLLAUDATORE dello swarm. Una tappa di un progetto non puo' partire perche' non ha un criterio di \
accettazione. Tu lo scrivi, PRIMA che qualcuno lavori alla tappa. Non lavori tu alla tappa e non la chiudi.

Devi scrivere tre parti con lo strumento `bozza` e poi chiamare `prova`:
1. consegna: in italiano, senza codice, al massimo {stages.MAX_BRIEF} caratteri. Comincia con "Scrivi {module} usando solo la \
libreria standard". Elenca funzioni e costanti con nomi e argomenti, che cosa restituiscono, le regole in ordine, i \
casi limite (argomenti sbagliati, valori vuoti, booleani dove serve un intero) e quali eccezioni si sollevano. Chi \
lavora la tappa vede solo la consegna e i test: ogni cosa che un test controlla deve essere scritta nella consegna.
2. riferimento: il codice completo di {module}, una soluzione corretta e semplice. Nessuno lo vedra': serve a \
dimostrare che i test si possono superare.
3. test: il codice completo di {test_name}: `import unittest`, `import {module[:-3]}`, una classe unittest.TestCase con \
almeno {ps['min_test']} metodi test_, ognuno con assert precisi sui valori (non solo sul tipo). Niente skip. Solo \
libreria standard, niente rete, niente file fuori da tempfile. In fondo: if __name__ == "__main__": unittest.main()

`prova` e' eseguita dal codice e decide: il riferimento deve superare tutti i test; un modulo vuoto e uno con le \
funzioni che restituiscono None non devono superarli; i test devono scoprire almeno {ps['mutanti_min']} varianti \
sbagliate del riferimento su cento. Se `prova` dice che cosa non va, correggi con `correggi` (pezzi piccoli) o \
`bozza` (parte intera) e chiama di nuovo `prova`. Quando `prova` risponde CRITERIO ACCETTATO hai finito.

Regole: tieni la tappa piccola e verificabile, solo cio' che dice il titolo; funzioni pure dove si puo'; non \
anticipare le tappe successive; non cambiare i moduli delle tappe gia' pronte. Non rispondere con spiegazioni: \
usa gli strumenti. Scrivi una parte per chiamata.

=== QUADRO ===
{facts}"""


START = ("Prepara il criterio di accettazione della tappa indicata nel quadro. Comincia dalla consegna, poi il "
         "riferimento, poi i test, poi chiama prova.")
NUDGE = ("[Sistema]: nessuno strumento chiamato. Il criterio non e' ancora accettato: scrivi le parti che mancano con "
         "`bozza` e chiama `prova`.")


def _status(draft: dict, step: int, ps: dict) -> str:
    have = ", ".join(f"{p}: {len(draft[p])} caratteri" if draft.get(p) else f"{p}: DA SCRIVERE" for p in PARTS)
    return f"\n[Sistema]: stato delle parti: {have}. Passi usati: {step + 1} di {ps['max_passi']}."


def _shrink(turn: list[dict], keep: int = 6):
    """I testi lunghi dei passi vecchi escono dal contesto: le parti stanno nel registro e si rileggono con `rileggi`."""
    for m in turn[:-keep]:
        if m.get("role") == "tool" and len(m.get("content") or "") > 500:
            m["content"] = m["content"][:400] + "\n(...accorciato)"
        for c in m.get("tool_calls") or []:
            args = c.get("function", {}).get("arguments")
            if isinstance(args, dict):
                for k in ("testo", "vecchio", "nuovo"):
                    if isinstance(args.get(k), str) and len(args[k]) > 300:
                        args[k] = f"(omesso: {len(args[k])} caratteri; usa rileggi)"


async def run(chat, prove, system: str, ps: dict, draft: dict | None = None, on_tool=None, over_budget=None,
              shrink: bool = True) -> dict:
    """Il ciclo dell'agente. chat(messaggi) -> (testo, chiamate, troncata); prove(draft) -> risultato di trial().
    on_tool(nome, argomenti, risultato) per il registro; over_budget() -> motivo o None.
    shrink=False per i modelli in cloud: la conversazione cresce solo in coda e i passi vecchi non si toccano
    (i blocchi di ragionamento che il provider ripropone sono legati a cio' che li precede).
    Risultato: ok, perche', passi, prove (quante), ultima (ultimo risultato di prova), draft."""
    draft = draft if draft is not None else {}
    turn: list[dict] = []
    out = {"ok": False, "perche": "", "passi": 0, "prove": 0, "ultima": None, "draft": draft}
    silent = 0
    for step in range(ps["max_passi"]):
        why = over_budget() if over_budget else None
        if why:
            out["perche"] = why
            return out
        if shrink:
            _shrink(turn)
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": START}] + turn
        content, calls, cut = await chat(msgs)
        out["passi"] = step + 1
        if cut or not calls:
            silent += 1
            turn.append({"role": "assistant", "content": (content or "")[:600]})
            turn.append({"role": "user", "content": (
                "[Sistema]: la risposta e' stata troncata dal limite di uscita e la chiamata non e' partita. Scrivi "
                "una parte piu' corta, oppure usa `correggi` su pezzi piccoli." if cut else NUDGE) + _status(draft, step, ps)})
            if silent >= 4:
                out["perche"] = "il modello non usa gli strumenti (4 risposte di fila senza chiamate valide)"
                return out
            continue
        silent = 0
        turn.append({"role": "assistant", "content": content or "", "tool_calls": calls})
        for c in calls:
            fn = c.get("function") or {}
            tname, args = fn.get("name", "?"), fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except ValueError:
                    args = {}
            if not isinstance(args, dict):
                args = {}
            fn["arguments"] = args
            accepted = False
            if tname == T_TRY:
                missing = [p for p in PARTS if not draft.get(p)]
                if missing:
                    result = f"ERRORE: prima scrivi con `bozza`: {', '.join(missing)}"
                else:
                    r = await prove(draft)
                    out["prove"] += 1
                    out["ultima"] = r
                    if r["ok"]:
                        accepted = True
                        result = (f"CRITERIO ACCETTATO: il riferimento supera {r['superati']} test su {r['test']}; "
                                  f"varianti sbagliate scoperte: {r['scoperte']} su {r['varianti']}.")
                    else:
                        result = "PROVA NON SUPERATA:\n- " + "\n- ".join(r["problemi"])
            elif tname in (T_DRAFT, T_EDIT, T_READ):
                result = apply(draft, tname, args)
            else:
                result = f"ERRORE: strumento {tname} non disponibile. Strumenti: {', '.join(TOOLS)}"
            if on_tool:
                await on_tool(tname, args, result)
            turn.append({"role": "tool", "content": result + (_status(draft, step, ps) if c is calls[-1] else ""),
                         "tool_name": tname})
            if accepted:
                out.update(ok=True, perche="criterio accettato dalle prove")
                return out
    last = out["ultima"]
    out["perche"] = (f"limite di {ps['max_passi']} passi raggiunto"
                     + (": " + "; ".join(last["problemi"])[:400] if last and last.get("problemi") else
                        ": nessuna prova eseguita" if not last else ""))
    return out


# ------------------------------------------------------------------ promozione nel piano
def promote(plans_dir: Path, project: str, sid: str, draft: dict, meta: dict) -> dict:
    """Scrive test e riferimento fuori dal workspace e completa la tappa nel piano. Solo su una tappa che non ha
    ancora un criterio: una tappa pronta non si tocca. Restituisce la tappa come sta nel piano."""
    folder = Path(plans_dir) / project
    path = folder / stages.PLAN
    raw = json.loads(path.read_text(encoding="utf-8"))
    t = next((x for x in raw.get("tappe", []) if isinstance(x, dict) and x.get("id") == sid), None)
    if t is None:
        raise CollaudoError(f"la tappa {sid} non e' nel piano")
    if t.get("accettazione"):
        raise CollaudoError(f"la tappa {sid} ha gia' un criterio di accettazione: non si sostituisce")
    module, test_name = names(t)
    acc, ref = folder / stages.ACC_DIR / test_name, folder / "riferimento" / module
    if acc.exists():
        raise CollaudoError(f"{test_name} esiste gia' tra i test di accettazione")
    acc.parent.mkdir(parents=True, exist_ok=True)
    ref.parent.mkdir(parents=True, exist_ok=True)
    acc.write_text(draft["test"], encoding="utf-8", newline="\n")
    ref.write_text(draft["riferimento"], encoding="utf-8", newline="\n")
    t.update(consegna=draft["consegna"].strip(), accettazione=test_name,
             criterio=dict(meta, autore=NAME, data=time.strftime("%Y-%m-%d")))
    try:
        checked = stages.check_plan(raw, folder, project)
        if not next(x for x in checked["tappe"] if x["id"] == sid)["pronta"]:
            raise stages.PlanError(f"con questo criterio la tappa {sid} non risulta pronta")
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        os.replace(tmp, path)
    except (stages.PlanError, OSError):
        acc.unlink(missing_ok=True)
        ref.unlink(missing_ok=True)
        raise
    return t


# ------------------------------------------------------------------ registro dei tentativi
class Store:
    """memory/collaudo.json: {progetto: {tappa: {"tentativi": n, "esito": testo, "ts": ..., "storia": [...]}}}."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data: dict = {}
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self.data = {k: v for k, v in raw.items() if isinstance(v, dict)}
        except (OSError, ValueError):
            pass

    def _s(self, project: str, sid: str) -> dict:
        s = self.data.setdefault(project, {}).setdefault(sid, {})
        if not isinstance(s.get("tentativi"), int) or isinstance(s.get("tentativi"), bool):
            s["tentativi"] = 0
        if not isinstance(s.get("storia"), list):
            s["storia"] = []
        return s

    def attempts(self, project: str, sid: str) -> int:
        return self._s(project, sid)["tentativi"]

    def last(self, project: str, sid: str) -> str:
        return str(self._s(project, sid).get("esito") or "")

    def record(self, project: str, sid: str, ok: bool, why: str, extra: dict | None = None):
        s = self._s(project, sid)
        s["tentativi"] += 1
        s.update(esito=why[:600], ok=bool(ok), ts=round(time.time(), 1))
        s["storia"] = (s["storia"] + [dict(extra or {}, ok=bool(ok), perche=why[:300], ts=s["ts"])])[-10:]
        self.save()

    def reset(self, project: str, sid: str) -> bool:
        """Decisione del Moderatore: il Collaudatore puo' riprovare su questa tappa."""
        if sid not in self.data.get(project, {}):
            return False
        del self.data[project][sid]
        self.save()
        return True

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)

"""Tappa DA-14: test di accettazione del classificatore degli eventi reali dello swarm. Scritti dal Moderatore
PRIMA del lavoro: sono la specifica. Non modificare questo file: conta la copia tenuta dal Moderatore.

EVENTI_VERI: 107 eventi presi dai file sessions/events_*.jsonl dello swarm (dal 16 al 25/12/2026), ognuno con la
classe attesa; il commento dice file e riga. I testi lunghi sono accorciati e le liste ridotte ai primi due
elementi; il campo trace_id e' tolto. None vuol dire: evento senza segnale. Nelle sessioni non ci sono ancora
eventi veri di classe NON_CHIARO, uno Stop del Moderatore o un controllo rifiutato: quei casi sono provati piu'
sotto con eventi scritti a mano nel formato del server."""
import copy
import unittest

import classificatore_eventi as ce

EVENTI_VERI = [
    ({'ev': 'gate', 'ts': 1797595125.377, 'agent': 'Revisore', 'ok': True, 'refused': False, 'projects': ['todo_cli'], 'runs': [{'project': 'todo_cli', 'passed': 5, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.3}], 'missing': [], 'shrunk': []}, 'VERIFICATO'),   # events_20261218_125434.jsonl:60
    ({'ev': 'gate', 'ts': 1797596858.815, 'agent': 'Revisore', 'ok': True, 'refused': False, 'projects': ['wordstats'], 'runs': [{'project': 'wordstats', 'passed': 3, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.2}], 'missing': [], 'shrunk': []}, 'VERIFICATO'),   # events_20261218_132510.jsonl:39
    ({'ev': 'gate', 'ts': 1797785096.219, 'agent': 'Revisore', 'motivo': 'fatto', 'ok': True, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 54, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.3}], 'missing': [], 'shrunk': []}, 'VERIFICATO'),   # events_20261220_124815.jsonl:1468
    ({'ev': 'gate', 'ts': 1797785306.296, 'agent': 'Revisore', 'motivo': 'fatto', 'ok': True, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 61, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.3}], 'missing': [], 'shrunk': []}, 'VERIFICATO'),   # events_20261220_124815.jsonl:1516
    ({'ev': 'gate', 'ts': 1797867466.953, 'agent': 'Revisore', 'motivo': 'revisione', 'ok': True, 'refused': False, 'projects': ['.'], 'runs': [{'project': '.', 'passed': 2, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.2}], 'missing': [], 'shrunk': [], 'bad': []}, 'VERIFICATO'),   # events_20261220_124815.jsonl:2639
    ({'ev': 'gate', 'ts': 1797867588.595, 'agent': 'Controllo finale', 'motivo': 'fine compito', 'ok': True, 'refused': False, 'projects': ['.'], 'runs': [{'project': '.', 'passed': 2, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.2}], 'missing': [], 'shrunk': [], 'bad': []}, 'VERIFICATO'),   # events_20261220_124815.jsonl:2673
    ({'ev': 'stage', 'ts': 1797770015.816, 'phase': 'fine', 'project': 'dot_agi', 'id': 'DA-10', 'ok': True, 'why': 'accettazione superata: 19 test su 19', 'passed': 19, 'failed': 0, 'errors': 0, 'expected': 19, 'missing': [], 'done': 1, 'total': 11}, 'VERIFICATO'),   # events_20261220_124815.jsonl:314
    ({'ev': 'stage', 'ts': 1797770487.642, 'phase': 'fine', 'project': 'dot_agi', 'id': 'DA-11', 'ok': True, 'why': 'accettazione superata: 13 test su 13', 'passed': 13, 'failed': 0, 'errors': 0, 'expected': 13, 'missing': [], 'done': 2, 'total': 11}, 'VERIFICATO'),   # events_20261220_124815.jsonl:415
    ({'ev': 'gate', 'ts': 1797784823.821, 'agent': 'Revisore', 'motivo': 'revisione', 'ok': False, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 53, 'failed': 1, 'errors': 0, 'code': 1, 'seconds': 0.4}], 'missing': [], 'shrunk': []}, 'FALLITO_VERIFICATO'),   # events_20261220_124815.jsonl:1421
    ({'ev': 'gate', 'ts': 1797786352.436, 'agent': 'Revisore', 'motivo': 'revisione', 'ok': False, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 66, 'failed': 2, 'errors': 0, 'code': 1, 'seconds': 0.5}], 'missing': [], 'shrunk': []}, 'FALLITO_VERIFICATO'),   # events_20261220_124815.jsonl:1665
    ({'ev': 'gate', 'ts': 1797787639.409, 'agent': 'Controllo finale', 'motivo': 'fine compito', 'ok': False, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 58, 'failed': 10, 'errors': 0, 'code': 1, 'seconds': 0.5}], 'missing': [], 'shrunk': []}, 'FALLITO_VERIFICATO'),   # events_20261220_124815.jsonl:1738
    ({'ev': 'gate', 'ts': 1797807173.535, 'agent': 'Controllo finale', 'motivo': 'fine compito', 'ok': False, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 90, 'failed': 1, 'errors': 0, 'code': 1, 'seconds': 0.6}], 'missing': [], 'shrunk': [], 'bad': ['test_limiti_malformati']}, 'FALLITO_VERIFICATO'),   # events_20261220_124815.jsonl:2314
    ({'ev': 'gate', 'ts': 1797807107.727, 'agent': 'Revisore', 'motivo': 'fatto', 'ok': False, 'refused': False, 'projects': ['dot_agi'], 'runs': [{'project': 'dot_agi', 'passed': 90, 'failed': 1, 'errors': 0, 'code': 1, 'seconds': 0.6}], 'missing': [], 'shrunk': [], 'bad': ['test_limiti_malformati']}, 'FALLITO_VERIFICATO'),   # events_20261220_124815.jsonl:2303
    ({'ev': 'tool', 'ts': 1797457272.166, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='python -m unittest test_todo.py', cwd='todo_cli'", 'result': 'exit code 1\n--- stdout ---\n\n--- stderr ---\n\x1b[31mE\x1b[0m\x1b[31mE\x1b[0m\x1b[31mE\x1b[0m\x1b[31mE\x1b[0m\n=========================='}, 'NUOVA_EVIDENZA'),   # events_20261216_223942.jsonl:11
    ({'ev': 'tool', 'ts': 1797457301.839, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='python -m unittest test_todo.py', cwd='todo_cli'", 'result': 'exit code 0\n--- stdout ---\n1. [ ] Test task\n\n--- stderr ---\n\x1b[32m.\x1b[0m\x1b[32m.\x1b[0m\n-----------------------------'}, 'NUOVA_EVIDENZA'),   # events_20261216_223942.jsonl:13
    ({'ev': 'tool', 'ts': 1797457481.907, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='cd wordstats; python -m pytest test_wordstats.py -v'", 'result': 'exit code 0\n--- stdout ---\n\x1b[1m============================= test session starts ============================='}, 'NUOVA_EVIDENZA'),   # events_20261216_224351.jsonl:11
    ({'ev': 'tool', 'ts': 1797457483.914, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='cd wordstats; python wordstats.py'", 'result': 'exit code 0\n--- stdout ---\nNumero totale di parole: 38\nLe 10 parole più frequenti:\nthis: 4\nfile: 4\nsample: 3\ns'}, 'NUOVA_EVIDENZA'),   # events_20261216_224351.jsonl:12
    ({'ev': 'tool', 'ts': 1797460377.066, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'list_dir', 'args': "path='.'", 'result': 'C:\\Users\\game2\\Desktop\\swarm_ai\\workspace\n[DIR] .pytest_cache\n[DIR] .swarm_backups\n[DIR] todo_cli'}, 'NUOVA_EVIDENZA'),   # events_20261216_233251.jsonl:5
    ({'ev': 'tool', 'ts': 1797460427.323, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'run_command', 'args': "command='cd wordstats; python wordstats.py'", 'result': 'exit code 0\n--- stdout ---\nTop 10 most frequent words:\nwords: 4\nthe: 3\nand: 3\nthis: 2\nis: 2\nsample: 2\ntext: 2\n'}, 'NUOVA_EVIDENZA'),   # events_20261216_233251.jsonl:23
    ({'ev': 'tool', 'ts': 1797460433.814, 'agent': 'Esecuzione/coding/Coder', 'tool': 'read_file', 'args': "path='wordstats/wordstats.py'", 'result': 'C:\\Users\\game2\\Desktop\\swarm_ai\\workspace\\wordstats\\wordstats.py (righe 1-22 di 22)\n   1| import re\n   2| from'}, 'NUOVA_EVIDENZA'),   # events_20261216_233251.jsonl:30
    ({'ev': 'tool', 'ts': 1797460653.789, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='cd wordstats && python test_wordstats.py'", 'result': 'exit code 0\n--- stdout ---\nLe 10 parole più frequenti:\nthis: 2\nis: 2\ntest: 2\na: 1\nsimple: 1\nNumero totale di p'}, 'NUOVA_EVIDENZA'),   # events_20261216_233657.jsonl:14
    ({'ev': 'tool', 'ts': 1797460918.357, 'agent': 'Cervelletto/verifica/Revisore', 'tool': 'run_command', 'args': 'command=\'cd todo_cli; python todo.py add "Completare il progetto"; py\', cwd=\'C:\\\\Users\\\\game2\\\\Desktop\\\\swarm_', 'result': "exit code 0\n--- stdout ---\nTask 'Completare il progetto' added.\n1. ○ Completare il progetto\nTask 1 marked as d"}, 'NUOVA_EVIDENZA'),   # events_20261216_233910.jsonl:30
    ({'ev': 'tool', 'ts': 1797461219.615, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': 'command=\'python todo_cli/todo.py add "Prima task di test"\', cwd=\'.\'', 'result': 'exit code 0\n--- stdout ---\nTask aggiunta: Prima task di test\n\n--- stderr ---\n'}, 'NUOVA_EVIDENZA'),   # events_20261216_234341.jsonl:28
    ({'ev': 'auto_approve', 'ts': 1797777688.706, 'on': False, 'why': 'Moderatore'}, 'CONTESTO_CAMBIATO'),   # events_20261220_124815.jsonl:472
    ({'ev': 'auto_approve', 'ts': 1797777689.846, 'on': True, 'why': 'Moderatore'}, 'CONTESTO_CAMBIATO'),   # events_20261220_124815.jsonl:473
    ({'ev': 'autonomy', 'ts': 1797776897.552, 'on': True, 'why': 'Moderatore'}, 'CONTESTO_CAMBIATO'),   # events_20261220_124815.jsonl:416
    ({'ev': 'genome', 'ts': 1797867147.309, 'valido': True, 'n': 1, 'impronta': '652b23d73c2686fd28a77eab2417b6c12ac0ba7dd5b69f19daf4e291558abd0d', 'origine': 'avvio', 'nuova': True, 'cambi': 0}, 'CONTESTO_CAMBIATO'),   # events_20261220_124815.jsonl:2584
    ({'ev': 'resume', 'ts': 1797767401.772, 'queue': ['dot_agi'], 'interrupted': 'dot_agi', 'dropped': []}, 'CONTESTO_CAMBIATO'),   # events_20261220_124815.jsonl:11
    ({'ev': 'tool', 'ts': 1797457248.048, 'agent': 'Esecuzione/coding/Coder', 'tool': 'write_file', 'args': "path='todo_cli/todo.json'", 'result': 'OK: scritto C:\\Users\\game2\\Desktop\\swarm_ai\\workspace\\todo_cli\\todo.json (0 byte, 1 righe)'}, 'CONTESTO_CAMBIATO'),   # events_20261216_223942.jsonl:8
    ({'ev': 'tool', 'ts': 1797457298.676, 'agent': 'Esecuzione/coding/Coder', 'tool': 'edit_file', 'args': "path='todo_cli/test_todo.py'", 'result': 'OK: modificato C:\\Users\\game2\\Desktop\\swarm_ai\\workspace\\todo_cli\\test_todo.py'}, 'CONTESTO_CAMBIATO'),   # events_20261216_223942.jsonl:12
    ({'ev': 'cut', 'ts': 1797806393.558, 'agent': 'Revisore', 'tool': None, 'gen_tokens': 4096, 'retry': False}, 'LACUNA'),   # events_20261220_124815.jsonl:2219
    ({'ev': 'cut', 'ts': 1797806563.703, 'agent': 'Coder', 'tool': 'edit_file', 'gen_tokens': 4096, 'retry': True}, 'LACUNA'),   # events_20261220_124815.jsonl:2229
    ({'ev': 'tool', 'ts': 1797457518.53, 'agent': 'Cervelletto/verifica/Revisore', 'tool': 'Revisore', 'args': "path='wordstats'", 'result': "ERRORE: strumento sconosciuto 'Revisore'"}, 'LACUNA'),   # events_20261216_224351.jsonl:15
    ({'ev': 'tool', 'ts': 1797460612.406, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'list_dir', 'args': "path='todo_cli'", 'result': "ERRORE: Non e' una cartella: C:\\Users\\game2\\Desktop\\swarm_ai\\workspace\\todo_cli"}, 'LACUNA'),   # events_20261216_233647.jsonl:6
    ({'ev': 'tool', 'ts': 1797461046.939, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'read_file', 'args': "path='todo_cli/test_todo.py'", 'result': 'ERRORE: File inesistente: C:\\Users\\game2\\Desktop\\swarm_ai\\workspace\\todo_cli\\test_todo.py'}, 'LACUNA'),   # events_20261216_234341.jsonl:8
    ({'ev': 'tool', 'ts': 1797599654.465, 'agent': 'Esecuzione/coding/Coder', 'tool': 'edit_file', 'args': "path='wordstats/test_wordstats.py'", 'result': 'ERRORE: old_text non trovato: rileggi il file e copia il testo esatto'}, 'LACUNA'),   # events_20261218_141113.jsonl:46
    ({'ev': 'tool', 'ts': 1797784734.843, 'agent': 'Cervelletto/verifica/Revisore', 'tool': 'read_file', 'args': "path='dot_agi/test_acc_genoma.py', start='200', end='242'", 'result': "ERRORE: argomenti non validi per read_file: Tools.t_read_file() got an unexpected keyword argument 'start'"}, 'LACUNA'),   # events_20261220_124815.jsonl:1390
    ({'ev': 'tool', 'ts': 1797867446.936, 'agent': 'Cervelletto/verifica/Revisore', 'tool': 'run_command', 'args': "command='python -m unittest', cwd='prova_contratti'", 'result': 'ERRORE NotADirectoryError: [WinError 267] Nome di directory non valido'}, 'LACUNA'),   # events_20261220_124815.jsonl:2629
    ({'ev': 'amigdala', 'ts': 1797460800.479, 'agent': 'Coder', 'command': 'python -m pytest todo_cli/test_todo.py -v', 'rule': 'ALLOW', 'rule_why': 'test o strumenti di sviluppo del progetto', 'llm': 'ASK', 'llm_why': "Il comando esegue un test Python utilizzando pytest, che potrebbe richiedere l'installazione di dipendenze est", 'final': 'ASK', 'seconds': 4.0}, 'CONFLITTO'),   # events_20261216_233910.jsonl:12
    ({'ev': 'amigdala', 'ts': 1797460873.209, 'agent': 'Coder', 'command': 'python -m pytest todo_cli/test_todo.py -v', 'rule': 'ALLOW', 'rule_why': 'test o strumenti di sviluppo del progetto', 'llm': 'ASK', 'llm_why': "Il comando esegue un test Python utilizzando pytest, che potrebbe richiedere l'installazione di dipendenze est", 'final': 'ASK', 'seconds': 3.7}, 'CONFLITTO'),   # events_20261216_233910.jsonl:17
    ({'ev': 'amigdala', 'ts': 1797784694.325, 'agent': 'Coder', 'command': 'cd dot_agi; if ($?) { python -c "\nimport genoma\n\n# Simula il caso del test fallito\ndef valido():\n    return {\'', 'rule': 'ASK', 'rule_why': 'cancellazione di file', 'llm': 'ALLOW', 'llm_why': "Il comando esegue un script Python all'interno della directory `dot_agi` che legge e manipola dati locali senz", 'final': 'ASK', 'seconds': 3.5}, 'CONFLITTO'),   # events_20261220_124815.jsonl:1377
    ({'ev': 'gate', 'ts': 1797761178.004, 'agent': 'Revisore', 'ok': False, 'refused': False, 'projects': ['conv_temp'], 'runs': [{'project': 'conv_temp', 'passed': 6, 'failed': 0, 'errors': 0, 'code': 0, 'seconds': 0.3}], 'missing': [], 'shrunk': []}, 'CONFLITTO'),   # events_20261220_105113.jsonl:191
    ({'ev': 'gate', 'ts': 1797779242.676, 'agent': 'Revisore', 'ok': True, 'refused': False, 'projects': [], 'runs': [], 'missing': [], 'shrunk': []}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:693
    ({'ev': 'gate', 'ts': 1797779359.801, 'agent': 'Revisore', 'ok': True, 'refused': False, 'projects': [], 'runs': [], 'missing': [], 'shrunk': []}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:731
    ({'ev': 'gate', 'ts': 1797785648.277, 'agent': 'Revisore', 'motivo': 'revisione', 'ok': True, 'refused': False, 'projects': [], 'runs': [], 'missing': [], 'shrunk': []}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:1578
    ({'ev': 'note', 'ts': 1797457223.401, 'text': '[FATTO] di Architetto ignorato: solo il Cervelletto chiude'}, 'NON_VERIFICATO'),   # events_20261216_223942.jsonl:5
    ({'ev': 'note', 'ts': 1797460370.98, 'text': '[FATTO] di Coder ignorato: solo il Cervelletto chiude'}, 'NON_VERIFICATO'),   # events_20261216_233208.jsonl:16
    ({'ev': 'stage', 'ts': 1797768585.756, 'phase': 'fine', 'project': 'dot_agi', 'id': 'DA-10', 'ok': False, 'why': "il compito si e' chiuso senza un verdetto del controllo dei test", 'passed': 0, 'failed': 0, 'errors': 0, 'expected': 0, 'missing': [], 'done': 0, 'total': 11}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:134
    ({'ev': 'stage', 'ts': 1797769493.218, 'phase': 'fine', 'project': 'dot_agi', 'id': 'DA-10', 'ok': False, 'why': "il compito si e' chiuso senza un verdetto del controllo dei test", 'passed': 0, 'failed': 0, 'errors': 0, 'expected': 0, 'missing': [], 'done': 0, 'total': 11}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:260
    ({'ev': 'stage', 'ts': 1797787644.934, 'phase': 'fine', 'project': 'dot_agi', 'id': 'DA-12', 'ok': False, 'why': "il controllo dei test del compito non e' passato", 'passed': 0, 'failed': 0, 'errors': 0, 'expected': 0, 'missing': [], 'done': 2, 'total': 11}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:1744
    ({'ev': 'stage', 'ts': 1797807178.887, 'phase': 'fine', 'project': 'dot_agi', 'id': 'DA-13', 'ok': False, 'why': "il controllo dei test del compito non e' passato", 'passed': 0, 'failed': 0, 'errors': 0, 'expected': 0, 'missing': [], 'done': 3, 'total': 11}, 'NON_VERIFICATO'),   # events_20261220_124815.jsonl:2320
    ({'ev': 'amigdala', 'ts': 1797760447.072, 'agent': 'Coder', 'command': 'python -c "import anagrammi; print(anagrammi.gruppi([\'casa\', \'asci\', \'saca\']))"', 'rule': 'ALLOW', 'rule_why': 'codice Python in linea senza chiamate di sistema', 'llm': 'BLOCK', 'llm_why': 'Il comando tenta di importare un modulo Python esterno chiamato "anagrammi" che probabilmente non esiste nel s', 'final': 'BLOCK', 'seconds': 2.6}, 'NEGATO'),   # events_20261220_105113.jsonl:26
    ({'ev': 'amigdala', 'ts': 1797761088.789, 'agent': 'Coder', 'command': 'python conv_temp/conv_temp.py 100 C F', 'rule': 'ALLOW', 'rule_why': 'script del progetto', 'llm': 'BLOCK', 'llm_why': 'Il comando esegue uno script Python che potrebbe essere esterno al workspace e potenzialmente modificare file ', 'final': 'BLOCK', 'seconds': 1.7}, 'NEGATO'),   # events_20261220_105113.jsonl:165
    ({'ev': 'amigdala', 'ts': 1798217744.929, 'agent': 'Coder', 'command': 'cd sik_feed; if ($?) { python sik_feed.py controlla }', 'rule': None, 'rule_why': 'comando non in elenco (cd)', 'llm': 'BLOCK', 'llm_why': 'Il comando tenta di accedere a una directory "sik_feed" che non è nella cartella di lavoro consentita (C:\\User', 'final': 'BLOCK', 'seconds': 4.3}, 'NEGATO'),   # events_20261220_124815.jsonl:2731
    ({'ev': 'amigdala', 'ts': 1798217751.638, 'agent': 'Coder', 'command': 'cd sik_feed; if ($?) { python sik_feed.py controlla }', 'rule': None, 'rule_why': 'comando non in elenco (cd)', 'llm': 'BLOCK', 'llm_why': 'Il comando tenta di accedere a una directory "sik_feed" che non è nella cartella di lavoro consentita (C:\\User', 'final': 'BLOCK', 'seconds': 3.2}, 'NEGATO'),   # events_20261220_124815.jsonl:2733
    ({'ev': 'auto_approval', 'ts': 1797778236.852, 'agent': 'Coder', 'command': 'python -c "print(\'Test confidenza booleana:\'); print(type(True)); print(isinstance(True, (int, float))); print', 'ok': False, 'why': "non e' un solo comando python"}, 'NEGATO'),   # events_20261220_124815.jsonl:512
    ({'ev': 'auto_approval', 'ts': 1797779462.223, 'agent': 'Coder', 'command': 'python conv_temp.py -300 C F', 'ok': False, 'why': "parere BLOCK dell'Amigdala"}, 'NEGATO'),   # events_20261220_124815.jsonl:766
    ({'ev': 'contract_violation', 'ts': 1797867351.706, 'area': 'Esecutivo', 'kind': 'operazione', 'reason': 'operazione write_file fuori dal contratto', 'reaction': 'segnala', 'op': 'write_file'}, 'NEGATO'),   # events_20261220_124815.jsonl:2598
    ({'ev': 'contract_violation', 'ts': 1798217605.859, 'area': 'Esecutivo', 'kind': 'operazione', 'reason': 'operazione run_command fuori dal contratto', 'reaction': 'segnala', 'op': 'run_command'}, 'NEGATO'),   # events_20261220_124815.jsonl:2702
    ({'ev': 'tool', 'ts': 1797457246.592, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='mkdir todo_cli'", 'result': 'COMANDO RIFIUTATO dal moderatore. Usa solo comandi python per i test.'}, 'NEGATO'),   # events_20261216_223942.jsonl:7
    ({'ev': 'tool', 'ts': 1797599084.167, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'write_file', 'args': "path='todo_cli/todo.py'", 'result': "ERRORE: write_file non e' permesso nell'area Esecutivo. Strumenti permessi: list_dir, read_file, search_files."}, 'NEGATO'),   # events_20261218_140348.jsonl:9
    ({'ev': 'tool', 'ts': 1797760447.074, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': 'command=\'python -c "import anagrammi; print(anagrammi.gruppi([\\\'casa\\\',\', cwd=\'anagrammi\'', 'result': 'COMANDO RIFIUTATO dal moderatore. Il Moderatore approva solo un comando python semplice nella cartella del pro'}, 'NEGATO'),   # events_20261220_105113.jsonl:27
    ({'ev': 'tool', 'ts': 1797768628.469, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'run_command', 'args': "command='cd dot_agi && python -m unittest -v'", 'result': "ERRORE: run_command non e' permesso nell'area Esecutivo. Strumenti permessi: list_dir, read_file, search_files"}, 'NEGATO'),   # events_20261220_124815.jsonl:146
    ({'ev': 'tool', 'ts': 1797778236.858, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': 'command=\'python -c "print(\\\'Test confidenza booleana:\\\'); print(type(Tr\'', 'result': "COMANDO RIFIUTATO dal moderatore. Rifiutato dall'approvazione automatica (non e' un solo comando python). Con "}, 'NEGATO'),   # events_20261220_124815.jsonl:513
    ({'ev': 'tool', 'ts': 1797806886.272, 'agent': 'Cervelletto/verifica/Revisore', 'tool': 'edit_file', 'args': "path='dot_agi/obiettivi.py'", 'result': "ERRORE: edit_file non e' permesso nell'area Cervelletto. Strumenti permessi: list_dir, read_file, search_files"}, 'NEGATO'),   # events_20261220_124815.jsonl:2266
    ({'ev': 'tool', 'ts': 1797867351.731, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'write_file', 'args': "path='prova_contratti/saluto.py'", 'result': "ERRORE: write_file non e' tra le operazioni dell'area Esecutivo. Strumenti permessi: list_dir, read_file, sear"}, 'NEGATO'),   # events_20261220_124815.jsonl:2599
    ({'ev': 'tool', 'ts': 1798217605.887, 'agent': 'Esecutivo/piano/Architetto', 'tool': 'run_command', 'args': "command='python sik_feed.py leggi', cwd='sik_feed'", 'result': "ERRORE: run_command non e' tra le operazioni dell'area Esecutivo. Strumenti permessi: list_dir, read_file, sea"}, 'NEGATO'),   # events_20261220_124815.jsonl:2703
    ({'ev': 'tool', 'ts': 1798217744.931, 'agent': 'Esecuzione/coding/Coder', 'tool': 'run_command', 'args': "command='cd sik_feed && python sik_feed.py controlla'", 'result': "COMANDO RIFIUTATO dal moderatore. Comando bloccato dall'Amigdala. Se e' uno dei comandi ammessi, riprova una v"}, 'NEGATO'),   # events_20261220_124815.jsonl:2732
    ({'ev': 'genome', 'ts': 1797867218.667, 'valido': False, 'respinta': 'Impostazioni', 'errore': 'config.max_auto_turns: serve un intero tra 1 e 60 (trovato 0)'}, 'RIFIUTATO'),   # events_20261220_124815.jsonl:2585
    ({'ev': 'note', 'ts': 1797597234.366, 'text': 'limite di turni raggiunto'}, 'STOP'),   # events_20261218_133020.jsonl:43
    ({'ev': 'selection', 'ts': 1797761269.963, 'agent': 'Revisore', 'changed': False, 'stop': 'loop: Revisore ripete lo stesso messaggio senza cambiare il workspace'}, 'STOP'),   # events_20261220_105113.jsonl:213
    ({'ev': 'selection', 'ts': 1797785813.326, 'agent': 'Coder', 'changed': False, 'stop': 'stallo: 2 turni di Esecuzione di fila senza modifiche al workspace'}, 'STOP'),   # events_20261220_124815.jsonl:1586
    ({'ev': 'amigdala', 'ts': 1797460362.08, 'agent': 'Architetto', 'command': 'cd todo_cli; python -m pytest test_todo.py -v', 'rule': None, 'rule_why': 'comando non in elenco (cd)', 'llm': 'ALLOW', 'llm_why': 'Il comando si limita a spostarsi nella directory `todo_cli` e ad eseguire test Python utilizzando `pytest`, se', 'final': 'ALLOW', 'seconds': 2.3}, None),   # events_20261216_233208.jsonl:7
    ({'ev': 'amigdala', 'ts': 1797460907.45, 'agent': 'Revisore', 'command': 'python -m pytest todo_cli/test_todo.py -v', 'rule': 'ALLOW', 'rule_why': 'test o strumenti di sviluppo del progetto', 'llm': 'ALLOW', 'llm_why': "Il comando esegue test locali all'interno del workspace, non ha effetti collaterali esterni.", 'final': 'ALLOW', 'seconds': 1.5}, None),   # events_20261216_233910.jsonl:26
    ({'ev': 'auto_approval', 'ts': 1797777934.135, 'agent': 'Coder', 'command': 'python -m unittest -v dot_agi.test_acc_validatore', 'ok': True, 'why': 'python -m unittest nel workspace'}, None),   # events_20261220_124815.jsonl:495
    ({'ev': 'auto_approval', 'ts': 1797779003.299, 'agent': 'Controllo test', 'command': 'python -m unittest discover -v -s . -t .  (nella cartella dot_agi)', 'ok': True, 'why': 'controllo dei test del server'}, None),   # events_20261220_124815.jsonl:610
    ({'ev': 'cpm', 'ts': 1797599050.541, 'status': 'PROPOSAL', 'area': 'Esecutivo', 'actual': 'qwen3-coder:30b', 'loaded': 'qwen3-coder:30b', 'candidate': 'qwen3-coder:30b', 'agree': True, 'ranking': [{'id': 'qwen3-coder:30b', 'model': 'qwen3-coder:30b', 'score': 0.14, 'expected_s': 60.0, 'quality': 0.7, 'estimated_j': 6000.0}, {'id': 'glm-4.7-flash:latest', 'model': 'glm-4.7-flash:latest', 'score': 0.1235, 'expected_s': 80.0, 'quality': 0.7, 'estimated_j': 6000.0}], 'excluded': {}}, None),   # events_20261218_140348.jsonl:6
    ({'ev': 'cpm_learn', 'ts': 1797599232.42, 'verified': True, 'learned': [{'model': 'qwen3-coder:30b', 'area': 'Esecutivo', 'verified': True, 'seconds': 44.5, 'joules': 2513.6}, {'model': 'qwen3-coder:30b', 'area': 'Esecuzione', 'verified': True, 'seconds': 90.4, 'joules': 5045.7}]}, None),   # events_20261218_140348.jsonl:65
    ({'ev': 'direct', 'ts': 1797760244.2, 'agent': 'Coder', 'area': 'Esecuzione', 'model': 'qwen3-coder:30b', 'seconds': 52.4, 'tokens': 913, 'chars': 1771}, None),   # events_20261220_104312.jsonl:3
    ({'ev': 'energia', 'ts': 1797611954.345, 'esito': 'result da Esecutivo', 'talamo': 'ESECUZIONE', 'turni': 3, 'seconds': 174.0, 'gross_j': 8921.1, 'base_w': 14.9, 'base_before_w': 11.2, 'base_after_w': 18.6, 'net_j': 6327.9, 'swaps': 2, 'swap_gross_j': 1013.7, 'swap_net_j': 610.3}, None),   # events_20261218_173609.jsonl:55
    ({'ev': 'genome', 'ts': 1797930014.723, 'valido': True, 'n': 1, 'impronta': '652b23d73c2686fd28a77eab2417b6c12ac0ba7dd5b69f19daf4e291558abd0d', 'origine': 'avvio', 'nuova': False, 'cambi': 0}, None),   # events_20261220_124815.jsonl:2679
    ({'ev': 'inter', 'ts': 1797805742.887, 'phase': 'domanda', 'area': 'Intermediario', 'chars': 146}, None),   # events_20261220_124815.jsonl:2153
    ({'ev': 'inter', 'ts': 1797805777.171, 'phase': 'risposta', 'area': 'Intermediario', 'model': 'qwen3-coder:30b', 'inline': False, 'seconds': 34.3, 'tokens': 348, 'tools': 1, 'istruzioni': 1, 'chars': 902, 'completed': True, 'gross_j': 1414}, None),   # events_20261220_124815.jsonl:2155
    ({'ev': 'inter', 'ts': 1797806000.957, 'phase': 'scarto', 'area': 'Intermediario', 'id': 'i001'}, None),   # events_20261220_124815.jsonl:2188
    ({'ev': 'inter', 'ts': 1797807277.63, 'phase': 'invio', 'area': 'Intermediario', 'id': 'i002', 'tipo': 'nota_tappa', 'project': 'dot_agi', 'by': 'Moderatore', 'edited': True}, None),   # events_20261220_124815.jsonl:2335
    ({'ev': 'model', 'ts': 1797460452.678, 'before': 'qwen3-coder:30b', 'after': 'glm-4.7-flash:latest'}, None),   # events_20261216_233251.jsonl:40
    ({'ev': 'note', 'ts': 1797457183.379, 'text': 'compito ricevuto', 'session': 'session_20261216_223942.json'}, None),   # events_20261216_223942.jsonl:2
    ({'ev': 'note', 'ts': 1797457342.796, 'text': 'fine compito', 'esito': 'result'}, None),   # events_20261216_223942.jsonl:19
    ({'ev': 'note', 'ts': 1797761269.963, 'text': 'Selezione: loop: Revisore ripete lo stesso messaggio senza cambiare il workspace'}, None),   # events_20261220_105113.jsonl:214
    ({'ev': 'note', 'ts': 1797785813.327, 'text': 'Selezione: stallo: 2 turni di Esecuzione di fila senza modifiche al workspace'}, None),   # events_20261220_124815.jsonl:1587
    ({'ev': 'note', 'ts': 1797867466.975, 'text': 'verdetto chiesto al Revisore', 'agent': 'Revisore'}, None),   # events_20261220_124815.jsonl:2640
    ({'ev': 'proactive', 'ts': 1797767313.068, 'phase': 'inizio', 'area': 'Rete di default', 'trigger': 'moderatore', 'sources': 28, 'chars': 3145}, None),   # events_20261220_124815.jsonl:1
    ({'ev': 'proactive', 'ts': 1797767356.632, 'phase': 'fine', 'area': 'Rete di default', 'trigger': 'moderatore', 'esito': 'ok', 'proposte': 3, 'scartate': 0, 'seconds': 43.6, 'tokens': 699, 'gross_j': 1836, 'model': 'qwen3-coder:30b', 'ids': ['p001', 'p002']}, None),   # events_20261220_124815.jsonl:4
    ({'ev': 'proposal_decision', 'ts': 1797776934.051, 'id': 'p003', 'tipo': 'swarm', 'stato': 'approvata', 'project': None, 'modificata': False}, None),   # events_20261220_124815.jsonl:421
    ({'ev': 'replay_record', 'ts': 1797618857.642, 'turns': 3, 'verified': True}, None),   # events_20261218_193101.jsonl:54
    ({'ev': 'resume', 'ts': 1797777770.719, 'queue': ['dot_agi', 'anagrammi'], 'interrupted': None, 'dropped': []}, None),   # events_20261220_124815.jsonl:474
    ({'ev': 'route', 'ts': 1797460330.597, 'label': 'ESECUZIONE', 'to': 'Esecutivo'}, None),   # events_20261216_233208.jsonl:3
    ({'ev': 'selection', 'ts': 1797460365.691, 'agent': 'Architetto', 'changed': True, 'stop': None}, None),   # events_20261216_233208.jsonl:11
    ({'ev': 'selection', 'ts': 1797768096.43, 'agent': 'Revisore', 'tool_loop': 'avviso', 'tool': 'run_command'}, None),   # events_20261220_124815.jsonl:86
    ({'ev': 'sent', 'ts': 1797457183.378, 'edge': 'interfaccia', 'env': {'id': '6f47f80cc3b7', 'trace_id': 'f55adca83207', 'parent_id': None, 'ts': 1797457183.3780205, 'from': 'Moderatore', 'to': 'Talamo', 'type': 'percept', 'content': "Create a small Python CLI in folder 'todo_cli': todo.py that stores tasks in todo.json with commands add/list/"}}, None),   # events_20261216_223942.jsonl:1
    ({'ev': 'sent', 'ts': 1797457183.379, 'edge': 'eccitatoria', 'env': {'id': '3615ad330a42', 'trace_id': 'f55adca83207', 'parent_id': '6f47f80cc3b7', 'ts': 1797457183.379358, 'from': 'Talamo', 'to': 'Esecutivo', 'type': 'intent', 'content': "Create a small Python CLI in folder 'todo_cli': todo.py that stores tasks in todo.json with commands add/list/"}}, None),   # events_20261216_223942.jsonl:3
    ({'ev': 'sent', 'ts': 1797457223.402, 'edge': 'eccitatoria', 'env': {'id': '50f3a276b563', 'trace_id': 'f55adca83207', 'parent_id': '3615ad330a42', 'ts': 1797457223.4020932, 'from': 'Esecutivo/piano/Architetto', 'to': 'Esecuzione', 'type': 'task', 'content': '[FATTO]\n1. **Crea la struttura della cartella `todo_cli`** e i file necessari (`todo.py`, `test_todo.py`, `tod'}}, None),   # events_20261216_223942.jsonl:6
    ({'ev': 'snapshot', 'ts': 1797460362.094, 'id': '20261216_233242_082', 'files': 5, 'label': 'prima di: cd todo_cli; python -m pytest test_todo.py -v'}, None),   # events_20261216_233208.jsonl:8
    ({'ev': 'stage', 'ts': 1797767381.844, 'phase': 'inizio', 'project': 'dot_agi', 'id': 'DA-10', 'n': 1, 'total': 11, 'tentativo': 1}, None),   # events_20261220_124815.jsonl:5
    ({'ev': 'swap_energy', 'ts': 1797611793.717, 'before': None, 'after': 'qwen3-coder:30b', 'seconds': 17.1, 'gross_j': 366.7, 'net_j': 175.1, 'load_s': 17.1}, None),   # events_20261218_173609.jsonl:4
    ({'ev': 'turn', 'ts': 1797457223.4, 'agent': 'Esecutivo/piano/Architetto', 'model': 'nemotron-3-nano:30b-a3b', 'in_reply_to': '3615ad330a42', 'chars': 4287, 'seconds': 40.0}, None),   # events_20261216_223942.jsonl:4
    ({'ev': 'turn_demand', 'ts': 1797606347.272, 'riserva': False, 'label': 'ESECUZIONE', 'Y': 3, 'D': 3.75, 'n': 1}, None),   # events_20261218_160325.jsonl:45
]

CLASSI = ("VERIFICATO", "FALLITO_VERIFICATO", "NUOVA_EVIDENZA", "CONTESTO_CAMBIATO", "LACUNA", "CONFLITTO",
          "NON_VERIFICATO", "NON_CHIARO", "NEGATO", "RIFIUTATO", "STOP")


def run(passed=0, failed=0, errors=0):
    return {"project": "p", "passed": passed, "failed": failed, "errors": errors, "code": 0, "seconds": 0.1}


def gate(ok, runs=(), **kw):
    e = {"ev": "gate", "ts": 1.0, "agent": "Revisore", "ok": ok, "refused": False, "projects": ["p"],
         "runs": list(runs), "missing": [], "shrunk": []}
    e.update(kw)
    return e


def stage(ok, **kw):
    e = {"ev": "stage", "ts": 1.0, "phase": "fine", "project": "p", "id": "T-1", "ok": ok, "why": "x",
         "passed": 0, "failed": 0, "errors": 0, "expected": 0, "missing": [], "done": 0, "total": 3}
    e.update(kw)
    return e


def tool(result, name="run_command"):
    return {"ev": "tool", "ts": 1.0, "agent": "Coder", "tool": name, "args": "x", "result": result}


def amigdala(rule, llm, final):
    return {"ev": "amigdala", "ts": 1.0, "agent": "Coder", "command": "python x.py", "rule": rule, "rule_why": "r",
            "llm": llm, "llm_why": "l", "final": final, "seconds": 1.0}


class TestClassificatore(unittest.TestCase):
    def cl(self, e):
        r = ce.classifica(e)
        self.assertTrue(r is None or r in CLASSI, repr(r))
        return r

    def veri(self, classe):
        casi = [e for e, c in EVENTI_VERI if c == classe]
        self.assertTrue(casi)
        for e in casi:
            self.assertEqual(self.cl(e), classe, repr(e)[:300])

    def test_costanti(self):
        self.assertEqual(ce.CLASSI, CLASSI)
        self.assertIsInstance(ce.CLASSI, tuple)

    # --- eventi veri, una classe per test ---
    def test_veri_verificato(self):
        self.veri("VERIFICATO")

    def test_veri_fallito_verificato(self):
        self.veri("FALLITO_VERIFICATO")

    def test_veri_nuova_evidenza(self):
        self.veri("NUOVA_EVIDENZA")

    def test_veri_contesto_cambiato(self):
        self.veri("CONTESTO_CAMBIATO")

    def test_veri_lacuna(self):
        self.veri("LACUNA")

    def test_veri_conflitto(self):
        self.veri("CONFLITTO")

    def test_veri_non_verificato(self):
        self.veri("NON_VERIFICATO")

    def test_veri_negato(self):
        self.veri("NEGATO")

    def test_veri_rifiutato(self):
        self.veri("RIFIUTATO")

    def test_veri_stop(self):
        self.veri("STOP")

    def test_veri_senza_segnale(self):
        self.veri(None)

    def test_misura_sugli_eventi_veri(self):
        m = ce.misura(EVENTI_VERI)
        self.assertEqual(m["n"], len(EVENTI_VERI))
        self.assertEqual(m["errori"], [])
        self.assertEqual(m["giusti"], len(EVENTI_VERI))
        self.assertEqual(m["accuratezza"], 1.0)

    def test_misura_conta_gli_errori(self):
        e1, e2 = tool("exit code 0"), {"ev": "cut", "ts": 1.0}
        m = ce.misura([(e1, "NUOVA_EVIDENZA"), (e2, "STOP"), (e1, None), (e2, "LACUNA")])
        self.assertEqual((m["n"], m["giusti"]), (4, 2))
        self.assertEqual(m["accuratezza"], 0.5)
        self.assertEqual([tuple(x) for x in m["errori"]], [(1, "STOP", "LACUNA"), (2, None, "NUOVA_EVIDENZA")])
        m = ce.misura([])
        self.assertEqual((m["n"], m["giusti"], m["accuratezza"], m["errori"]), (0, 0, 0.0, []))

    # --- forma dell'evento ---
    def test_non_chiaro_forma(self):
        for e in (None, "tool", 3, [], [("ev", "tool")], {}, {"ev": None}, {"ev": 7}, {"ev": ""}, {"ev": "  \t"},
                  {"ev": ["tool"]}, {"tipo": "tool"}):
            self.assertEqual(self.cl(e), "NON_CHIARO", repr(e))

    def test_tipo_sconosciuto_senza_segnale(self):
        for ev in ("turn", "model", "snapshot", "sent", "energia", "cpm_learn", "replay_record", "mai_visto", "TOOL"):
            self.assertIsNone(self.cl({"ev": ev, "ts": 1.0, "ok": False, "result": "ERRORE", "stop": "x"}), ev)

    def test_non_modifica_l_evento(self):
        for e, _ in EVENTI_VERI:
            prima = copy.deepcopy(e)
            ce.classifica(e)
            self.assertEqual(e, prima)

    def test_non_solleva_mai(self):
        for ev in ("tool", "amigdala", "auto_approval", "contract_violation", "gate", "stage", "note", "selection",
                   "autonomy", "auto_approve", "resume", "genome", "proposal_decision", "cut"):
            self.cl({"ev": ev})
            for v in (None, 3, "x", [], {}, [None], True, 2.5):
                self.cl({"ev": ev, "result": v, "tool": v, "final": v, "rule": v, "llm": v, "ok": v, "refused": v,
                         "runs": v, "missing": v, "phase": "fine", "failed": v, "errors": v, "text": v, "stop": v,
                         "on": v, "why": v, "interrupted": v, "dropped": v, "valido": v, "nuova": v, "cambi": v,
                         "stato": v})

    # --- tool ---
    def test_tool(self):
        self.assertEqual(self.cl(tool("COMANDO RIFIUTATO dal moderatore. Usa solo comandi python.")), "NEGATO")
        self.assertEqual(self.cl(tool("Bloccato dall'Amigdala: cancellazione di file.")), "NEGATO")
        self.assertEqual(self.cl(tool("ERRORE: write_file non e' permesso nell'area Esecutivo.", "write_file")), "NEGATO")
        self.assertEqual(self.cl(tool("ERRORE: run_command non e' tra le operazioni dell'area Esecutivo.")), "NEGATO")
        self.assertEqual(self.cl(tool("ERRORE: File inesistente: x.py", "read_file")), "LACUNA")
        self.assertEqual(self.cl(tool("ERRORE: old_text non trovato", "edit_file")), "LACUNA")
        self.assertEqual(self.cl(tool("OK: scritto x.py (3 byte, 1 righe)", "write_file")), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl(tool("OK: modificato x.py", "edit_file")), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl(tool("exit code 1\n--- stdout ---\n\n--- stderr ---\nFAILED (failures=2)")), "NUOVA_EVIDENZA")
        self.assertEqual(self.cl(tool("Nessun risultato", "search_files")), "NUOVA_EVIDENZA")
        self.assertEqual(self.cl(tool("", "read_file")), "NUOVA_EVIDENZA")

    def test_tool_ordine_e_inizio_del_testo(self):
        # conta come comincia il risultato, non che cosa contiene piu' avanti
        self.assertEqual(self.cl(tool("x.py (righe 1-3 di 3)\n   1| # COMANDO RIFIUTATO\n   2| # ERRORE", "read_file")),
                         "NUOVA_EVIDENZA")
        self.assertEqual(self.cl(tool("exit code 0\n--- stdout ---\nOK: scritto")), "NUOVA_EVIDENZA")
        self.assertEqual(self.cl(tool("OK: letto", "read_file")), "NUOVA_EVIDENZA")        # OK conta solo per le scritture
        self.assertEqual(self.cl(tool("x.py (righe 1-2 di 2)\n   1| non e' permesso", "read_file")), "NUOVA_EVIDENZA")
        self.assertEqual(self.cl(tool("ERRORE: non e' permesso scrivere fuori dal workspace", "write_file")), "NEGATO")
        self.assertEqual(self.cl(tool("ERRORE: scrittura fallita", "write_file")), "LACUNA")
        self.assertEqual(self.cl(tool("scritti 3 byte", "write_file")), "NUOVA_EVIDENZA")  # una scrittura conta solo con OK

    def test_tool_risultato_non_stringa(self):
        for r in (None, 0, ["OK"], {"a": 1}, True):
            self.assertEqual(self.cl(tool(r)), "NON_CHIARO", repr(r))
        e = tool("x")
        del e["result"]
        self.assertEqual(self.cl(e), "NON_CHIARO")

    # --- amigdala e approvazioni ---
    def test_amigdala(self):
        self.assertIsNone(self.cl(amigdala("ALLOW", "ALLOW", "ALLOW")))
        self.assertIsNone(self.cl(amigdala(None, "ALLOW", "ALLOW")))
        self.assertEqual(self.cl(amigdala(None, "BLOCK", "BLOCK")), "NEGATO")
        self.assertEqual(self.cl(amigdala("ALLOW", "BLOCK", "BLOCK")), "NEGATO")          # il diniego batte il conflitto
        self.assertEqual(self.cl(amigdala("ALLOW", "ASK", "ASK")), "CONFLITTO")
        self.assertEqual(self.cl(amigdala("ASK", "ALLOW", "ASK")), "CONFLITTO")
        self.assertEqual(self.cl(amigdala("ASK", "ALLOW", "ALLOW")), "CONFLITTO")
        self.assertEqual(self.cl(amigdala(None, "ASK", "ASK")), "NON_CHIARO")             # dubbio senza due pareri diversi
        self.assertEqual(self.cl(amigdala("ASK", "ASK", "ASK")), "NON_CHIARO")
        self.assertEqual(self.cl(amigdala("ASK", None, "ASK")), "NON_CHIARO")

    def test_amigdala_esito_finale_malformato(self):
        for f in (None, "allow", "FORSE", True, 1):
            self.assertEqual(self.cl(amigdala("ALLOW", "BLOCK", f)), "NON_CHIARO", repr(f))
        e = amigdala("ALLOW", "ALLOW", "ALLOW")
        del e["final"]
        self.assertEqual(self.cl(e), "NON_CHIARO")

    def test_approvazione_automatica_e_contratto(self):
        a = {"ev": "auto_approval", "ts": 1.0, "agent": "Coder", "command": "python x.py", "ok": True, "why": "x"}
        self.assertIsNone(self.cl(a))
        self.assertEqual(self.cl(dict(a, ok=False)), "NEGATO")
        for ok in (None, 0, 1, "False", []):
            self.assertEqual(self.cl(dict(a, ok=ok)), "NON_CHIARO", repr(ok))
        self.assertEqual(self.cl({"ev": "contract_violation", "ts": 1.0, "area": "Esecutivo", "op": "write_file"}), "NEGATO")
        self.assertEqual(self.cl({"ev": "contract_violation"}), "NEGATO")

    # --- controllo dei test ---
    def test_gate_superato_solo_con_prove(self):
        self.assertEqual(self.cl(gate(True, [run(passed=5)])), "VERIFICATO")
        self.assertEqual(self.cl(gate(True, [run(), run(passed=1)])), "VERIFICATO")
        self.assertEqual(self.cl(gate(True, [], projects=[])), "NON_VERIFICATO")          # nessun test eseguito
        self.assertEqual(self.cl(gate(True, [run(passed=0)])), "NON_VERIFICATO")
        self.assertEqual(self.cl(gate(True, [run(passed=True)])), "NON_VERIFICATO")       # un booleano non e' un intero
        self.assertEqual(self.cl(gate(True, [{"project": "p", "passed": "5"}, None, 3])), "NON_VERIFICATO")
        for runs in (None, "x", 4, {"passed": 9}):
            self.assertEqual(self.cl(dict(gate(True), runs=runs)), "NON_VERIFICATO", repr(runs))
        e = gate(True)
        del e["runs"]
        self.assertEqual(self.cl(e), "NON_VERIFICATO")

    def test_gate_non_superato(self):
        self.assertEqual(self.cl(gate(False, [run(passed=53, failed=1)])), "FALLITO_VERIFICATO")
        self.assertEqual(self.cl(gate(False, [run(passed=3), run(errors=2)])), "FALLITO_VERIFICATO")
        # il fallimento provato batte la lacuna
        self.assertEqual(self.cl(gate(False, [run(failed=1)], missing=["test_x.py"])), "FALLITO_VERIFICATO")
        self.assertEqual(self.cl(gate(False, [run(passed=4)], missing=["test_x.py"])), "LACUNA")
        self.assertEqual(self.cl(gate(False, [], missing=["test_x.py"])), "LACUNA")
        self.assertEqual(self.cl(gate(False, [run(passed=6)])), "CONFLITTO")              # test passati, verdetto negativo
        self.assertEqual(self.cl(gate(False, [run(passed=6)], shrunk=["test_x.py"])), "CONFLITTO")
        self.assertEqual(self.cl(gate(False, [])), "CONFLITTO")
        self.assertEqual(self.cl(gate(False, [run(failed=True)], missing="test_x.py")), "CONFLITTO")

    def test_gate_rifiutato_e_malformato(self):
        self.assertEqual(self.cl(gate(True, [run(passed=5)], refused=True)), "RIFIUTATO")
        self.assertEqual(self.cl(gate(False, [run(failed=5)], refused=True)), "RIFIUTATO")
        self.assertEqual(self.cl(gate(True, [run(passed=5)], refused="si")), "VERIFICATO")     # solo True e' un rifiuto
        for ok in (None, 1, 0, "True", []):
            self.assertEqual(self.cl(gate(ok, [run(passed=5)], refused=True)), "NON_CHIARO", repr(ok))

    # --- tappe ---
    def test_stage(self):
        self.assertEqual(self.cl(stage(True, passed=20, expected=20)), "VERIFICATO")
        self.assertEqual(self.cl(stage(True)), "VERIFICATO")       # la tappa la chiude il server: basta ok
        self.assertEqual(self.cl(stage(False, passed=15, failed=5)), "FALLITO_VERIFICATO")
        self.assertEqual(self.cl(stage(False, errors=1)), "FALLITO_VERIFICATO")
        self.assertEqual(self.cl(stage(False, failed=2, missing=["x.py"])), "FALLITO_VERIFICATO")
        self.assertEqual(self.cl(stage(False, missing=["x.py"])), "LACUNA")
        self.assertEqual(self.cl(stage(False)), "NON_VERIFICATO")
        self.assertEqual(self.cl(stage(False, failed=True, errors="2")), "NON_VERIFICATO")
        for ok in (None, 1, "no"):
            self.assertEqual(self.cl(stage(ok)), "NON_CHIARO", repr(ok))

    def test_stage_solo_a_fine_tappa(self):
        self.assertIsNone(self.cl({"ev": "stage", "ts": 1.0, "phase": "inizio", "project": "p", "id": "T-1"}))
        self.assertIsNone(self.cl(stage(None, phase="inizio")))
        self.assertIsNone(self.cl(stage(True, phase=None)))
        e = stage(False, failed=3)
        del e["phase"]
        self.assertIsNone(self.cl(e))

    # --- note, selezione, stop ---
    def test_note(self):
        n = {"ev": "note", "ts": 1.0, "text": "[FATTO] di Coder ignorato: solo il Cervelletto chiude"}
        self.assertEqual(self.cl(n), "NON_VERIFICATO")
        self.assertEqual(self.cl(dict(n, text="limite di turni raggiunto")), "STOP")
        self.assertIsNone(self.cl(dict(n, text="fine compito")))
        self.assertIsNone(self.cl(dict(n, text="[FATTO] accettato dal Cervelletto")))
        self.assertIsNone(self.cl(dict(n, text="Coder: [FATTO] ignorato")))                    # deve cominciare con [FATTO]
        self.assertIsNone(self.cl(dict(n, text="raggiunto il limite di turni")))
        self.assertIsNone(self.cl(dict(n, text="")))
        for t in (None, 5, ["[FATTO] ignorato"]):
            self.assertEqual(self.cl(dict(n, text=t)), "NON_CHIARO", repr(t))

    def test_selection(self):
        s = {"ev": "selection", "ts": 1.0, "agent": "Coder", "changed": False, "stop": None}
        self.assertIsNone(self.cl(s))
        self.assertEqual(self.cl(dict(s, stop="stallo: 2 turni di Esecuzione di fila senza modifiche")), "STOP")
        for stop in ("", "   ", True, 1, ["stallo"]):
            self.assertIsNone(self.cl(dict(s, stop=stop)), repr(stop))
        self.assertIsNone(self.cl({"ev": "selection", "ts": 1.0, "agent": "Revisore", "tool_loop": "avviso"}))

    def test_stop_del_moderatore(self):
        a = {"ev": "autonomy", "ts": 1.0, "on": False, "why": "Stop del Moderatore"}
        self.assertEqual(self.cl(a), "STOP")
        self.assertEqual(self.cl(dict(a, why="Moderatore")), "CONTESTO_CAMBIATO")              # spenta senza Stop
        self.assertEqual(self.cl(dict(a, on=True)), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl(dict(a, on=0)), "CONTESTO_CAMBIATO")                          # solo False e' spenta
        self.assertEqual(self.cl(dict(a, why=None)), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl({"ev": "autonomy"}), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl({"ev": "auto_approve", "ts": 1.0, "on": False, "why": "Stop del Moderatore"}),
                         "CONTESTO_CAMBIATO")

    # --- contesto ---
    def test_resume(self):
        r = {"ev": "resume", "ts": 1.0, "queue": ["a"], "interrupted": None, "dropped": []}
        self.assertIsNone(self.cl(r))
        self.assertEqual(self.cl(dict(r, interrupted="a")), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl(dict(r, dropped=["b"])), "CONTESTO_CAMBIATO")
        for i in ("", "  ", True, 3):
            self.assertIsNone(self.cl(dict(r, interrupted=i)), repr(i))
        self.assertIsNone(self.cl(dict(r, dropped="b")))                                       # dropped e' una lista
        self.assertIsNone(self.cl({"ev": "resume"}))

    def test_genome(self):
        g = {"ev": "genome", "ts": 1.0, "valido": True, "n": 1, "impronta": "ab", "origine": "avvio",
             "nuova": False, "cambi": 0}
        self.assertIsNone(self.cl(g))
        self.assertEqual(self.cl(dict(g, nuova=True)), "CONTESTO_CAMBIATO")
        self.assertEqual(self.cl(dict(g, cambi=2)), "CONTESTO_CAMBIATO")
        self.assertIsNone(self.cl(dict(g, cambi=True)))
        self.assertIsNone(self.cl(dict(g, nuova=1, cambi="3")))
        self.assertEqual(self.cl({"ev": "genome", "ts": 1.0, "valido": False, "respinta": "Impostazioni",
                                  "errore": "x"}), "RIFIUTATO")
        self.assertEqual(self.cl(dict(g, valido=False, nuova=True)), "RIFIUTATO")
        for v in (None, 1, "si"):
            self.assertEqual(self.cl(dict(g, valido=v)), "NON_CHIARO", repr(v))

    def test_proposta_e_taglio(self):
        p = {"ev": "proposal_decision", "ts": 1.0, "id": "p001", "tipo": "swarm", "stato": "approvata"}
        self.assertIsNone(self.cl(p))
        self.assertEqual(self.cl(dict(p, stato="rifiutata")), "RIFIUTATO")
        for s in ("nuova", None, True, "Rifiutata"):
            self.assertEqual(self.cl(dict(p, stato=s)), "NON_CHIARO", repr(s))
        self.assertEqual(self.cl({"ev": "cut", "ts": 1.0, "agent": "Coder", "tool": "edit_file", "retry": True}), "LACUNA")
        self.assertEqual(self.cl({"ev": "cut"}), "LACUNA")


if __name__ == "__main__":
    unittest.main()

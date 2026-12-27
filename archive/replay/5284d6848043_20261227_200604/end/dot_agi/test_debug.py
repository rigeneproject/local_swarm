import genoma

# Test per capire il problema della versione True
g = {'versione': True, 'identita': 'test', 'obiettivi': {'G0': ['a'], 'G1': ['b']}, 'limiti': {'max_profondita': 1, 'max_tentativi': 1, 'max_passi': 1}, 'permessi': []}
print('Test versione True:', genoma.valida(g))

# Test per capire il problema degli obiettivi
g2 = {'versione': 1, 'identita': 'test', 'obiettivi': {'G0': 'testo', 'G1': ['b']}, 'limiti': {'max_profondita': 1, 'max_tentativi': 1, 'max_passi': 1}, 'permessi': []}
print('Test obiettivi stringa:', genoma.valida(g2))

# Test per capire il problema dei limiti
g3 = {'versione': 1, 'identita': 'test', 'obiettivi': {'G0': ['a'], 'G1': ['b']}, 'limiti': {'max_profondita': True, 'max_tentativi': 1, 'max_passi': 1}, 'permessi': []}
print('Test limiti booleano:', genoma.valida(g3))
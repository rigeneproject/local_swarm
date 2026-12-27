import genoma

def valido():
    return {"versione": 1, "identita": "swarm cerebrale locale",
            "obiettivi": {"G0": ["non superare i limiti dati dal Moderatore"], "G1": ["imparare dai propri errori"]},
            "limiti": {"max_profondita": 3, "max_tentativi": 2, "max_passi": 50},
            "permessi": ["leggi_file"]}

# Test che dovrebbe passare
g = valido()
print('Test genoma valido:', genoma.valida(g) == [])

# Test versione booleana (dovrebbe fallire)
g['versione'] = True
print('Test versione booleana:', 'versione' in genoma.valida(g))

# Test obiettivi con G0 come stringa (dovrebbe fallire)
g = valido()
g['obiettivi']['G0'] = 'stringa'
print('Test obiettivi G0 stringa:', 'G0' in genoma.valida(g))

# Test limiti booleano (dovrebbe fallire)
g = valido()
g['limiti']['max_profondita'] = True
print('Test limiti booleano:', 'max_profondita' in genoma.valida(g))

# Test obiettivi con chiave mancante
g = valido()
del g["obiettivi"]["G1"]
print('Test obiettivi chiave mancante G1:', 'obiettivi' in genoma.valida(g))
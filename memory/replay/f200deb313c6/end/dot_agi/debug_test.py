import genoma

def valido():
    return {"versione": 1, "identita": "swarm cerebrale locale",
            "obiettivi": {"G0": ["non superare i limiti dati dal Moderatore"], "G1": ["imparare dai propri errori"]},
            "limiti": {"max_profondita": 3, "max_tentativi": 2, "max_passi": 50},
            "permessi": ["leggi_file"]}

# Test per capire cosa succede
g = valido()
print("Genoma originale:")
print(g)
print()

print("Errore con G1 cancellato:")
del g["obiettivi"]["G1"]
print(g)
errors = genoma.valida(g)
print("Errori:", errors)
print()

# Test con G0 cancellato
g2 = valido()
del g2["obiettivi"]["G0"]
print("Errore con G0 cancellato:")
print(g2)
errors2 = genoma.valida(g2)
print("Errori:", errors2)
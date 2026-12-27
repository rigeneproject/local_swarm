import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import registro_eventi as reg
    print("Modulo importato correttamente")
    print("GENESI:", reg.GENESI)
    print("Test impronta:", reg.impronta(reg.GENESI, 1, {"test": "valore"}))
except Exception as e:
    print("Errore:", e)
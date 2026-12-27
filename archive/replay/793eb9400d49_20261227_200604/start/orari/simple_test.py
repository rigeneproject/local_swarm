import sys
import os
sys.path.insert(0, os.getcwd())

# Importa il modulo come fa il test
from orari import in_minuti

try:
    result = in_minuti("90m")
    print(f"SUCCESS: in_minuti('90m') = {result}")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
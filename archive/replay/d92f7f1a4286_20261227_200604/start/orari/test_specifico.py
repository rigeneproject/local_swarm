import sys
sys.path.insert(0, '.')

from orari import in_minuti

# Testiamo il caso specifico che fallisce
try:
    result = in_minuti("90m")
    print(f"in_minuti('90m') = {result}")
except Exception as e:
    print(f"Errore con '90m': {e}")

# Testiamo altri casi
test_cases = ["90m", "1h 30m", "2h", "1h30m", "1:30"]
for case in test_cases:
    try:
        result = in_minuti(case)
        print(f"in_minuti('{case}') = {result}")
    except Exception as e:
        print(f"Errore con '{case}': {e}")
import re

# Testiamo la regex
testo = "90m"
pattern = r'^\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*$'

print(f"Testo: {testo}")
print(f"Pattern: {pattern}")

match = re.match(pattern, testo)
if match:
    print("Match trovato!")
    print(f"group(1): {match.group(1)}")
    print(f"group(2): {match.group(2)}")
    print(f"groups(): {match.groups()}")
else:
    print("Nessun match")

# Testiamo anche altri casi
test_cases = ["90m", "1h 30m", "2h", "1h30m", "1:30"]
for case in test_cases:
    match = re.match(pattern, case)
    print(f"{case}: {match is not None}")
import re

testo = "90m"
print(f"Testo: {testo}")

# Prova il formato con spazi o solo minuti: "90m", "1h 30m", "2h"
match = re.match(r'^\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*$', testo)
print(f"Match: {match}")
if match:
    print(f"group(1): {match.group(1)}")
    print(f"group(2): {match.group(2)}")
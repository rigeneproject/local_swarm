import subprocess
import sys

# Eseguo i test
result = subprocess.run([sys.executable, "run_tests.py"], 
                       capture_output=True, text=True)

print(result.stdout)
print(result.stderr)

sys.exit(result.returncode)

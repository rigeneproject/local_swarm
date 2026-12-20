import subprocess
import sys

print("Esecuzione dei test...")
result = subprocess.run([sys.executable, "run_tests.py"], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
sys.exit(result.returncode)

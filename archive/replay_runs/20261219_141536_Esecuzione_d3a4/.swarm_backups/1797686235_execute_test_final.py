import subprocess
import sys

print("Esecuzione finale dei test...")
result = subprocess.run([sys.executable, "run_pytest.py"], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
sys.exit(result.returncode)

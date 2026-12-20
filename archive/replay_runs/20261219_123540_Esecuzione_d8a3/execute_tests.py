import subprocess
import sys

# Esegue i test
result = subprocess.run(
    [sys.executable, "run_tests.py"],
    capture_output=True,
    text=True,
    cwd="."
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print(f"\nReturn code: {result.returncode}")

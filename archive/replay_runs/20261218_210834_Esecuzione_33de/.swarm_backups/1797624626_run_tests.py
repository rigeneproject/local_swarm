import subprocess
import sys

# Eseguo i test con unittest
result = subprocess.run([sys.executable, "-m", "unittest", "todo_cli.test_todo"], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print(f"\nReturn code: {result.returncode}")

sys.exit(result.returncode)
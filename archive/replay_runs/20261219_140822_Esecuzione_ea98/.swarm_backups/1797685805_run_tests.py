import subprocess
import sys

# Esegui i test con pytest
result = subprocess.run([sys.executable, "-m", "pytest", "todo_cli/test_todo.py", "-v"], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print(f"\nReturn code: {result.returncode}")

sys.exit(result.returncode)

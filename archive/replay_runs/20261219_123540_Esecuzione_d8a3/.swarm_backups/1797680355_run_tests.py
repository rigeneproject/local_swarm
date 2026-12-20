import subprocess
import sys

# Esegue i test direttamente
result = subprocess.run(
    [sys.executable, "-m", "pytest", "todo_cli/test_todo.py", "-v"],
    capture_output=True,
    text=True,
    cwd="."
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print(f"\nReturn code: {result.returncode}")

import subprocess
import sys

print("Esecuzione: python -m pytest todo_cli/test_todo.py -v")
result = subprocess.run([sys.executable, "-m", "pytest", "todo_cli/test_todo.py", "-v"], capture_output=True, text=True)
print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)
sys.exit(result.returncode)

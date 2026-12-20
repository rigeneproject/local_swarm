import subprocess
import sys

# Eseguo i test
result = subprocess.run([sys.executable, "-m", "pytest", "todo_cli/test_todo.py", "-v"], 
                       capture_output=True, text=True)

print(result.stdout)
print(result.stderr)

sys.exit(result.returncode)

import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", "todo_cli/test_todo.py", "-v", "-s", "--tb=short", "-x", "--no-header", "-W", "ignore::DeprecationWarning", "--color=yes"],
    capture_output=True,
    text=True
)

print(result.stdout)
print(result.stderr)

sys.exit(result.returncode)

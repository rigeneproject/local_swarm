import subprocess
import sys

print("Esecuzione dei test...")
print("=" * 60)

result = subprocess.run(
    [sys.executable, "-m", "pytest", "todo_cli/test_todo.py", "-v", "--tb=short"],
    capture_output=True,
    text=True
)

print(result.stdout)
if result.stderr:
    print("STDERR:", result.stderr)

print("=" * 60)
print(f"Return code: {result.returncode}")

sys.exit(result.returncode)

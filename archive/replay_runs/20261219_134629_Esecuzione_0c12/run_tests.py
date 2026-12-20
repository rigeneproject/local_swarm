import subprocess
import sys

# Run the tests
result = subprocess.run([sys.executable, '-m', 'pytest', 'todo_cli/test_todo.py', '-v'], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)
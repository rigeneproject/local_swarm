import subprocess
import sys

# Run the tests
result = subprocess.run([sys.executable, '-m', 'pytest', 'todo_cli/test_todo.py', '-v'], capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)

# Test basic functionality
print("\n=== Testing basic CLI functionality ===")

# Add a task
result = subprocess.run([sys.executable, 'todo_cli/todo_main.py', 'add', 'Test task'], capture_output=True, text=True)
print("Add task output:")
print(result.stdout)
if result.stderr:
    print("Add task errors:")
    print(result.stderr)

# List tasks
result = subprocess.run([sys.executable, 'todo_cli/todo_main.py', 'list'], capture_output=True, text=True)
print("List tasks output:")
print(result.stdout)
if result.stderr:
    print("List tasks errors:")
    print(result.stderr)

# Add another task and mark it as done
result = subprocess.run([sys.executable, 'todo_cli/todo_main.py', 'add', 'Another test task'], capture_output=True, text=True)
print("Add second task output:")
print(result.stdout)
if result.stderr:
    print("Add second task errors:")
    print(result.stderr)

result = subprocess.run([sys.executable, 'todo_cli/todo_main.py', 'done', '1'], capture_output=True, text=True)
print("Mark task as done output:")
print(result.stdout)
if result.stderr:
    print("Mark task as done errors:")
    print(result.stderr)

# List tasks again to see the status
result = subprocess.run([sys.executable, 'todo_cli/todo_main.py', 'list'], capture_output=True, text=True)
print("List tasks after marking one as done:")
print(result.stdout)
if result.stderr:
    print("List tasks errors:")
    print(result.stderr)
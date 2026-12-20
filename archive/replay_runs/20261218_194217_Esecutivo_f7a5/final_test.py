import subprocess
import sys

# Run the tests
result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'todo_cli', '-v'], 
                       capture_output=True, text=True, cwd='.')

print("=== TEST RESULTS ===")
print("STDOUT:")
print(result.stdout)
if result.stderr:
    print("\nSTDERR:")
    print(result.stderr)
print("\nReturn code:", result.returncode)

# Also check if the todo.py file works as CLI
print("\n=== CLI HELP TEST ===")
cli_result = subprocess.run([sys.executable, 'todo_cli/todo.py', '--help'], 
                           capture_output=True, text=True, cwd='.')
print("CLI Help output:")
print(cli_result.stdout)
if cli_result.stderr:
    print("CLI Errors:")
    print(cli_result.stderr)
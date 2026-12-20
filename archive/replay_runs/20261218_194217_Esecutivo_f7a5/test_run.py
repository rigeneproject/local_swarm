import subprocess
import sys

# Run the tests
result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'todo_cli', '-v'], 
                       capture_output=True, text=True, cwd='.')

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "execute_test.py"],
    capture_output=True,
    text=True
)

print(result.stdout)
print(result.stderr)
sys.exit(result.returncode)

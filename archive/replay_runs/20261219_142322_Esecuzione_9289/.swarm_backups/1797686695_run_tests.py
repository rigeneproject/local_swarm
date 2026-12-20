import subprocess
import sys

result = subprocess.run(
    [sys.executable, "test_runner.py"],
    capture_output=True,
    text=True
)

print(result.stdout)
print(result.stderr)
sys.exit(result.returncode)

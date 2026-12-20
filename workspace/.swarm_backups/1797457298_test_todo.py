import unittest
import json
import os
import subprocess
import tempfile
import shutil

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TODO_DIR = os.path.join(SCRIPT_DIR, "..", "todo_cli")
DATA_FILE = os.path.join(TODO_DIR, "todo.json")

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        # copia la cartella di lavoro in un temp dir
        self.tmp = tempfile.mkdtemp()
        shutil.copytree(TODO_DIR, os.path.join(self.tmp, "todo_cli"))
        self.addCleanup(lambda: shutil.rmtree(self.tmp))

        os.chdir(os.path.join(self.tmp, "todo_cli"))

    def test_add_and_list(self):
        # aggiungi un task
        subprocess.run(["python", "todo.py", "add", "Test task"], check=True, capture_output=True)
        # lista i task
        result = subprocess.run(["python", "todo.py", "list"], capture_output=True, text=True, check=True)
        self.assertIn("Test task", result.stdout)

    def test_done(self):
        subprocess.run(["python", "todo.py", "add", "Another task"], check=True, capture_output=True)
        subprocess.run(["python", "todo.py", "done", "1"], check=True, capture_output=True)
        # ricontrolla il file json
        with open(DATA_FILE) as f:
            data = json.load(f)
        self.assertTrue(data[0]["done"])

if __name__ == "__main__":
    unittest.main()
import unittest
import json
import os
import sys

# Aggiungi il percorso del file todo.py al path di Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import todo

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        # Pulisci il file todo.json prima di ogni test
        if os.path.exists("todo.json"):
            with open("todo.json", "w") as f:
                f.write("[]")

    def test_add_and_list(self):
        # aggiungi un task
        todo.add_task("Test task")
        # lista i task
        result = todo.list_tasks()
        # Verifica che il task sia stato aggiunto
        with open("todo.json") as f:
            tasks = json.load(f)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["desc"], "Test task")

    def test_done(self):
        todo.add_task("Another task")
        todo.done_task(1)
        # ricontrolla il file json
        with open("todo.json") as f:
            data = json.load(f)
        self.assertTrue(data[0]["done"])

if __name__ == "__main__":
    unittest.main()
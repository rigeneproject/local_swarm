import unittest
import os
import json
import sys
from pathlib import Path

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, str(Path(__file__).parent))
from todo import load_tasks, save_tasks, add, list_tasks, done

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        """Pulisce il file todo.json prima di ogni test."""
        if os.path.exists("todo.json"):
            os.remove("todo.json")

    def tearDown(self):
        """Pulisce il file todo.json dopo ogni test."""
        if os.path.exists("todo.json"):
            os.remove("todo.json")

    def test_load_empty(self):
        """Verifica che load_tasks restituisca una lista vuota se il file non esiste."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])

    def test_add_task(self):
        """Verifica che add crei correttamente un task."""
        add("Comprare il latte")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Comprare il latte")
        self.assertFalse(tasks[0]["done"])

    def test_add_multiple_tasks(self):
        """Verifica che add crei più task."""
        add("Task 1")
        add("Task 2")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["description"], "Task 2")

    def test_list_tasks_empty(self):
        """Verifica che list_tasks mostri un messaggio se non ci sono task."""
        with self.assertLogs(level="INFO") as cm:
            list_tasks()
        self.assertIn("Nessun task presente", cm.output[0])

    def test_list_tasks_with_content(self):
        """Verifica che list_tasks mostri i task."""
        add("Task 1")
        add("Task 2")
        with self.assertLogs(level="INFO") as cm:
            list_tasks()
        output = "\n".join(cm.output)
        self.assertIn("Task 1", output)
        self.assertIn("Task 2", output)

    def test_done_task(self):
        """Verifica che done segni un task come completato."""
        add("Task da completare")
        done(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]["done"])

    def test_done_nonexistent_task(self):
        """Verifica che done gestisca un task inesistente."""
        with self.assertLogs(level="INFO") as cm:
            done(999)
        output = "\n".join(cm.output)
        self.assertIn("non trovato", output)

    def test_save_tasks(self):
        """Verifica che save_tasks scriva correttamente nel file."""
        tasks = [{"id": 1, "description": "Test", "done": False}]
        save_tasks(tasks)
        with open("todo.json", "r") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, tasks)

if __name__ == "__main__":
    unittest.main()

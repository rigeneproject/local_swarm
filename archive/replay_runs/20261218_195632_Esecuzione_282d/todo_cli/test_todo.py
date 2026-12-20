import unittest
import json
import os
import sys
from datetime import datetime

# Aggiungi la cartella todo_cli al path per importare todo.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from todo_cli.todo import load_tasks, save_tasks, add, list_tasks, done

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        """Crea un file todo.json temporaneo per i test."""
        self.test_file = "test_todo.json"
        self.tasks = []
        save_tasks(self.tasks)

    def tearDown(self):
        """Rimuove il file temporaneo dopo i test."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_load_empty(self):
        """Verifica che carica correttamente un file vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])

    def test_save_and_load(self):
        """Verifica che salva e carica correttamente i task."""
        test_tasks = [
            {"id": 1, "description": "Test task 1", "done": False, "created_at": datetime.now().isoformat()},
            {"id": 2, "description": "Test task 2", "done": True, "created_at": datetime.now().isoformat()}
        ]
        save_tasks(test_tasks)
        loaded = load_tasks()
        self.assertEqual(loaded, test_tasks)

    def test_add_task(self):
        """Verifica che aggiunge un task correttamente."""
        add("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")
        self.assertFalse(tasks[0]["done"])

    def test_list_tasks_empty(self):
        """Verifica che lista correttamente i task vuoti."""
        with self.assertLogs(level='INFO') as cm:
            list_tasks()
        self.assertIn("Nessun task presente.", cm.output[0])

    def test_list_tasks_with_items(self):
        """Verifica che lista correttamente i task con contenuti."""
        add("Task 1")
        add("Task 2")
        with self.assertLogs(level='INFO') as cm:
            list_tasks()
        output = "\n".join(cm.output)
        self.assertIn("Task 1", output)
        self.assertIn("Task 2", output)

    def test_done_task(self):
        """Verifica che marca un task come completato."""
        add("Test task")
        task_id = load_tasks()[0]["id"]
        done(task_id)
        tasks = load_tasks()
        self.assertTrue(tasks[0]["done"])

    def test_done_nonexistent_task(self):
        """Verifica che gestisce correttamente un task inesistente."""
        with self.assertLogs(level='INFO') as cm:
            done(999)
        self.assertIn("non trovato", cm.output[0])

if __name__ == "__main__":
    unittest.main()
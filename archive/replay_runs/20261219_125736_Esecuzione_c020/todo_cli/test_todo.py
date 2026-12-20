import unittest
import os
import json
import sys
from pathlib import Path

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, str(Path(__file__).parent))

import todo

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        """Crea un file todo.json temporaneo per ogni test."""
        self.test_file = "test_todo.json"
        self.original_file = todo.TODO_FILE
        todo.TODO_FILE = self.test_file
        # Pulisci eventuali task esistenti
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def tearDown(self):
        """Ripristina il file originale e pulisce il file di test."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        todo.TODO_FILE = self.original_file

    def test_load_tasks_empty(self):
        """Verifica che load_tasks restituisca lista vuota se il file non esiste."""
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])

    def test_load_tasks_with_data(self):
        """Verifica che load_tasks carichi correttamente i task."""
        test_data = [
            {"id": 1, "description": "Test task", "done": False, "created_at": "2024-01-01T00:00:00"}
        ]
        with open(self.test_file, "w", encoding="utf-8") as f:
            json.dump(test_data, f)
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")

    def test_save_tasks(self):
        """Verifica che save_tasks salva correttamente i task."""
        tasks = [
            {"id": 1, "description": "Task 1", "done": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "done": True, "created_at": "2024-01-01T00:01:00"}
        ]
        todo.save_tasks(tasks)
        self.assertTrue(os.path.exists(self.test_file))
        with open(self.test_file, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, tasks)

    def test_add_task(self):
        """Verifica che add crei un nuovo task."""
        todo.add("Nuovo task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Nuovo task")
        self.assertFalse(tasks[0]["done"])
        self.assertIn("created_at", tasks[0])

    def test_list_tasks_empty(self):
        """Verifica che list_tasks mostri messaggio appropriato per lista vuota."""
        with self.assertLogs(level="INFO") as cm:
            todo.list_tasks()
        self.assertIn("Nessun task presente", cm.output[0])

    def test_list_tasks_with_data(self):
        """Verifica che list_tasks mostri i task correttamente."""
        todo.add("Task 1")
        todo.add("Task 2")
        with self.assertLogs(level="INFO") as cm:
            todo.list_tasks()
        output = "\n".join(cm.output)
        self.assertIn("Task 1", output)
        self.assertIn("Task 2", output)

    def test_done_task(self):
        """Verifica che done segni un task come completato."""
        todo.add("Task da completare")
        todo.done(1)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["done"])

    def test_done_task_not_found(self):
        """Verifica che done gestisca task non trovato."""
        with self.assertLogs(level="INFO") as cm:
            todo.done(999)
        self.assertIn("non trovato", cm.output[0])

    def test_main_add(self):
        """Verifica che il comando add funzioni tramite main."""
        with unittest.mock.patch("sys.argv", ["todo.py", "add", "Test via main"]):
            with self.assertLogs(level="INFO") as cm:
                todo.main()
        self.assertIn("Test via main", cm.output[0])

    def test_main_list(self):
        """Verifica che il comando list funzioni tramite main."""
        todo.add("Test list")
        with unittest.mock.patch("sys.argv", ["todo.py", "list"]):
            with self.assertLogs(level="INFO") as cm:
                todo.main()
        output = "\n".join(cm.output)
        self.assertIn("Test list", output)

    def test_main_done(self):
        """Verifica che il comando done funzioni tramite main."""
        todo.add("Test done")
        with unittest.mock.patch("sys.argv", ["todo.py", "done", "1"]):
            with self.assertLogs(level="INFO") as cm:
                todo.main()
        self.assertIn("completato", cm.output[0])

    def test_main_invalid_command(self):
        """Verifica che main gestisca comandi invalidi."""
        with unittest.mock.patch("sys.argv", ["todo.py", "invalid"]):
            with self.assertLogs(level="INFO") as cm:
                todo.main()
        self.assertIn("Comando sconosciuto", cm.output[0])

if __name__ == "__main__":
    unittest.main()

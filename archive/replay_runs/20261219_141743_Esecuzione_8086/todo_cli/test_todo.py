import unittest
import os
import json
import sys
import tempfile
import shutil

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, os.path.dirname(__file__))

from todo import load_tasks, save_tasks, add, list_tasks, done


class TestTodoCLI(unittest.TestCase):
    """Test per il CLI todo."""

    def setUp(self):
        """Crea un file temporaneo per i test."""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, "test_todo.json")
        # Sovrascriviamo la variabile globale TODO_FILE
        self.original_todo_file = None
        if 'todo' in sys.modules:
            import todo
            self.original_todo_file = todo.TODO_FILE
            todo.TODO_FILE = self.test_file

    def tearDown(self):
        """Pulisce il file temporaneo."""
        if 'todo' in sys.modules:
            import todo
            todo.TODO_FILE = self.original_todo_file
        shutil.rmtree(self.test_dir)

    def test_load_tasks_empty(self):
        """Test che load_tasks restituisce lista vuota se il file non esiste."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])

    def test_load_tasks_with_data(self):
        """Test che load_tasks carica i task dal file."""
        test_data = [
            {"id": 1, "desc": "Test task 1", "done": False},
            {"id": 2, "desc": "Test task 2", "done": True}
        ]
        with open(self.test_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)

        tasks = load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["desc"], "Test task 1")
        self.assertEqual(tasks[1]["done"], True)

    def test_save_tasks(self):
        """Test che save_tasks salva i task nel file."""
        test_data = [
            {"id": 1, "desc": "Test task 1", "done": False},
            {"id": 2, "desc": "Test task 2", "done": True}
        ]
        save_tasks(test_data)

        self.assertTrue(os.path.exists(self.test_file))
        with open(self.test_file, 'r', encoding='utf-8') as f:
            loaded_data = json.load(f)

        self.assertEqual(loaded_data, test_data)

    def test_add_task(self):
        """Test che add aggiunge un task."""
        add("Nuovo task di test")

        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["desc"], "Nuovo task di test")
        self.assertFalse(tasks[0]["done"])

    def test_add_multiple_tasks(self):
        """Test che add aggiunge più task."""
        add("Primo task")
        add("Secondo task")
        add("Terzo task")

        tasks = load_tasks()
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]["desc"], "Primo task")
        self.assertEqual(tasks[1]["desc"], "Secondo task")
        self.assertEqual(tasks[2]["desc"], "Terzo task")

    def test_list_tasks_empty(self):
        """Test che list_tasks mostra messaggio se non ci sono task."""
        with self.assertLogs(level='INFO') as cm:
            list_tasks()
            self.assertIn("Nessun task presente", cm.output[0])

    def test_list_tasks_with_data(self):
        """Test che list_tasks mostra i task."""
        add("Task 1")
        add("Task 2")

        with self.assertLogs(level='INFO') as cm:
            list_tasks()
            output = "\n".join(cm.output)
            self.assertIn("Task 1", output)
            self.assertIn("Task 2", output)

    def test_done_task(self):
        """Test che done marca un task come completato."""
        add("Task da completare")
        done(1)

        tasks = load_tasks()
        self.assertTrue(tasks[0]["done"])

    def test_done_nonexistent_task(self):
        """Test che done gestisce task inesistente."""
        with self.assertLogs(level='INFO') as cm:
            done(999)
            self.assertIn("non trovato", cm.output[0])

    def test_done_multiple_tasks(self):
        """Test che done può completare più task."""
        add("Task 1")
        add("Task 2")
        add("Task 3")

        done(1)
        done(3)

        tasks = load_tasks()
        self.assertTrue(tasks[0]["done"])
        self.assertFalse(tasks[1]["done"])
        self.assertTrue(tasks[2]["done"])


if __name__ == "__main__":
    unittest.main()

import unittest
import os
import json
import sys
import tempfile

# Aggiungo la cartella todo_cli al path per importare il modulo
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from todo import load_tasks, save_tasks, add, list_tasks, done

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        """Crea un file JSON temporaneo per i test."""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_file.close()
        # Sovrascriviamo TODO_FILE per puntare al file temporaneo
        import todo as todo_module
        todo_module.TODO_FILE = self.temp_file.name

    def tearDown(self):
        """Rimuove il file temporaneo dopo i test."""
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)

    def test_load_tasks_empty(self):
        """Verifica che load_tasks restituisca una lista vuota se il file non esiste."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])

    def test_save_and_load_tasks(self):
        """Verifica che save_tasks e load_tasks funzionino correttamente."""
        tasks = [{"id": 1, "description": "Test task", "done": False}]
        save_tasks(tasks)
        loaded = load_tasks()
        self.assertEqual(loaded, tasks)

    def test_add_task(self):
        """Verifica che add crei un nuovo task."""
        task = add("Nuovo task")
        self.assertEqual(task["description"], "Nuovo task")
        self.assertFalse(task["done"])
        self.assertEqual(task["id"], 1)

    def test_list_tasks(self):
        """Verifica che list_tasks restituisca tutti i task."""
        add("Task 1")
        add("Task 2")
        tasks = list_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["description"], "Task 2")

    def test_done_task(self):
        """Verifica che done segni un task come completato."""
        task = add("Da completare")
        task_id = task["id"]
        result = done(task_id)
        self.assertIsNotNone(result)
        self.assertTrue(result["done"])
        # Verifica che il task sia stato effettivamente salvato
        tasks = list_tasks()
        self.assertTrue(tasks[0]["done"])

    def test_done_nonexistent_task(self):
        """Verifica che done restituisca None se il task non esiste."""
        result = done(999)
        self.assertIsNone(result)

if __name__ == "__main__":
    unittest.main()

import unittest
import os
import json
import sys
import shutil
from pathlib import Path

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, str(Path(__file__).parent))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per la CLI todo."""
    
    @classmethod
    def setUpClass(cls):
        """Crea un file todo.json temporaneo per i test."""
        cls.test_file = "test_todo.json"
        cls.original_file = todo.TODO_FILE
        todo.TODO_FILE = cls.test_file
    
    @classmethod
    def tearDownClass(cls):
        """Rimuove il file temporaneo."""
        if os.path.exists(cls.test_file):
            os.remove(cls.test_file)
        todo.TODO_FILE = cls.original_file
    
    def setUp(self):
        """Pulisce il file prima di ogni test."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_add_task(self):
        """Test dell'aggiunta di un task."""
        task = todo.add_task("Comprare il latte")
        self.assertEqual(task["description"], "Comprare il latte")
        self.assertFalse(task["completed"])
        self.assertIn("created_at", task)
    
    def test_add_multiple_tasks(self):
        """Test l'aggiunta di più task."""
        task1 = todo.add_task("Task 1")
        task2 = todo.add_task("Task 2")
        task3 = todo.add_task("Task 3")
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["description"], "Task 2")
        self.assertEqual(tasks[2]["description"], "Task 3")
    
    def test_list_tasks_empty(self):
        """Test la lista quando non ci sono task."""
        tasks = todo.list_tasks()
        self.assertEqual(tasks, [])
    
    def test_list_tasks_with_content(self):
        """Test la lista con task presenti."""
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        tasks = todo.list_tasks()
        self.assertEqual(len(tasks), 2)
    
    def test_mark_done(self):
        """Test il segnaposto come completato."""
        task = todo.add_task("Task da completare")
        task_id = task["id"]
        
        result = todo.mark_done(task_id)
        self.assertIsNotNone(result)
        self.assertTrue(result["completed"])
        
        # Verifica che il task sia stato salvato
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])
    
    def test_mark_done_nonexistent(self):
        """Test il segnaposto con un id non esistente."""
        result = todo.mark_done(999)
        self.assertIsNone(result)
    
    def test_load_tasks_empty(self):
        """Test il caricamento di task da un file vuoto."""
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_and_load_tasks(self):
        """Test il salvataggio e il caricamento di task."""
        tasks = [
            {"id": 1, "description": "Task 1", "completed": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "completed": True, "created_at": "2024-01-02T00:00:00"},
        ]
        todo.save_tasks(tasks)
        
        loaded_tasks = todo.load_tasks()
        self.assertEqual(len(loaded_tasks), 2)
        self.assertEqual(loaded_tasks[0]["description"], "Task 1")
        self.assertEqual(loaded_tasks[1]["description"], "Task 2")
        self.assertTrue(loaded_tasks[1]["completed"])

if __name__ == "__main__":
    unittest.main()
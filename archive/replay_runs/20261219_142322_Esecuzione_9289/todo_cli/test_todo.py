import unittest
import os
import sys
import json
from datetime import datetime

# Aggiungi la cartella todo_cli al path
sys.path.insert(0, os.path.dirname(__file__))

from todo import load_tasks, save_tasks, add_task, list_tasks, mark_done

class TestTodoCLI(unittest.TestCase):
    """Test per il modulo todo.py"""
    
    @classmethod
    def setUpClass(cls):
        """Setup iniziale: crea un file todo.json vuoto per i test"""
        cls.test_file = "test_todo.json"
        with open(cls.test_file, 'w') as f:
            json.dump([], f)
    
    @classmethod
    def tearDownClass(cls):
        """Pulizia: rimuove il file di test"""
        if os.path.exists(cls.test_file):
            os.remove(cls.test_file)
    
    def setUp(self):
        """Setup per ogni test: carica lo stato pulito"""
        self.tasks = load_tasks()
    
    def tearDown(self):
        """Pulizia: salva lo stato pulito"""
        save_tasks(self.tasks)
    
    def test_load_tasks_empty(self):
        """Test: carica task da file vuoto"""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_tasks(self):
        """Test: salva task nel file"""
        test_tasks = [{"id": 1, "description": "Test", "done": False}]
        save_tasks(test_tasks)
        loaded = load_tasks()
        self.assertEqual(loaded, test_tasks)
    
    def test_add_task(self):
        """Test: aggiunge un nuovo task"""
        task = add_task("Test task")
        self.assertIsNotNone(task)
        self.assertEqual(task["description"], "Test task")
        self.assertFalse(task["done"])
        self.assertIn("created_at", task)
    
    def test_add_multiple_tasks(self):
        """Test: aggiunge più task"""
        task1 = add_task("Primo task")
        task2 = add_task("Secondo task")
        self.assertEqual(task1["id"], 1)
        self.assertEqual(task2["id"], 2)
        tasks = load_tasks()
        self.assertEqual(len(tasks), 2)
    
    def test_mark_done(self):
        """Test: marca un task come completato"""
        task = add_task("Task da completare")
        task_id = task["id"]
        
        result = mark_done(task_id)
        self.assertIsNotNone(result)
        self.assertTrue(result["done"])
        self.assertIn("completed_at", result)
    
    def test_mark_done_nonexistent(self):
        """Test: marca come completato un task inesistente"""
        result = mark_done(999)
        self.assertIsNone(result)
    
    def test_list_tasks_empty(self):
        """Test: lista task vuota"""
        tasks = list_tasks()
        self.assertEqual(tasks, [])
    
    def test_list_tasks_with_content(self):
        """Test: lista con contenuti"""
        task1 = add_task("Primo task")
        task2 = add_task("Secondo task")
        task2["done"] = True
        
        tasks = list_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertTrue(tasks[1]["done"])

if __name__ == "__main__":
    unittest.main()

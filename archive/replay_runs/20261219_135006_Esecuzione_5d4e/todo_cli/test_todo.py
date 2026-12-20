import unittest
import json
import os
import sys
from datetime import datetime

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, os.path.dirname(__file__))

from todo import load_tasks, save_tasks, add_task, list_tasks, mark_done, TODO_FILE


class TestTodoCLI(unittest.TestCase):
    """Test per il modulo todo_cli."""
    
    def setUp(self):
        """Pulisci il file todo.json prima di ogni test."""
        if os.path.exists(TODO_FILE):
            os.remove(TODO_FILE)
    
    def tearDown(self):
        """Pulisci dopo ogni test."""
        if os.path.exists(TODO_FILE):
            os.remove(TODO_FILE)
    
    def test_load_tasks_empty(self):
        """Test che carica task da un file vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_and_load_tasks(self):
        """Test che salva e carica correttamente i task."""
        test_tasks = [
            {"id": 1, "description": "Test task 1", "done": False, "created_at": "2024-01-01"},
            {"id": 2, "description": "Test task 2", "done": True, "created_at": "2024-01-02"}
        ]
        save_tasks(test_tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(loaded_tasks, test_tasks)
    
    def test_add_task(self):
        """Test che aggiunge un nuovo task."""
        task = add_task("Test description")
        self.assertEqual(task["description"], "Test description")
        self.assertFalse(task["done"])
        self.assertIn("id", task)
        self.assertIn("created_at", task)
    
    def test_add_multiple_tasks(self):
        """Test che aggiunge più task."""
        task1 = add_task("First task")
        task2 = add_task("Second task")
        task3 = add_task("Third task")
        
        self.assertEqual(task1["id"], 1)
        self.assertEqual(task2["id"], 2)
        self.assertEqual(task3["id"], 3)
    
    def test_list_tasks_empty(self):
        """Test che lista task vuoti."""
        tasks = list_tasks()
        self.assertEqual(tasks, [])
    
    def test_list_tasks_with_content(self):
        """Test che lista task con contenuto."""
        add_task("Task 1")
        add_task("Task 2")
        tasks = list_tasks()
        self.assertEqual(len(tasks), 2)
    
    def test_mark_done(self):
        """Test che marca un task come completato."""
        task = add_task("Task to complete")
        result = mark_done(task["id"])
        self.assertTrue(result)
        
        loaded_tasks = load_tasks()
        self.assertTrue(loaded_tasks[0]["done"])
        self.assertIn("completed_at", loaded_tasks[0])
    
    def test_mark_done_nonexistent(self):
        """Test che gestisce task inesistente."""
        result = mark_done(999)
        self.assertFalse(result)
    
    def test_mark_done_multiple(self):
        """Test che marca più task come completati."""
        task1 = add_task("Task 1")
        task2 = add_task("Task 2")
        task3 = add_task("Task 3")
        
        mark_done(task1["id"])
        mark_done(task3["id"])
        
        loaded_tasks = load_tasks()
        self.assertTrue(loaded_tasks[0]["done"])
        self.assertFalse(loaded_tasks[1]["done"])
        self.assertTrue(loaded_tasks[2]["done"])


if __name__ == "__main__":
    unittest.main()

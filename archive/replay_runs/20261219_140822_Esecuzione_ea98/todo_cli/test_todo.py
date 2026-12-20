import unittest
import os
import json
import sys
from datetime import datetime

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per la CLI todo."""
    
    def setUp(self):
        """Pulisci il file todo.json prima di ogni test."""
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)
    
    def tearDown(self):
        """Pulisci il file todo.json dopo ogni test."""
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)
    
    def test_load_tasks_empty(self):
        """Test che carica task vuoti."""
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_add_task(self):
        """Test che aggiunge un task."""
        todo.add("Test task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")
        self.assertFalse(tasks[0]["done"])
        self.assertIn("created_at", tasks[0])
    
    def test_add_multiple_tasks(self):
        """Test che aggiunge più task."""
        todo.add("Primo task")
        todo.add("Secondo task")
        todo.add("Terzo task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]["description"], "Primo task")
        self.assertEqual(tasks[1]["description"], "Secondo task")
        self.assertEqual(tasks[2]["description"], "Terzo task")
    
    def test_list_tasks_empty(self):
        """Test che mostra lista vuota."""
        with self.assertLogs(level='INFO') as cm:
            todo.list_tasks()
            self.assertIn("Nessun task presente", cm.output[0])
    
    def test_list_tasks_with_items(self):
        """Test che mostra lista con task."""
        todo.add("Task 1")
        todo.add("Task 2")
        with self.assertLogs(level='INFO') as cm:
            todo.list_tasks()
            self.assertIn("Lista dei task", cm.output[0])
            self.assertIn("Task 1", cm.output[1])
            self.assertIn("Task 2", cm.output[2])
    
    def test_done_task(self):
        """Test che marca un task come completato."""
        todo.add("Task da completare")
        todo.done(1)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["done"])
        self.assertIn("completed_at", tasks[0])
    
    def test_done_nonexistent_task(self):
        """Test che gestisce task inesistente."""
        with self.assertLogs(level='INFO') as cm:
            todo.done(999)
            self.assertIn("non trovato", cm.output[0])
    
    def test_save_and_load_tasks(self):
        """Test che salva e carica correttamente i task."""
        tasks = [
            {"id": 1, "description": "Task 1", "done": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "done": True, "created_at": "2024-01-02T00:00:00", "completed_at": "2024-01-02T01:00:00"}
        ]
        todo.save_tasks(tasks)
        loaded_tasks = todo.load_tasks()
        self.assertEqual(loaded_tasks, tasks)
    
    def test_file_persistence(self):
        """Test che i task persistono nel file."""
        todo.add("Task persistente")
        self.assertTrue(os.path.exists(todo.TODO_FILE))
        
        # Carica di nuovo
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Task persistente")
    
    def test_json_format(self):
        """Test che il file JSON è valido."""
        todo.add("Valid JSON task")
        with open(todo.TODO_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            self.assertIsInstance(data, list)
            self.assertEqual(len(data), 1)
            self.assertIn("description", data[0])
            self.assertIn("done", data[0])
            self.assertIn("created_at", data[0])

if __name__ == "__main__":
    unittest.main()

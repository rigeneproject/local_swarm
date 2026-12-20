import unittest
import os
import json
import sys
from unittest.mock import patch, mock_open
import tempfile
import shutil

# Aggiungo il percorso per importare todo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per il CLI todo."""
    
    def setUp(self):
        """Crea un file temporaneo per i test."""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, "todo.json")
        
        # Patchiamo il percorso del file
        self.original_file = todo.TODO_FILE
        todo.TODO_FILE = self.test_file
        
    def tearDown(self):
        """Rimuove il file temporaneo."""
        todo.TODO_FILE = self.original_file
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_load_tasks_empty(self):
        """Test carica task da file vuoto."""
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_load_tasks_with_data(self):
        """Test carica task da file con dati."""
        test_data = [
            {"id": 1, "description": "Task 1", "completed": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "completed": True, "created_at": "2024-01-02T00:00:00"}
        ]
        
        with open(self.test_file, 'w') as f:
            json.dump(test_data, f)
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["completed"], True)
    
    def test_save_tasks(self):
        """Test salva task nel file."""
        tasks = [
            {"id": 1, "description": "Test task", "completed": False, "created_at": "2024-01-01T00:00:00"}
        ]
        
        todo.save_tasks(tasks)
        
        self.assertTrue(os.path.exists(self.test_file))
        
        with open(self.test_file, 'r') as f:
            loaded = json.load(f)
        
        self.assertEqual(loaded, tasks)
    
    def test_add_task(self):
        """Test aggiunge un nuovo task."""
        todo.add("Test task")
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")
        self.assertFalse(tasks[0]["completed"])
        self.assertIn("created_at", tasks[0])
    
    def test_add_multiple_tasks(self):
        """Test aggiunge più task."""
        todo.add("Task 1")
        todo.add("Task 2")
        todo.add("Task 3")
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["description"], "Task 2")
        self.assertEqual(tasks[2]["description"], "Task 3")
    
    def test_list_tasks_empty(self):
        """Test lista task vuota."""
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            output = mock_stdout.getvalue()
            self.assertIn("Nessun task presente", output)
    
    def test_list_tasks_with_data(self):
        """Test lista task con dati."""
        tasks = [
            {"id": 1, "description": "Task 1", "completed": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "completed": True, "created_at": "2024-01-02T00:00:00"}
        ]
        
        with open(self.test_file, 'w') as f:
            json.dump(tasks, f)
        
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            output = mock_stdout.getvalue()
            self.assertIn("Lista dei task", output)
            self.assertIn("Task 1", output)
            self.assertIn("Task 2", output)
    
    def test_done_task(self):
        """Test segna task come completato."""
        todo.add("Task da completare")
        
        task_id = 1
        todo.done(task_id)
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])
    
    def test_done_nonexistent_task(self):
        """Test done su task inesistente."""
        with patch('sys.stdout') as mock_stdout:
            todo.done(999)
            output = mock_stdout.getvalue()
            self.assertIn("non trovato", output)
    
    def test_done_invalid_id(self):
        """Test done con ID non valido."""
        with patch('sys.stdout') as mock_stdout:
            todo.done("non-numero")
            output = mock_stdout.getvalue()
            self.assertIn("deve essere un numero intero", output)

if __name__ == '__main__':
    unittest.main()

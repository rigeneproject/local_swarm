import unittest
import os
import json
import sys
import tempfile
import shutil
from pathlib import Path

# Aggiungi la cartella todo_cli al path
sys.path.insert(0, str(Path(__file__).parent))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per la CLI todo."""
    
    def setUp(self):
        """Setup: crea un file JSON temporaneo per i test."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, "todo.json")
        # Sostituisco il file globale con quello temporaneo
        todo.TODO_FILE = self.test_file
        
    def tearDown(self):
        """Cleanup: rimuove la directory temporanea."""
        shutil.rmtree(self.temp_dir)
    
    def test_load_tasks_empty(self):
        """Test load_tasks con file vuoto."""
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_load_tasks_with_data(self):
        """Test load_tasks con dati esistenti."""
        tasks = [
            {"id": 1, "description": "Test task", "completed": False, "created_at": "2024-01-01T00:00:00"}
        ]
        with open(self.test_file, 'w') as f:
            json.dump(tasks, f)
        
        loaded = todo.load_tasks()
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["description"], "Test task")
    
    def test_add_task(self):
        """Test add_task."""
        task = todo.add_task("Test description")
        
        self.assertEqual(task["description"], "Test description")
        self.assertFalse(task["completed"])
        self.assertIn("created_at", task)
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["id"], 1)
    
    def test_add_multiple_tasks(self):
        """Test add_task con più task."""
        task1 = todo.add_task("First task")
        task2 = todo.add_task("Second task")
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["id"], 1)
        self.assertEqual(tasks[1]["id"], 2)
    
    def test_list_tasks_empty(self):
        """Test list_tasks con nessun task."""
        tasks = todo.list_tasks()
        self.assertEqual(tasks, [])
    
    def test_list_tasks_with_data(self):
        """Test list_tasks con task esistenti."""
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        tasks = todo.list_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["description"], "Task 2")
    
    def test_mark_done(self):
        """Test mark_done."""
        task = todo.add_task("Task to complete")
        task_id = task["id"]
        
        result = todo.mark_done(task_id)
        
        self.assertIsNotNone(result)
        self.assertTrue(result["completed"])
        self.assertIn("completed_at", result)
    
    def test_mark_done_nonexistent(self):
        """Test mark_done con task inesistente."""
        result = todo.mark_done(999)
        self.assertIsNone(result)
    
    def test_mark_done_updates_existing(self):
        """Test che mark_done aggiorna il task esistente."""
        task = todo.add_task("Task to complete")
        task_id = task["id"]
        
        todo.mark_done(task_id)
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])
    
    def test_save_tasks(self):
        """Test save_tasks."""
        tasks = [
            {"id": 1, "description": "Test", "completed": True, "created_at": "2024-01-01T00:00:00"}
        ]
        
        todo.save_tasks(tasks)
        
        with open(self.test_file, 'r') as f:
            loaded = json.load(f)
        
        self.assertEqual(loaded, tasks)

if __name__ == "__main__":
    unittest.main()
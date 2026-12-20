import unittest
import os
import json
import sys
import tempfile
import shutil
from pathlib import Path

# Aggiungi la cartella todo_cli al path per poter importare todo.py
sys.path.insert(0, str(Path(__file__).parent))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per la CLI todo."""
    
    def setUp(self):
        """Crea un file JSON temporaneo per i test."""
        self.temp_dir = tempfile.mkdtemp()
        self.todo_file = os.path.join(self.temp_dir, "todo.json")
        # Sovrascriviamo la variabile globale TODO_FILE
        todo.TODO_FILE = self.todo_file
    
    def tearDown(self):
        """Rimuove la directory temporanea."""
        shutil.rmtree(self.temp_dir)
    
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
        
        self.assertEqual(task1["id"], 1)
        self.assertEqual(task2["id"], 2)
        self.assertEqual(task3["id"], 3)
    
    def test_list_tasks_empty(self):
        """Test la lista di task vuota."""
        tasks = todo.list_tasks()
        self.assertEqual(tasks, [])
    
    def test_list_tasks_with_content(self):
        """Test la lista di task con contenuti."""
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        tasks = todo.list_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Task 1")
        self.assertEqual(tasks[1]["description"], "Task 2")
    
    def test_mark_done(self):
        """Test il completamento di un task."""
        task = todo.add_task("Task da completare")
        task_id = task["id"]
        
        result = todo.mark_done(task_id)
        self.assertIsNotNone(result)
        self.assertTrue(result["completed"])
        self.assertIn("completed_at", result)
    
    def test_mark_done_nonexistent(self):
        """Test il completamento di un task inesistente."""
        result = todo.mark_done(999)
        self.assertIsNone(result)
    
    def test_mark_done_updates_file(self):
        """Verifica che il completamento del task aggiorni il file."""
        task = todo.add_task("Task da completare")
        task_id = task["id"]
        
        todo.mark_done(task_id)
        
        tasks = todo.list_tasks()
        completed_task = next((t for t in tasks if t["id"] == task_id), None)
        self.assertIsNotNone(completed_task)
        self.assertTrue(completed_task["completed"])

if __name__ == "__main__":
    unittest.main()

import unittest
import os
import json
import sys
from pathlib import Path

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, str(Path(__file__).parent))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per il modulo todo_cli."""
    
    def setUp(self):
        """Pulisce il file todo.json prima di ogni test."""
        if os.path.exists("todo_cli/todo.json"):
            os.remove("todo_cli/todo.json")
    
    def test_add_task(self):
        """Testa l'aggiunta di un task."""
        task = todo.add_task("Comprare il latte")
        self.assertEqual(task["description"], "Comprare il latte")
        self.assertFalse(task["completed"])
        self.assertIn("created_at", task)
    
    def test_add_multiple_tasks(self):
        """Testa l'aggiunta di più task."""
        task1 = todo.add_task("Task 1")
        task2 = todo.add_task("Task 2")
        task3 = todo.add_task("Task 3")
        
        self.assertEqual(len(todo.load_tasks()), 3)
        self.assertEqual(task1["id"], 1)
        self.assertEqual(task2["id"], 2)
        self.assertEqual(task3["id"], 3)
    
    def test_list_tasks_empty(self):
        """Testa la lista quando non ci sono task."""
        tasks = todo.list_tasks()
        self.assertEqual(len(tasks), 0)
    
    def test_list_tasks_with_content(self):
        """Testa la lista con task presenti."""
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        tasks = todo.list_tasks()
        self.assertEqual(len(tasks), 2)
    
    def test_mark_done(self):
        """Testa il segna come completato."""
        task = todo.add_task("Task da completare")
        task_id = task["id"]
        
        result = todo.mark_done(task_id)
        self.assertTrue(result)
        
        tasks = todo.load_tasks()
        completed_task = [t for t in tasks if t["id"] == task_id][0]
        self.assertTrue(completed_task["completed"])
        self.assertIn("completed_at", completed_task)
    
    def test_mark_done_nonexistent(self):
        """Testa il segna come completato con id inesistente."""
        result = todo.mark_done(999)
        self.assertFalse(result)
    
    def test_mark_done_multiple(self):
        """Testa il segna come completato di più task."""
        task1 = todo.add_task("Task 1")
        task2 = todo.add_task("Task 2")
        
        todo.mark_done(task1["id"])
        todo.mark_done(task2["id"])
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])
        self.assertTrue(tasks[1]["completed"])
    
    def test_file_persistence(self):
        """Testa che i task siano salvati nel file."""
        todo.add_task("Task persistente")
        
        # Ricarica il file
        with open("todo_cli/todo.json", 'r') as f:
            data = json.load(f)
        
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["description"], "Task persistente")

if __name__ == "__main__":
    unittest.main()

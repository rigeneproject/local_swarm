import unittest
import json
import os
import sys
import tempfile
import shutil

# Aggiungi la cartella todo_cli al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from todo import load_tasks, save_tasks, add, list_tasks, done

class TestTodoCLI(unittest.TestCase):
    """Test per la CLI todo."""
    
    def setUp(self):
        """Setup: crea un file todo.json temporaneo."""
        self.temp_dir = tempfile.mkdtemp()
        self.todo_file = os.path.join(self.temp_dir, 'todo.json')
        
        # Modifica il file todo.py per usare il file temporaneo
        self.original_todo_file = 'todo.json'
        
        # Sostituiamo la variabile TODO_FILE con il file temporaneo
        import todo
        todo.TODO_FILE = self.todo_file
    
    def tearDown(self):
        """Cleanup: rimuovi il file temporaneo."""
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)
        shutil.rmtree(self.temp_dir)
    
    def test_load_tasks_empty(self):
        """Test carica task da file vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_tasks(self):
        """Test salva task nel file."""
        tasks = [{'id': 1, 'description': 'Test', 'completed': False}]
        save_tasks(tasks)
        
        self.assertTrue(os.path.exists(self.todo_file))
        
        with open(self.todo_file, 'r') as f:
            loaded = json.load(f)
        self.assertEqual(loaded, tasks)
    
    def test_add_task(self):
        """Test aggiunge un task."""
        add("Test task")
        
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['completed'])
        self.assertIn('created_at', tasks[0])
    
    def test_add_multiple_tasks(self):
        """Test aggiunge più task."""
        add("Task 1")
        add("Task 2")
        
        tasks = load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]['description'], "Task 1")
        self.assertEqual(tasks[1]['description'], "Task 2")
    
    def test_list_tasks_empty(self):
        """Test lista task vuota."""
        from io import StringIO
        import sys
        
        captured_output = StringIO()
        sys.stdout = captured_output
        
        list_tasks()
        
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()
        self.assertIn("Nessun task presente", output)
    
    def test_list_tasks_with_items(self):
        """Test lista task con elementi."""
        add("Task 1")
        add("Task 2")
        
        from io import StringIO
        import sys
        
        captured_output = StringIO()
        sys.stdout = captured_output
        
        list_tasks()
        
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()
        self.assertIn("Task 1", output)
        self.assertIn("Task 2", output)
    
    def test_done_task(self):
        """Test marca task come completato."""
        add("Task to complete")
        
        done(1)
        
        tasks = load_tasks()
        self.assertTrue(tasks[0]['completed'])
    
    def test_done_nonexistent_task(self):
        """Test done su task inesistente."""
        with self.assertRaises(Exception):
            done(999)
    
    def test_task_id_increment(self):
        """Test che gli ID si incrementano correttamente."""
        add("Task 1")
        add("Task 2")
        add("Task 3")
        
        tasks = load_tasks()
        self.assertEqual(tasks[0]['id'], 1)
        self.assertEqual(tasks[1]['id'], 2)
        self.assertEqual(tasks[2]['id'], 3)

if __name__ == '__main__':
    unittest.main()

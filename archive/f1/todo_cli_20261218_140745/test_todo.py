import unittest
import os
import json
import sys
from io import StringIO
from contextlib import redirect_stdout

# Aggiungi il percorso del file todo.py al path di Python
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Pulizia prima di ogni test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        """Pulizia dopo ogni test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_load_tasks_empty(self):
        """Test per caricamento di attività vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_and_load_tasks(self):
        """Test per salvataggio e caricamento delle attività."""
        tasks = [{'id': 1, 'description': 'Test task', 'done': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(tasks, loaded_tasks)
    
    def test_add_task(self):
        """Test per aggiunta di un'attività."""
        add_task('Test task')
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test task')
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks_empty(self):
        """Test per lista delle attività vuota."""
        f = StringIO()
        with redirect_stdout(f):
            list_tasks()
        output = f.getvalue()
        self.assertIn("Nessuna attività trovata.", output)
    
    def test_list_tasks_with_items(self):
        """Test per lista delle attività con elementi."""
        add_task('First task')
        add_task('Second task')
        f = StringIO()
        with redirect_stdout(f):
            list_tasks()
        output = f.getvalue()
        self.assertIn("1. ○ First task", output)
        self.assertIn("2. ○ Second task", output)
    
    def test_done_task(self):
        """Test per segna completato."""
        add_task('Test task')
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
    
    def test_done_task_not_found(self):
        """Test per segna completato con id non trovato."""
        f = StringIO()
        with redirect_stdout(f):
            done_task(999)
        output = f.getvalue()
        self.assertIn("Attività 999 non trovata.", output)

if __name__ == '__main__':
    unittest.main()
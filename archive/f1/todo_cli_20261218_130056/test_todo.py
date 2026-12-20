import unittest
import os
import json
import sys
from unittest.mock import patch
import io

# Aggiungi il percorso del file todo.py all'interprete Python
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '.'))

from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Pulisci il file di test prima di ogni test
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        # Pulisci il file dopo ogni test
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_load_tasks_empty(self):
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_tasks(self):
        tasks = [{'id': 1, 'description': 'Test task', 'done': False}]
        save_tasks(tasks)
        with open('todo.json', 'r') as f:
            saved_tasks = json.load(f)
        self.assertEqual(saved_tasks, tasks)
    
    def test_add_task(self):
        add_task("Buy milk")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Buy milk")
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks(self):
        # Test with no tasks
        captured_output = io.StringIO()
        with patch('sys.stdout', captured_output):
            list_tasks()
        self.assertEqual(captured_output.getvalue(), "No tasks.\n")
        
        # Test with one task
        add_task("Buy milk")
        captured_output = io.StringIO()
        with patch('sys.stdout', captured_output):
            list_tasks()
        self.assertEqual(captured_output.getvalue(), "1. ○ Buy milk\n")
    
    def test_done_task(self):
        add_task("Buy milk")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
        # Test with non-existent task
        captured_output = io.StringIO()
        with patch('sys.stdout', captured_output):
            done_task(999)
        # Verifica che non ci siano errori e che il file sia stato salvato correttamente
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

if __name__ == '__main__':
    unittest.main()
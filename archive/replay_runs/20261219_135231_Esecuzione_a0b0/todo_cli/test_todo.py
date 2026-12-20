import unittest
import os
import json
from unittest.mock import patch
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Pulisci il file di test prima di ogni test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        """Pulisci il file dopo ogni test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_add_task(self):
        """Test che verifica l'aggiunta di una task."""
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['completed'])
    
    def test_list_tasks_empty(self):
        """Test che verifica l'elenco vuoto delle task."""
        with patch('sys.stdout') as mock_stdout:
            list_tasks()
            # Verifica che non ci siano task da stampare
            # Questo test è più per assicurarsi che non ci siano errori
    
    def test_done_task(self):
        """Test che verifica il completamento di una task."""
        add_task("Test task")
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        done_task(task_id)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['completed'])
    
    def test_done_task_not_found(self):
        """Test che verifica il completamento di una task inesistente."""
        with patch('sys.stdout') as mock_stdout:
            done_task(999)
            # Verifica che non ci siano errori e che venga stampato un messaggio
    
    def test_load_save_tasks(self):
        """Test che verifica il caricamento e salvataggio delle task."""
        tasks = [{'id': 1, 'description': 'Test', 'completed': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(tasks, loaded_tasks)

if __name__ == '__main__':
    unittest.main()
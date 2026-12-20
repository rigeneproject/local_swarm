import unittest
import os
import json
from unittest.mock import patch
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
        """Test che verifica il caricamento di un file vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_tasks(self):
        """Test che verifica il salvataggio delle task."""
        tasks = [{'id': 1, 'description': 'Test task', 'completed': False}]
        save_tasks(tasks)
        
        with open('todo.json', 'r') as f:
            saved_tasks = json.load(f)
        self.assertEqual(saved_tasks, tasks)
    
    def test_add_task(self):
        """Test che verifica l'aggiunta di una task."""
        add_task('Nuova task')
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Nuova task')
        self.assertFalse(tasks[0]['completed'])
    
    def test_list_tasks(self):
        """Test che verifica l'elencazione delle task."""
        # Mock per evitare output su console
        with patch('sys.stdout') as mock_stdout:
            list_tasks()
            # Verifica che non venga stampato nulla se non ci sono task
            mock_stdout.write.assert_not_called()
    
    def test_done_task(self):
        """Test che verifica il completamento di una task."""
        add_task('Task da completare')
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        done_task(task_id)
        updated_tasks = load_tasks()
        self.assertTrue(updated_tasks[0]['completed'])
    
    def test_done_task_not_found(self):
        """Test che verifica il completamento di una task inesistente."""
        # Mock per evitare output su console
        with patch('sys.stdout') as mock_stdout:
            done_task(999)
            # Verifica che venga stampato un messaggio di errore
            mock_stdout.write.assert_called()

if __name__ == '__main__':
    unittest.main()
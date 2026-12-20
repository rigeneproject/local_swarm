import json
import os
import unittest

# Aggiungi il percorso del file todo.py al path Python
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Impostazioni iniziali per i test."""
        # Crea un file di test vuoto
        with open('todo_test.json', 'w') as f:
            json.dump([], f)
        
        # Modifica il TODO_FILE per usare il file di test
        import todo
        todo.TODO_FILE = 'todo_test.json'
    
    def tearDown(self):
        """Pulizia dopo i test."""
        # Rimuove il file temporaneo
        if os.path.exists('todo_test.json'):
            os.remove('todo_test.json')
    
    def test_load_tasks_empty(self):
        """Test che verifica il caricamento di un file vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_and_load_tasks(self):
        """Test che verifica salvataggio e caricamento delle task."""
        tasks = [{'id': 1, 'description': 'Test task', 'completed': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(loaded_tasks, tasks)
    
    def test_add_task(self):
        """Test che verifica l'aggiunta di una task."""
        add_task('Nuova task di test')
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Nuova task di test')
        self.assertFalse(tasks[0]['completed'])
    
    def test_done_task(self):
        """Test che verifica il completamento di una task."""
        add_task('Task da completare')
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        done_task(task_id)
        updated_tasks = load_tasks()
        self.assertTrue(updated_tasks[0]['completed'])

if __name__ == '__main__':
    unittest.main()
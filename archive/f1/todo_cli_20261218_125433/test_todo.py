import json
import os
import unittest
from unittest.mock import patch

# Aggiungi il percorso del file todo.py al path Python
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

# Crea un mock per il file TODO_FILE
class MockTodo:
    def __init__(self):
        self.TODO_FILE = 'test_todo.json'
        
    def load_tasks(self):
        """Carica le task dal file JSON."""
        if os.path.exists(self.TODO_FILE):
            with open(self.TODO_FILE, 'r') as f:
                return json.load(f)
        return []
    
    def save_tasks(self, tasks):
        """Salva le task nel file JSON."""
        with open(self.TODO_FILE, 'w') as f:
            json.dump(tasks, f, indent=2)

# Mock della funzione principale
mock_todo = MockTodo()

def load_tasks():
    return mock_todo.load_tasks()

def save_tasks(tasks):
    return mock_todo.save_tasks(tasks)

from todo import add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Impostazioni iniziali per i test."""
        # Crea un file di test vuoto
        with open('test_todo.json', 'w') as f:
            json.dump([], f)
    
    def tearDown(self):
        """Pulizia dopo i test."""
        # Rimuove il file temporaneo
        if os.path.exists('test_todo.json'):
            os.remove('test_todo.json')
    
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
    
    def test_list_tasks(self):
        """Test che verifica l'elencazione delle task."""
        # Mock della funzione print per catturare l'output
        with patch('sys.stdout') as mock_stdout:
            list_tasks()
            # Verifica che la funzione stampi qualcosa
            self.assertTrue(mock_stdout.write.called)
    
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
        with patch('sys.stdout') as mock_stdout:
            done_task(999)
            # Verifica che venga stampato un messaggio di errore
            self.assertTrue(mock_stdout.write.called)

if __name__ == '__main__':
    unittest.main()
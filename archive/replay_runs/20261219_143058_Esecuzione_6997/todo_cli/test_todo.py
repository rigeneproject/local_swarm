import unittest
import json
import os
import sys

# Aggiungi il percorso del file todo.py al path Python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Pulisci il file di test prima di ogni test"""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        """Pulisci il file dopo ogni test"""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_load_tasks_empty_file(self):
        """Test che carica task da un file vuoto"""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_tasks(self):
        """Test che salva correttamente le task"""
        tasks = [{'id': 1, 'description': 'Test task', 'completed': False}]
        save_tasks(tasks)
        
        loaded_tasks = load_tasks()
        self.assertEqual(loaded_tasks, tasks)
    
    def test_add_task(self):
        """Test che aggiunge una task correttamente"""
        add_task('Test task')
        
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test task')
        self.assertFalse(tasks[0]['completed'])
    
    def test_list_tasks_empty(self):
        """Test che elenca task vuote"""
        # Questo test verifica solo che non ci siano errori
        # La stampa avviene nella funzione stessa
        list_tasks()
    
    def test_done_task(self):
        """Test che segna una task come completata"""
        add_task('Test task')
        
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        
        done_task(1)
        
        tasks = load_tasks()
        self.assertTrue(tasks[0]['completed'])
    
    def test_done_task_not_found(self):
        """Test che gestisce il caso in cui la task non esiste"""
        done_task(999)  # ID che non esiste

if __name__ == '__main__':
    unittest.main()
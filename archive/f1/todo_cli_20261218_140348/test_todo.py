import unittest
import os
import json
from unittest.mock import patch
from todo_cli.todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Pulizia prima di ogni test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        """Pulizia dopo ogni test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_add_task(self):
        """Test per l'aggiunta di un task."""
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['completed'])
        
    def test_list_tasks_empty(self):
        """Test per l'elencazione di tasks vuoti."""
        # Questo test verifica che non ci siano errori
        try:
            list_tasks()
            self.assertTrue(True)  # Se arriva qui, non c'è stato errore
        except Exception as e:
            self.fail(f"list_tasks() ha sollevato un'eccezione: {e}")
    
    def test_done_task(self):
        """Test per completare un task."""
        add_task("Test task")
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        done_task(task_id)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['completed'])
        
    def test_done_task_not_found(self):
        """Test per completare un task inesistente."""
        # Questo test verifica che non ci siano errori
        try:
            done_task(999)
            self.assertTrue(True)  # Se arriva qui, non c'è stato errore
        except Exception as e:
            self.fail(f"done_task() ha sollevato un'eccezione: {e}")
            
    def test_load_save_tasks(self):
        """Test per il caricamento e salvataggio dei tasks."""
        tasks = [{'id': 1, 'description': 'Test', 'completed': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(tasks, loaded_tasks)

if __name__ == '__main__':
    unittest.main()
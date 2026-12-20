import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Creare un file di test temporaneo
        self.test_file = 'todo_test.json'
        # Sostituire il file globale con quello di test
        global TODO_FILE
        TODO_FILE = self.test_file
    
    def tearDown(self):
        # Rimuovere il file di test dopo ogni test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_add_task(self):
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks_empty(self):
        # Test per lista vuota
        tasks = load_tasks()
        self.assertEqual(len(tasks), 0)
        
    def test_done_task(self):
        add_task("Test task")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
    
    def test_done_task_not_found(self):
        # Test per task non trovato
        done_task(999)
        
    def test_save_and_load_tasks(self):
        tasks = [{'id': 1, 'description': 'Test', 'done': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(tasks, loaded_tasks)

if __name__ == '__main__':
    unittest.main()


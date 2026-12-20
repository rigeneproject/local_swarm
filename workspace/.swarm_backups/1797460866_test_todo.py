import unittest
import os
import json
from unittest.mock import patch, mock_open

# Assicurati che il modulo todo sia importabile
import sys
sys.path.append('.')

import todo

class TestTodo(unittest.TestCase):

    def setUp(self):
        # Pulisci il file di test prima di ogni test
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)

    def tearDown(self):
        # Pulisci il file dopo ogni test
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)

    def test_load_tasks_empty(self):
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])

    def test_save_tasks(self):
        tasks = [{'description': 'Test task', 'done': False}]
        todo.save_tasks(tasks)
        with open(todo.TODO_FILE, 'r') as f:
            saved_tasks = json.load(f)
        self.assertEqual(saved_tasks, tasks)

    def test_add_task(self):
        todo.add_task('Test task')
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test task')
        self.assertFalse(tasks[0]['done'])

    def test_list_tasks_empty(self):
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            mock_stdout.assert_called_with("No tasks.\n")

    def test_list_tasks_with_items(self):
        todo.add_task('First task')
        todo.add_task('Second task')
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            # Verifica che le righe siano state stampate
            self.assertIn("1. ○ First task", str(mock_stdout.mock_calls))
            self.assertIn("2. ○ Second task", str(mock_stdout.mock_calls))

    def test_done_task(self):
        todo.add_task('Test task')
        tasks = todo.load_tasks()
        todo.done_task(0)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['done'])

    def test_done_task_invalid_index(self):
        todo.add_task('Test task')
        with patch('sys.stdout') as mock_stdout:
            todo.done_task(5)  # Indice non valido
            mock_stdout.assert_called_with("Invalid task number.\n")

if __name__ == '__main__':
    unittest.main()
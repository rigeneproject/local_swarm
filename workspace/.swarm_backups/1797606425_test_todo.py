import unittest
import os
import json
import sys
from unittest.mock import patch

# Aggiungi il percorso del file todo.py al path di Python
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import todo

class TestTodo(unittest.TestCase):

    def setUp(self):
        # Pulisci il file todo.json prima di ogni test
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)

    def tearDown(self):
        # Pulisci il file todo.json dopo ogni test
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)

    def test_add_task(self):
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['done'])

    def test_list_tasks(self):
        # Test with no tasks
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            mock_stdout.assert_called()

        # Test with one task
        todo.add_task("Test task")
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            mock_stdout.assert_called()

    def test_done_task(self):
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertFalse(tasks[0]['done'])

        todo.done_task(0)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['done'])

    def test_load_tasks(self):
        # Test loading from non-existent file
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])

        # Test loading from existing file
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)

if __name__ == '__main__':
    unittest.main()
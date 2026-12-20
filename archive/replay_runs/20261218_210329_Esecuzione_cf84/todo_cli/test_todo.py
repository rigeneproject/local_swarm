import unittest
import os
import json
from unittest.mock import patch
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary file for testing
        self.test_file = 'test_todo.json'
        # Ensure the test file is clean before each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def tearDown(self):
        # Clean up after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_add_task(self):
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks_empty(self):
        # Mock stdout to capture print output
        with patch('sys.stdout') as mock_stdout:
            list_tasks()
            mock_stdout.assert_called_once()
    
    def test_done_task(self):
        add_task("Test task")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
    
    def test_done_task_not_found(self):
        # Mock stdout to capture print output
        with patch('sys.stdout') as mock_stdout:
            done_task(999)
            mock_stdout.assert_called_once()

if __name__ == '__main__':
    unittest.main()
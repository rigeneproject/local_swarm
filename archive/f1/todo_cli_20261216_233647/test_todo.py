import unittest
import os
import json
from unittest.mock import patch
from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary file for testing
        self.test_file = 'test_todo.json'
        # Ensure the test file is deleted before each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        # Patch the TODO_FILE constant to use our test file
        patcher = patch('todo.TODO_FILE', self.test_file)
        self.addCleanup(patcher.stop)
        patcher.start()

    def tearDown(self):
        # Clean up the test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_load_tasks_empty(self):
        tasks = load_tasks()
        self.assertEqual(tasks, [])

    def test_save_tasks(self):
        tasks = [{'description': 'Test task', 'done': False}]
        save_tasks(tasks)
        with open(self.test_file, 'r') as f:
            data = json.load(f)
        self.assertEqual(data, tasks)

    def test_add_task(self):
        add_task('Buy milk')
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Buy milk')
        self.assertFalse(tasks[0]['done'])

    def test_done_task(self):
        add_task('Buy milk')
        done_task(0)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

    def test_list_tasks_empty(self):
        with patch('sys.stdout') as mock_stdout:
            list_tasks()
            # No assertions needed, just ensuring no crash

if __name__ == '__main__':
    unittest.main()
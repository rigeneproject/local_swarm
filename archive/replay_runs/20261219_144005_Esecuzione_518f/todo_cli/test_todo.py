import unittest
import json
import os
import sys
from unittest.mock import patch

# Add the todo_cli directory to the path so we can import todo
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import todo

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary test file
        self.test_file = 'todo_test.json'
        # Mock the TODO_FILE constant to use our test file
        todo.TODO_FILE = self.test_file
        
        # Initialize with empty tasks
        with open(self.test_file, 'w') as f:
            json.dump([], f)
    
    def tearDown(self):
        # Clean up test file
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_load_tasks_empty(self):
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_add_task(self):
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['completed'])
    
    def test_list_tasks(self):
        # Test with no tasks
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            mock_stdout.assert_called_once()
        
        # Test with one task
        todo.add_task("Test task")
        with patch('sys.stdout') as mock_stdout:
            todo.list_tasks()
            mock_stdout.assert_called_once()
    
    def test_done_task(self):
        # Add a task first
        todo.add_task("Test task")
        
        # Mark as done
        todo.done_task(1)
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['completed'])
    
    def test_done_task_not_found(self):
        with patch('sys.stdout') as mock_stdout:
            todo.done_task(999)
            mock_stdout.assert_called_once()

if __name__ == '__main__':
    unittest.main()
import unittest
import os
import json
import sys
from unittest.mock import patch

# Add the todo_cli directory to the path so we can import todo
sys.path.insert(0, 'todo_cli')

import todo

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary todo file for testing
        self.todo_file = 'todo_test.json'
        todo.TODO_FILE = self.todo_file
        
        # Ensure the test file is empty
        with open(self.todo_file, 'w') as f:
            json.dump([], f)
    
    def tearDown(self):
        # Clean up the test file after each test
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)
    
    def test_load_tasks_empty(self):
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_add_task(self):
        todo.add_task('Test task')
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test task')
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks(self):
        # Test listing empty tasks
        # We'll just check that the function doesn't crash
        try:
            todo.list_tasks()
            success = True
        except Exception as e:
            success = False
        self.assertTrue(success)
    
    def test_done_task(self):
        # Add a task first
        todo.add_task('Test task')
        
        # Mark it as done
        todo.done_task(0)
        
        # Check if it's marked as done
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['done'])
    
    def test_done_task_invalid_index(self):
        # Add a task first
        todo.add_task('Test task')
        
        # Try to mark an invalid index as done
        # We'll just check that the function doesn't crash
        try:
            todo.done_task(5)
            success = True
        except Exception as e:
            success = False
        self.assertTrue(success)

if __name__ == '__main__':
    unittest.main()
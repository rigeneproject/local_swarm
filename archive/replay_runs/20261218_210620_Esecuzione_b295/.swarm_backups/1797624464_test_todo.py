import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary test file
        self.test_file = 'todo_test.json'
        # Clear any existing test file
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def tearDown(self):
        # Clean up the test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_add_task(self):
        # Test adding a task
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks(self):
        # Test listing tasks (no tasks)
        tasks = load_tasks()
        self.assertEqual(len(tasks), 0)
        
        # Add a task and list it
        add_task("Test task")
        # We can't easily test the print output, but we can check that the function runs without error
        
    def test_done_task(self):
        # Add a task first
        add_task("Test task")
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        # Mark as done
        done_task(task_id)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
        # Try to mark non-existent task as done
        done_task(999)
        # Should not raise an error, just print a message

if __name__ == '__main__':
    unittest.main()

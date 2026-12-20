import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary file for testing
        self.test_file = 'todo_test.json'
        # Ensure the test file doesn't exist before starting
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
        
    def test_list_tasks(self):
        # Test with no tasks
        tasks = load_tasks()
        self.assertEqual(len(tasks), 0)
        
        # Add a task and list it
        add_task("Test task")
        # We can't easily test print output, but we can check the internal state
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        
    def test_done_task(self):
        add_task("Test task")
        tasks = load_tasks()
        self.assertFalse(tasks[0]['done'])
        
        done_task(0)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

if __name__ == '__main__':
    unittest.main()

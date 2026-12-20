import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary test file
        self.test_file = 'todo_test.json'
        # Ensure the test file is clean before each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def tearDown(self):
        # Clean up the test file after each test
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
        # Add a task first
        add_task("Test task")
        
        # Mark as done
        done_task(1)
        
        # Check if it's marked as done
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
        # Try to mark a non-existent task as done
        done_task(999)
    
    def test_load_save_tasks(self):
        # Test loading and saving tasks
        tasks = [{'id': 1, 'description': 'Test', 'done': False}]
        save_tasks(tasks)
        
        loaded_tasks = load_tasks()
        self.assertEqual(len(loaded_tasks), 1)
        self.assertEqual(loaded_tasks[0]['description'], 'Test')

if __name__ == '__main__':
    unittest.main()

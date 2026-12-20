import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary todo file for testing
        self.test_file = 'todo_test.json'
        # Ensure the test file is empty before each test
        with open(self.test_file, 'w') as f:
            json.dump([], f)
        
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
        # Test empty list
        tasks = load_tasks()
        self.assertEqual(len(tasks), 0)
        
        # Add a task and test listing
        add_task("Test task")
        # We can't easily test print output, but we can check the internal state
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        
    def test_done_task(self):
        # Add a task first
        add_task("Test task")
        tasks = load_tasks()
        self.assertFalse(tasks[0]['done'])
        
        # Mark as done
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
    def test_done_task_not_found(self):
        # Try to mark a non-existent task as done
        done_task(999)  # Should not raise an exception, just print a message

if __name__ == '__main__':
    unittest.main()

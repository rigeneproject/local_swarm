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
        list_tasks()  # Should not crash
        
        # Test with one task
        add_task("Another test task")
        list_tasks()  # Should not crash

    def test_done_task(self):
        add_task("Test task to mark as done")
        tasks = load_tasks()
        self.assertFalse(tasks[0]['done'])
        
        done_task(0)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

    def test_load_save_tasks(self):
        # Test loading and saving tasks
        tasks = [{'description': 'Test task', 'done': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(tasks, loaded_tasks)

if __name__ == '__main__':
    unittest.main()

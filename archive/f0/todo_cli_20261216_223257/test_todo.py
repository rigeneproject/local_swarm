import unittest
import os
import sys
import json

# Add the todo_cli directory to the path so we can import todo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'todo_cli'))

import todo

class TestTodoCLI(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary todo.json file for testing
        self.test_file = 'todo_test.json'
        todo.TODO_FILE = self.test_file
    
    def tearDown(self):
        # Remove the test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_add_task(self):
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertFalse(tasks[0]['done'])
        self.assertEqual(tasks[0]['description'], "Test task")
    
    def test_list_tasks(self):
        # Test listing when no tasks exist
        todo.save_tasks([])
        # We can't easily test the print output, but we can ensure it doesn't crash
        try:
            todo.list_tasks()
        except Exception as e:
            self.fail(f"list_tasks() raised an exception: {e}")
    
    def test_done_task(self):
        # Add a task first
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertFalse(tasks[0]['done'])
        
        # Mark it as done
        todo.done_task(0)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['done'])

    def test_load_save_tasks(self):
        # Test loading and saving tasks
        tasks = [{'description': 'Task 1', 'done': False}]
        todo.save_tasks(tasks)
        loaded_tasks = todo.load_tasks()
        self.assertEqual(tasks, loaded_tasks)

if __name__ == '__main__':
    unittest.main()
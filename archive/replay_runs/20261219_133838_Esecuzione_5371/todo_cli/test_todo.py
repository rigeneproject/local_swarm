import unittest
import os
import json
from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary todo file for testing
        self.test_file = 'todo_test.json'
        # Ensure the test file is empty before each test
        with open(self.test_file, 'w') as f:
            json.dump([], f)
        # Override the TODO_FILE constant to use our test file
        import todo
        todo.TODO_FILE = self.test_file
    
    def tearDown(self):
        # Clean up the test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_load_tasks_empty(self):
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_add_task(self):
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks(self):
        # Capture print output
        import io
        import sys
        captured_output = io.StringIO()
        sys.stdout = captured_output
        list_tasks()
        sys.stdout = sys.__stdout__
        self.assertEqual(captured_output.getvalue(), "No tasks found.\n")
    
    def test_done_task(self):
        add_task("Test task")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

if __name__ == '__main__':
    unittest.main()

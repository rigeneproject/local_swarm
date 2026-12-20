import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary todo file for testing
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
        
    def test_list_tasks_empty(self):
        # Capture stdout
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            list_tasks()
        output = f.getvalue()
        self.assertIn("No tasks found.", output)
        
    def test_done_task(self):
        add_task("Test task")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
    def test_done_task_not_found(self):
        # Capture stdout
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            done_task(999)
        output = f.getvalue()
        self.assertIn("Task with id 999 not found", output)

if __name__ == '__main__':
    unittest.main()

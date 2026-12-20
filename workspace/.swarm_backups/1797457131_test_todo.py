import unittest
import sys
from io import StringIO
from contextlib import redirect_stdout
import os

# Add the current directory to the path so we can import todo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import todo

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a fresh empty todo.json for each test
        with open('todo.json', 'w') as f:
            f.write('[]')
    
    def test_add_task(self):
        todo.add_task("Test task")
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")
        self.assertFalse(tasks[0]["done"])
    
    def test_list_empty(self):
        # Capture stdout
        captured_output = StringIO()
        with redirect_stdout(captured_output):
            todo.list_tasks()
        output = captured_output.getvalue()
        self.assertIn("No tasks found.", output)
    
    def test_mark_done_valid(self):
        todo.add_task("Test task")
        todo.mark_done(1)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["done"])
    
    def test_invalid_task_id(self):
        # Test that mark_done exits with error when ID is invalid
        with self.assertRaises(SystemExit) as cm:
            todo.mark_done(99)
        self.assertIn("Task ID must be between 1 and", str(cm.exception))
        
    def test_mark_done_invalid_id(self):
        # Test that mark_done exits with error when ID is out of range
        todo.add_task("Test task")
        with self.assertRaises(SystemExit) as cm:
            todo.mark_done(2)
        self.assertIn("Task ID must be between 1 and", str(cm.exception))

if __name__ == '__main__':
    unittest.main()
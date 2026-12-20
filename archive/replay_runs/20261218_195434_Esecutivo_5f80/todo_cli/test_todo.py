import unittest
import os
import sys

# Add the todo_cli directory to the path so we can import todo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from todo import add_task, list_tasks, mark_done, load_tasks

class TestTodoCLI(unittest.TestCase):
    
    def setUp(self):
        # Create a fresh todo.json for each test
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        # Clean up after each test
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_add_task(self):
        add_task("Test task 1")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task 1")
        self.assertFalse(tasks[0]['done'])
        self.assertEqual(tasks[0]['id'], 1)
        
    def test_list_tasks(self):
        # Add a task first
        add_task("Test task 1")
        # Capture stdout by redirecting it in the test
        import io
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            list_tasks()
        output = f.getvalue()
        self.assertIn("○ [1] Test task 1", output)
        
    def test_mark_done(self):
        # Add a task first
        add_task("Test task 1")
        # Mark as done
        mark_done(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

if __name__ == '__main__':
    unittest.main()
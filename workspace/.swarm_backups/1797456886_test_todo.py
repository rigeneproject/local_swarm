import unittest
import os
import json
import sys

# Add the current directory to Python path so we can import todo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from todo import load_tasks, save_tasks, add_task, list_tasks, done_task, clear_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary file for testing
        self.test_file = 'todo_test.json'
        # Ensure the test file is clean
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def tearDown(self):
        # Clean up the test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_load_tasks_empty(self):
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_and_load_tasks(self):
        tasks = [{'description': 'Test task', 'done': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(loaded_tasks, tasks)
    
    def test_add_task(self):
        add_task('Buy milk')
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Buy milk')
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks(self):
        # Capture stdout
        from io import StringIO
        old_stdout = sys.stdout
        sys.stdout = captured_output = StringIO()
        
        list_tasks()  # Should print "No tasks."
        
        sys.stdout = old_stdout
        output = captured_output.getvalue()
        self.assertIn("No tasks.", output)
    
    def test_done_task(self):
        add_task('Buy milk')
        done_task(0)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
    
    def test_done_task_invalid_index(self):
        add_task('Buy milk')
        done_task(5)  # Invalid index
        tasks = load_tasks()
        self.assertFalse(tasks[0]['done'])  # Should remain not done

if __name__ == '__main__':
    unittest.main()
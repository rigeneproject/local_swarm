import unittest
import os
import json
from todo import add_task, list_tasks, done_task, load_tasks, save_tasks

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary todo file for testing
        self.todo_file = 'todo.json'
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)
    
    def tearDown(self):
        # Clean up the test file after each test
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)
    
    def test_add_task(self):
        add_task("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Test task")
        self.assertFalse(tasks[0]['done'])
    
    def test_list_tasks(self):
        # Test listing when no tasks exist
        list_tasks()  # Should not crash
        
        # Add a task and list it
        add_task("Test task")
        list_tasks()  # Should not crash
    
    def test_done_task(self):
        add_task("Test task")
        tasks = load_tasks()
        self.assertFalse(tasks[0]['done'])
        
        done_task(0)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
    
    def test_done_task_invalid_id(self):
        add_task("Test task")
        done_task(5)  # Should not crash and should show error message
        tasks = load_tasks()
        self.assertFalse(tasks[0]['done'])

if __name__ == '__main__':
    unittest.main()

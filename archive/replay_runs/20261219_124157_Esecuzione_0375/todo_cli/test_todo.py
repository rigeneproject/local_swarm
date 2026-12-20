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
    
    def test_list_tasks_empty(self):
        # This test checks that list_tasks doesn't crash on empty file
        list_tasks()
        
    def test_done_task(self):
        add_task("Test task")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])

if __name__ == '__main__':
    unittest.main()
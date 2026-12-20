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
        # Test empty list
        list_tasks()  # Should not crash
        
        # Test with one task
        add_task("Test task")
        list_tasks()  # Should not crash
    
    def test_done_task(self):
        add_task("Test task")
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        done_task(task_id)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
        # Test with non-existent task
        done_task(999)  # Should not crash

if __name__ == '__main__':
    unittest.main()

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
        list_tasks()  # Should not raise an exception
        
        # Add a task and list it
        add_task("Test task")
        list_tasks()  # Should not raise an exception
    
    def test_done_task(self):
        add_task("Test task")
        done_task(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]['done'])
        
        # Try to mark a non-existent task as done
        done_task(999)  # Should print "Task 999 not found."
    
    def test_load_save_tasks(self):
        # Test loading and saving tasks
        tasks = [{'id': 1, 'description': 'Test', 'done': False}]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        self.assertEqual(tasks, loaded_tasks)

if __name__ == '__main__':
    unittest.main()
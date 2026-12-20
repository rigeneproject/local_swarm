import unittest
import os
import json
import todo

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        # Create a temporary file for testing
        self.test_file = 'test_todo.json'
        # Override the TODO_FILE constant to use our test file
        todo.TODO_FILE = self.test_file
        
    def tearDown(self):
        # Clean up test file after each test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
    
    def test_load_tasks_empty(self):
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
        
    def test_load_tasks_with_data(self):
        # Create a test file with data
        test_data = [
            {'id': 1, 'description': 'Test task', 'done': False}
        ]
        with open(self.test_file, 'w') as f:
            json.dump(test_data, f)
            
        tasks = todo.load_tasks()
        self.assertEqual(tasks, test_data)
        
    def test_add_task(self):
        todo.add_task('Test description')
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test description')
        self.assertFalse(tasks[0]['done'])
        
    def test_list_tasks(self):
        # This test mainly checks that the function doesn't crash
        todo.list_tasks()  # Should not raise an exception
        
    def test_mark_done(self):
        todo.add_task('Test task')
        todo.mark_done(1)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['done'])
        
    def test_mark_done_invalid_id(self):
        todo.add_task('Test task')
        todo.mark_done(999)  # Non-existent ID
        tasks = todo.load_tasks()
        self.assertFalse(tasks[0]['done'])  # Should remain not done

if __name__ == '__main__':
    unittest.main()
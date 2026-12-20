import unittest
import os
import json
import io
from contextlib import redirect_stdout

# Assicurati che il modulo todo sia importabile
import sys
sys.path.append('.')

import todo

class TestTodo(unittest.TestCase):

    def setUp(self):
        # Pulisci il file di test prima di ogni test
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)

    def tearDown(self):
        # Pulisci il file dopo ogni test
        if os.path.exists(todo.TODO_FILE):
            os.remove(todo.TODO_FILE)

    def test_load_tasks_empty(self):
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])

    def test_save_tasks(self):
        tasks = [{'description': 'Test task', 'done': False}]
        todo.save_tasks(tasks)
        with open(todo.TODO_FILE, 'r') as f:
            saved_tasks = json.load(f)
        self.assertEqual(saved_tasks, tasks)

    def test_add_task(self):
        todo.add_task('Test task')
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test task')
        self.assertFalse(tasks[0]['done'])

    def test_list_tasks_empty(self):
        f = io.StringIO()
        with redirect_stdout(f):
            todo.list_tasks()
        output = f.getvalue()
        self.assertEqual(output.strip(), "No tasks.")

    def test_list_tasks_with_items(self):
        todo.add_task('First task')
        todo.add_task('Second task')
        f = io.StringIO()
        with redirect_stdout(f):
            todo.list_tasks()
        output = f.getvalue()
        self.assertIn("1. ○ First task", output)
        self.assertIn("2. ○ Second task", output)

    def test_done_task(self):
        todo.add_task('Test task')
        tasks = todo.load_tasks()
        todo.done_task(0)
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]['done'])

    def test_done_task_invalid_index(self):
        todo.add_task('Test task')
        f = io.StringIO()
        with redirect_stdout(f):
            todo.done_task(5)  # Indice non valido
        output = f.getvalue()
        self.assertEqual(output.strip(), "Invalid task number.")

if __name__ == '__main__':
    unittest.main()
import unittest
import json
import os
import sys
from todo import load_tasks, save_tasks, add_task, mark_done

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        # Ensure a clean state for each test
        data_file = os.path.join(os.path.dirname(__file__), 'todo.json')
        if os.path.exists(data_file):
            os.remove(data_file)

    def test_add_and_list(self):
        add_task("Buy milk")
        add_task("Read book")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Buy milk")
        self.assertFalse(tasks[0]["done"])

    def test_mark_done(self):
        add_task("Write test")
        mark_done(1)
        tasks = load_tasks()
        self.assertTrue(tasks[0]["done"])

    def test_invalid_task_id(self):
        # Should raise SystemExit due to argument validation, not IndexError
        with self.assertRaises(SystemExit) as cm:
            mark_done(99)
        self.assertIn("Task ID must be between 1 and", str(cm.exception))

if __name__ == '__main__':
    unittest.main()
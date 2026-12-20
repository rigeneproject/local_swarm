import unittest
import os
import json
import tempfile
import shutil
from unittest.mock import patch, mock_open
import sys
import importlib

# Aggiungo la cartella todo_cli al path per poter importare il modulo
sys.path.insert(0, os.path.dirname(__file__))

class TestTodoCLI(unittest.TestCase):
    """Test per il modulo todo_cli."""
    
    def setUp(self):
        """Setup per ogni test: crea un file JSON temporaneo."""
        self.test_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.test_dir, "todo.json")
        
        # Patchiamo il percorso del file TODO_FILE
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            # Ricarichiamo il modulo per applicare il patch
            importlib.reload(todo_cli.todo)
            self.todo = todo_cli.todo
    
    def tearDown(self):
        """Cleanup: rimuove la cartella temporanea."""
        shutil.rmtree(self.test_dir)
    
    def test_load_tasks_empty(self):
        """Test che load_tasks restituisce lista vuota se il file non esiste."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            tasks = self.todo.load_tasks()
            self.assertEqual(tasks, [])
    
    def test_load_tasks_valid(self):
        """Test che load_tasks carica correttamente i task dal file."""
        test_data = [
            {"id": 1, "description": "Task 1", "done": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "done": True, "created_at": "2024-01-02T00:00:00", "completed_at": "2024-01-02T01:00:00"}
        ]
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)
        
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            tasks = self.todo.load_tasks()
            self.assertEqual(len(tasks), 2)
            self.assertEqual(tasks[0]["description"], "Task 1")
            self.assertEqual(tasks[1]["done"], True)
    
    def test_save_tasks(self):
        """Test che save_tasks salva correttamente i task nel file."""
        test_data = [
            {"id": 1, "description": "Test task", "done": False, "created_at": "2024-01-01T00:00:00"}
        ]
        
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            self.todo.save_tasks(test_data)
            
            self.assertTrue(os.path.exists(self.test_file))
            
            with open(self.test_file, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                self.assertEqual(loaded, test_data)
    
    def test_add_task(self):
        """Test che add aggiunge un nuovo task."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            self.todo.add("Nuovo task")
            
            tasks = self.todo.load_tasks()
            self.assertEqual(len(tasks), 1)
            self.assertEqual(tasks[0]["description"], "Nuovo task")
            self.assertFalse(tasks[0]["done"])
            self.assertIn("created_at", tasks[0])
    
    def test_add_multiple_tasks(self):
        """Test che add aggiunge più task con ID incrementali."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            self.todo.add("Task 1")
            self.todo.add("Task 2")
            self.todo.add("Task 3")
            
            tasks = self.todo.load_tasks()
            self.assertEqual(len(tasks), 3)
            self.assertEqual(tasks[0]["id"], 1)
            self.assertEqual(tasks[1]["id"], 2)
            self.assertEqual(tasks[2]["id"], 3)
    
    def test_list_tasks_empty(self):
        """Test che list_tasks mostra messaggio vuoto."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            with patch('builtins.print') as mock_print:
                self.todo.list_tasks()
                mock_print.assert_called()
    
    def test_list_tasks_with_content(self):
        """Test che list_tasks mostra correttamente i task."""
        test_data = [
            {"id": 1, "description": "Task 1", "done": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "done": True, "created_at": "2024-01-02T00:00:00", "completed_at": "2024-01-02T01:00:00"}
        ]
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)
        
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            with patch('builtins.print') as mock_print:
                self.todo.list_tasks()
                # Verifica che print sia stato chiamato
                self.assertTrue(mock_print.called)
    
    def test_done_task(self):
        """Test che done marca un task come completato."""
        test_data = [
            {"id": 1, "description": "Task 1", "done": False, "created_at": "2024-01-01T00:00:00"},
            {"id": 2, "description": "Task 2", "done": False, "created_at": "2024-01-02T00:00:00"}
        ]
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)
        
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            self.todo.done(1)
            
            tasks = self.todo.load_tasks()
            self.assertTrue(tasks[0]["done"])
            self.assertIn("completed_at", tasks[0])
            self.assertFalse(tasks[1]["done"])
    
    def test_done_nonexistent_task(self):
        """Test che done gestisce task non esistenti."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            with patch('builtins.print') as mock_print:
                self.todo.done(999)
                # Verifica che sia stato stampato un messaggio di errore
                calls = [str(call) for call in mock_print.call_args_list]
                self.assertTrue(any("non trovato" in call for call in calls))
    
    def test_main_add(self):
        """Test del comando add nella main."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            with patch('builtins.print') as mock_print:
                sys.argv = ['todo.py', 'add', 'Test task']
                self.todo.main()
                
                tasks = self.todo.load_tasks()
                self.assertEqual(len(tasks), 1)
                self.assertEqual(tasks[0]["description"], "Test task")
    
    def test_main_list(self):
        """Test del comando list nella main."""
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            with patch('builtins.print') as mock_print:
                sys.argv = ['todo.py', 'list']
                self.todo.main()
                
                # Verifica che print sia stato chiamato
                self.assertTrue(mock_print.called)
    
    def test_main_done(self):
        """Test del comando done nella main."""
        test_data = [
            {"id": 1, "description": "Task 1", "done": False, "created_at": "2024-01-01T00:00:00"}
        ]
        
        with open(self.test_file, 'w', encoding='utf-8') as f:
            json.dump(test_data, f)
        
        with patch('todo_cli.todo.TODO_FILE', self.test_file):
            with patch('builtins.print') as mock_print:
                sys.argv = ['todo.py', 'done', '1']
                self.todo.main()
                
                tasks = self.todo.load_tasks()
                self.assertTrue(tasks[0]["done"])
                self.assertIn("completed_at", tasks[0])

# Importiamo il modulo solo dopo aver definito la classe
import todo_cli.todo as todo_cli

if __name__ == '__main__':
    unittest.main()

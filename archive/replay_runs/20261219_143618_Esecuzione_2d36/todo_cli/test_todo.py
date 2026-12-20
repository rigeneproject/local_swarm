import unittest
import json
import os
import sys
from datetime import datetime

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from todo_cli.todo import load_tasks, save_tasks, add, list_tasks, done

class TestTodoCLI(unittest.TestCase):
    """Test per il modulo todo_cli."""
    
    def setUp(self):
        """Crea un file todo.json temporaneo per i test."""
        self.test_file = 'todo_cli/test_todo.json'
        self.original_file = 'todo_cli/todo.json'
        
        # Backup del file originale se esiste
        if os.path.exists(self.original_file):
            os.rename(self.original_file, self.original_file + '.backup')
        
        # Crea un file todo.json vuoto per i test
        with open(self.test_file, 'w', encoding='utf-8') as f:
            json.dump([], f)
    
    def tearDown(self):
        """Ripristina il file originale e rimuove il file di test."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        # Ripristina il file originale
        if os.path.exists(self.original_file + '.backup'):
            os.rename(self.original_file + '.backup', self.original_file)
    
    def test_load_tasks_empty(self):
        """Test che load_tasks restituisce una lista vuota se il file non esiste."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_and_load_tasks(self):
        """Test che save_tasks e load_tasks funzionano correttamente."""
        tasks = [
            {'id': 1, 'description': 'Test task 1', 'completed': False, 'created_at': datetime.now().isoformat()},
            {'id': 2, 'description': 'Test task 2', 'completed': True, 'created_at': datetime.now().isoformat()}
        ]
        save_tasks(tasks)
        loaded_tasks = load_tasks()
        
        self.assertEqual(len(loaded_tasks), 2)
        self.assertEqual(loaded_tasks[0]['description'], 'Test task 1')
        self.assertEqual(loaded_tasks[1]['completed'], True)
    
    def test_add_task(self):
        """Test che add aggiunge un task correttamente."""
        add('Test task')
        tasks = load_tasks()
        
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], 'Test task')
        self.assertFalse(tasks[0]['completed'])
    
    def test_add_multiple_tasks(self):
        """Test che add aggiunge più task."""
        add('Task 1')
        add('Task 2')
        add('Task 3')
        tasks = load_tasks()
        
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]['description'], 'Task 1')
        self.assertEqual(tasks[1]['description'], 'Task 2')
        self.assertEqual(tasks[2]['description'], 'Task 3')
    
    def test_done_task(self):
        """Test che done segna un task come completato."""
        add('Task da completare')
        done(1)
        tasks = load_tasks()
        
        self.assertTrue(tasks[0]['completed'])
    
    def test_done_nonexistent_task(self):
        """Test che done gestisce task inesistenti."""
        add('Task esistente')
        done(999)  # Task inesistente
        
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertFalse(tasks[0]['completed'])
    
    def test_list_tasks_empty(self):
        """Test che list_tasks gestisce una lista vuota."""
        # Non aggiungere nessun task
        import io
        import sys
        
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        list_tasks()
        
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()
        self.assertIn('Nessun task presente', output)
    
    def test_list_tasks_with_items(self):
        """Test che list_tasks mostra i task correttamente."""
        add('Task 1')
        add('Task 2')
        
        import io
        import sys
        
        captured_output = io.StringIO()
        sys.stdout = captured_output
        
        list_tasks()
        
        sys.stdout = sys.__stdout__
        output = captured_output.getvalue()
        self.assertIn('Lista dei task', output)
        self.assertIn('Task 1', output)
        self.assertIn('Task 2', output)

if __name__ == '__main__':
    unittest.main()

import unittest
import os
import json
import sys
import tempfile
import shutil
from pathlib import Path

# Aggiungo la cartella todo_cli al path per importare il modulo
sys.path.insert(0, str(Path(__file__).parent))

import todo

class TestTodoCLI(unittest.TestCase):
    """Test per la CLI Todo."""
    
    def setUp(self):
        """Setup: crea un file temporaneo per i test."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.temp_dir, "test_todo.json")
        
        # Sovrascriviamo il TODO_FILE globale per i test
        self.original_file = todo.TODO_FILE
        todo.TODO_FILE = self.test_file
    
    def tearDown(self):
        """Cleanup: rimuove la cartella temporanea."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        todo.TODO_FILE = self.original_file
    
    def test_add_task(self):
        """Test della funzione add_task."""
        # Pulisce il file
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        # Aggiunge un task
        task_id = todo.add_task("Comprare il pane")
        
        # Verifica che il task sia stato aggiunto
        todos = todo.load_todos()
        self.assertEqual(len(todos), 1)
        self.assertEqual(todos[0]["description"], "Comprare il pane")
        self.assertEqual(todos[0]["id"], task_id)
        self.assertFalse(todos[0]["completed"])
    
    def test_add_multiple_tasks(self):
        """Test l'aggiunta di più task."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        id1 = todo.add_task("Task 1")
        id2 = todo.add_task("Task 2")
        id3 = todo.add_task("Task 3")
        
        todos = todo.load_todos()
        self.assertEqual(len(todos), 3)
        self.assertEqual(todos[0]["id"], id1)
        self.assertEqual(todos[1]["id"], id2)
        self.assertEqual(todos[2]["id"], id3)
    
    def test_list_tasks_empty(self):
        """Test la lista quando non ci sono task."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        # Non dovrebbe lanciare eccezioni
        todo.list_tasks()
    
    def test_list_tasks_with_content(self):
        """Test la lista con task presenti."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        # Non dovrebbe lanciare eccezioni
        todo.list_tasks()
    
    def test_mark_done(self):
        """Test la funzione mark_done."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        task_id = todo.add_task("Task da completare")
        
        # Marca come completato
        result = todo.mark_done(task_id)
        self.assertTrue(result)
        
        # Verifica che il task sia marcato
        todos = todo.load_todos()
        self.assertTrue(todos[0]["completed"])
        self.assertIsNotNone(todos[0]["completed_at"])
    
    def test_mark_done_already_completed(self):
        """Test il tentativo di completare un task già completato."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        task_id = todo.add_task("Task già completato")
        todo.mark_done(task_id)
        
        # Tenta di completare di nuovo
        result = todo.mark_done(task_id)
        self.assertFalse(result)
    
    def test_mark_done_nonexistent(self):
        """Test il tentativo di completare un task inesistente."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        result = todo.mark_done(999)
        self.assertFalse(result)
    
    def test_load_todos_creates_file(self):
        """Test che load_todos crea il file se non esiste."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        # Chiama load_todos
        todos = todo.load_todos()
        
        # Verifica che il file sia stato creato
        self.assertTrue(os.path.exists(self.test_file))
        self.assertEqual(len(todos), 0)
    
    def test_save_todos(self):
        """Test la funzione save_todos."""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        
        todos = [
            {"id": 1, "description": "Task 1", "completed": False, "created_at": "2024-01-01"},
            {"id": 2, "description": "Task 2", "completed": True, "created_at": "2024-01-02"}
        ]
        
        todo.save_todos(todos)
        
        # Verifica che il file sia stato salvato correttamente
        self.assertTrue(os.path.exists(self.test_file))
        loaded = json.load(open(self.test_file))
        self.assertEqual(loaded, todos)

if __name__ == "__main__":
    unittest.main()

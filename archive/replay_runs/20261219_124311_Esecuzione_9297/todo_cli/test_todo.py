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
    """Test per la CLI todo."""
    
    def setUp(self):
        """Setup: crea un file JSON temporaneo per i test."""
        self.temp_dir = tempfile.mkdtemp()
        self.todo_file = os.path.join(self.temp_dir, "todo.json")
        # Sovrascriviamo la variabile globale TODO_FILE
        todo.TODO_FILE = self.todo_file
        # Puliamo il file se esiste
        if os.path.exists(self.todo_file):
            os.remove(self.todo_file)
    
    def tearDown(self):
        """Cleanup: rimuove la directory temporanea."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_load_tasks_empty(self):
        """Test che load_tasks restituisce lista vuota se file non esiste."""
        tasks = todo.load_tasks()
        self.assertEqual(tasks, [])
    
    def test_load_tasks_with_data(self):
        """Test che load_tasks carica correttamente i task dal file."""
        test_data = [
            {"id": 1, "description": "Test task 1", "completed": False},
            {"id": 2, "description": "Test task 2", "completed": True}
        ]
        with open(self.todo_file, 'w') as f:
            json.dump(test_data, f)
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Test task 1")
        self.assertEqual(tasks[1]["completed"], True)
    
    def test_save_tasks(self):
        """Test che save_tasks salva correttamente i task."""
        test_data = [
            {"id": 1, "description": "Test task", "completed": False}
        ]
        
        todo.save_tasks(test_data)
        
        self.assertTrue(os.path.exists(self.todo_file))
        
        with open(self.todo_file, 'r') as f:
            loaded = json.load(f)
        
        self.assertEqual(loaded, test_data)
    
    def test_add_task(self):
        """Test che add_task aggiunge un nuovo task."""
        todo.add_task("Nuovo task")
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Nuovo task")
        self.assertFalse(tasks[0]["completed"])
        self.assertIn("created_at", tasks[0])
    
    def test_add_multiple_tasks(self):
        """Test che add_task aggiunge più task con ID corretti."""
        todo.add_task("Primo task")
        todo.add_task("Secondo task")
        todo.add_task("Terzo task")
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 3)
        self.assertEqual(tasks[0]["id"], 1)
        self.assertEqual(tasks[1]["id"], 2)
        self.assertEqual(tasks[2]["id"], 3)
    
    def test_list_tasks_empty(self):
        """Test che list_tasks gestisce lista vuota."""
        with self.assertLogs(level='INFO') as cm:
            todo.list_tasks()
            self.assertIn("Nessun task presente", cm.output[0])
    
    def test_list_tasks_with_data(self):
        """Test che list_tasks mostra correttamente i task."""
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        with self.assertLogs(level='INFO') as cm:
            todo.list_tasks()
            output = "\n".join(cm.output)
            self.assertIn("Task 1", output)
            self.assertIn("Task 2", output)
            self.assertIn("[ ]", output)  # Non completato
    
    def test_done_task(self):
        """Test che done_task segna un task come completato."""
        todo.add_task("Task da completare")
        
        todo.done_task(1)
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])
        self.assertIn("completed_at", tasks[0])
    
    def test_done_task_not_found(self):
        """Test che done_task gestisce task non trovato."""
        with self.assertLogs(level='INFO') as cm:
            todo.done_task(999)
            output = "\n".join(cm.output)
            self.assertIn("non trovato", output)
    
    def test_done_task_multiple(self):
        """Test che done_task può completare più task."""
        todo.add_task("Task 1")
        todo.add_task("Task 2")
        
        todo.done_task(1)
        todo.done_task(2)
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])
        self.assertTrue(tasks[1]["completed"])
    
    def test_main_help(self):
        """Test che main mostra aiuto quando nessun comando."""
        with self.assertLogs(level='INFO') as cm:
            todo.main()
            output = "\n".join(cm.output)
            self.assertIn("Comandi: add", output)
    
    def test_main_add(self):
        """Test che main esegue il comando add."""
        with self.assertLogs(level='INFO') as cm:
            todo.main(["todo.py", "add", "Test via CLI"])
            output = "\n".join(cm.output)
            self.assertIn("Test via CLI", output)
        
        tasks = todo.load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test via CLI")
    
    def test_main_list(self):
        """Test che main esegue il comando list."""
        todo.add_task("Test via CLI")
        
        with self.assertLogs(level='INFO') as cm:
            todo.main(["todo.py", "list"])
            output = "\n".join(cm.output)
            self.assertIn("Test via CLI", output)
    
    def test_main_done(self):
        """Test che main esegue il comando done."""
        todo.add_task("Test via CLI")
        
        with self.assertLogs(level='INFO') as cm:
            todo.main(["todo.py", "done", "1"])
            output = "\n".join(cm.output)
            self.assertIn("completato", output)
        
        tasks = todo.load_tasks()
        self.assertTrue(tasks[0]["completed"])

if __name__ == "__main__":
    unittest.main()

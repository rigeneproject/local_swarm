import unittest
import os
import json
import sys
from pathlib import Path

# Aggiungi la cartella todo_cli al path per importare il modulo
sys.path.insert(0, str(Path(__file__).parent))

from todo import load_tasks, save_tasks, add, list_tasks, done

class TestTodoCLI(unittest.TestCase):
    def setUp(self):
        # Crea un file JSON temporaneo per i test
        self.test_file = "test_todo.json"
        self.original_file = "todo.json"
        # Backup del file originale se esiste
        if os.path.exists(self.original_file):
            with open(self.original_file, "r", encoding="utf-8") as f:
                self.original_content = f.read()
        else:
            self.original_content = None

    def tearDown(self):
        # Ripristina il file originale
        if self.original_content is not None:
            with open(self.original_file, "w", encoding="utf-8") as f:
                f.write(self.original_content)
        # Rimuovi il file di test
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_load_tasks_empty(self):
        """Test che load_tasks restituisce lista vuota se il file non esiste"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        tasks = load_tasks()
        self.assertEqual(tasks, [])

    def test_load_tasks_valid(self):
        """Test che load_tasks carica correttamente i dati dal file"""
        test_data = [{"id": 1, "description": "Test task", "status": "pending"}]
        with open(self.test_file, "w", encoding="utf-8") as f:
            json.dump(test_data, f)
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")

    def test_save_tasks(self):
        """Test che save_tasks salva correttamente i dati"""
        test_data = [{"id": 1, "description": "Test", "status": "pending"}]
        save_tasks(test_data)
        with open(self.test_file, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        self.assertEqual(loaded, test_data)

    def test_add_task(self):
        """Test che add crea un nuovo task"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        add("Test task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["description"], "Test task")
        self.assertEqual(tasks[0]["status"], "pending")

    def test_add_multiple_tasks(self):
        """Test che add aggiunge più task"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        add("Primo task")
        add("Secondo task")
        tasks = load_tasks()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(tasks[0]["description"], "Primo task")
        self.assertEqual(tasks[1]["description"], "Secondo task")

    def test_list_tasks_empty(self):
        """Test che list_tasks gestisce lista vuota"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        with self.assertLogs(level="INFO") as cm:
            list_tasks()
        self.assertIn("Nessun task presente", cm.output[0])

    def test_list_tasks_with_content(self):
        """Test che list_tasks mostra i task correttamente"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        test_data = [
            {"id": 1, "description": "Task 1", "status": "pending"},
            {"id": 2, "description": "Task 2", "status": "done"}
        ]
        save_tasks(test_data)
        with self.assertLogs(level="INFO") as cm:
            list_tasks()
        self.assertIn("Tasks:", cm.output[0])
        self.assertIn("Task 1", cm.output[1])
        self.assertIn("Task 2", cm.output[2])

    def test_done_task(self):
        """Test che done marca un task come completato"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        add("Task da fare")
        done(1)
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["status"], "done")
        self.assertIn("completed_at", tasks[0])

    def test_done_nonexistent_task(self):
        """Test che done gestisce task inesistente"""
        if os.path.exists(self.test_file):
            os.remove(self.test_file)
        with self.assertLogs(level="INFO") as cm:
            done(999)
        self.assertIn("non trovato", cm.output[0])

    def test_main_help(self):
        """Test che main mostra aiuto quando non ci sono argomenti"""
        with self.assertRaises(SystemExit):
            main()

if __name__ == "__main__":
    unittest.main()

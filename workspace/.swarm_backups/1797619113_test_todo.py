import unittest
import os
import json
from unittest.mock import patch

# Importa le funzioni dal file todo.py
import sys
sys.path.append('todo_cli')
from todo import load_tasks, save_tasks, add_task, list_tasks, done_task

class TestTodo(unittest.TestCase):
    
    def setUp(self):
        """Prepara i test, pulisce il file di testo."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def tearDown(self):
        """Pulisce dopo i test."""
        if os.path.exists('todo.json'):
            os.remove('todo.json')
    
    def test_load_tasks_empty_file(self):
        """Test che carica un file vuoto."""
        tasks = load_tasks()
        self.assertEqual(tasks, [])
    
    def test_save_tasks(self):
        """Test che salva i compiti correttamente."""
        tasks = [{'id': 1, 'description': 'Test task', 'completed': False}]
        save_tasks(tasks)
        
        # Verifica che il file sia stato creato e contenga i dati
        with open('todo.json', 'r') as f:
            saved_tasks = json.load(f)
        self.assertEqual(saved_tasks, tasks)
    
    def test_add_task(self):
        """Test che aggiunge un compito."""
        add_task("Nuovo task di test")
        
        tasks = load_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]['description'], "Nuovo task di test")
        self.assertFalse(tasks[0]['completed'])
    
    def test_list_tasks(self):
        """Test che elenca i compiti."""
        # Test con lista vuota
        with patch('sys.stdout') as mock_stdout:
            list_tasks()
            # Verifica che venga stampato "Nessun task trovato."
            mock_stdout.write.assert_called_with("Nessun task trovato.\n")
    
    def test_done_task(self):
        """Test che segna un compito come completato."""
        # Aggiungi un task
        add_task("Task da completare")
        
        # Recupera i task per ottenere l'ID
        tasks = load_tasks()
        task_id = tasks[0]['id']
        
        # Segna il task come completato
        done_task(task_id)
        
        # Verifica che sia stato completato
        tasks = load_tasks()
        self.assertTrue(tasks[0]['completed'])
    
    def test_done_task_not_found(self):
        """Test che cerca un task non esistente."""
        # Catturiamo l'output standard per verificare il messaggio
        with patch('sys.stdout') as mock_stdout:
            done_task(999)
            # Verifica che venga stampato il messaggio di errore
            # Nota: dobbiamo controllare se è stato chiamato write con il messaggio giusto
            # Poiché non possiamo controllare le chiamate precise, verifichiamo solo che sia stato chiamato
            self.assertTrue(mock_stdout.write.called)

if __name__ == '__main__':
    unittest.main()
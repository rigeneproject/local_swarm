import json
import os
from datetime import datetime

TODO_FILE = 'todo.json'

def load_tasks():
    """Carica le task dal file JSON."""
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, 'r') as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    """Salva le task nel file JSON."""
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    """Aggiunge una nuova task."""
    tasks = load_tasks()
    new_task = {
        'id': len(tasks) + 1,
        'description': description,
        'completed': False,
        'created_at': datetime.now().isoformat()
    }
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Task aggiunto: {description}")

def list_tasks():
    """Elenca tutte le task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessuna task trovata.")
        return
    
    for task in tasks:
        status = "✓" if task['completed'] else "○"
        print(f"{task['id']}. {status} {task['description']}")

def done_task(task_id):
    """Segna una task come completata."""
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['completed'] = True
            save_tasks(tasks)
            print(f"Task completato: {task['description']}")
            return
    print(f"Task con ID {task_id} non trovato.")

def main():
    """Funzione principale per gestire i comandi CLI."""
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python todo.py [add|list|done] [descrizione|id]")
        return
    
    command = sys.argv[1]
    
    if command == 'add':
        if len(sys.argv) < 3:
            print("Inserisci una descrizione per la task.")
            return
        description = ' '.join(sys.argv[2:])
        add_task(description)
        
    elif command == 'list':
        list_tasks()
        
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Inserisci l'ID della task da completare.")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("L'ID deve essere un numero intero.")
    else:
        print("Comando non riconosciuto. Usa: add, list o done.")

if __name__ == '__main__':
    main()
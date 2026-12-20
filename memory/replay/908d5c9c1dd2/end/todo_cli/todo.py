import json
import os
from datetime import datetime

TODO_FILE = 'todo.json'

def load_tasks():
    """Carica i compiti dal file JSON."""
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, 'r') as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    """Salva i compiti nel file JSON."""
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    """Aggiunge un nuovo compito."""
    tasks = load_tasks()
    task = {
        'id': len(tasks) + 1,
        'description': description,
        'completed': False,
        'created_at': datetime.now().isoformat()
    }
    tasks.append(task)
    save_tasks(tasks)
    print(f"Task aggiunto: {description}")

def list_tasks():
    """Elenca tutti i compiti."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task trovato.")
        return
    
    for task in tasks:
        status = "✓" if task['completed'] else "○"
        print(f"{task['id']}. {status} {task['description']}")

def done_task(task_id):
    """Segna un compito come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['completed'] = True
            save_tasks(tasks)
            print(f"Task {task_id} completato.")
            return
    print(f"Task {task_id} non trovato.")

def main():
    """Funzione principale per gestire i comandi da riga di comando."""
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python todo.py [add|list|done] [descrizione|id]")
        return
    
    command = sys.argv[1]
    
    if command == 'add':
        if len(sys.argv) < 3:
            print("Specificare una descrizione per il task")
            return
        description = ' '.join(sys.argv[2:])
        add_task(description)
        
    elif command == 'list':
        list_tasks()
        
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Specificare l'ID del task da completare")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("L'ID deve essere un numero")
    else:
        print("Comando non riconosciuto. Usa: add, list o done")

if __name__ == '__main__':
    main()
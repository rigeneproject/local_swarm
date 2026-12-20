import json
import os
from datetime import datetime

def load_tasks():
    """Carica i task dal file todo.json."""
    if not os.path.exists('todo_cli/todo.json'):
        return []
    with open('todo_cli/todo.json', 'r', encoding='utf-8') as f:
        return json.load(f)

def save_tasks(tasks):
    """Salva i task nel file todo.json."""
    with open('todo_cli/todo.json', 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    task = {
        'id': len(tasks) + 1,
        'description': description,
        'completed': False,
        'created_at': datetime.now().isoformat()
    }
    tasks.append(task)
    save_tasks(tasks)
    print(f"Task aggiunto: '{description}'")

def list_tasks():
    """Elenca tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return
    
    print("\nLista dei task:")
    for task in tasks:
        status = "✓" if task['completed'] else " "
        print(f"{status} [{task['id']}] {task['description']}")

def done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['completed'] = True
            save_tasks(tasks)
            print(f"Task {task_id} completato.")
            return
    print(f"Task {task_id} non trovato.")

def main():
    """CLI principale."""
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python todo_cli/todo.py <comando> [argomenti]")
        print("Comandi: add <descrizione>, list, done <id>")
        return
    
    command = sys.argv[1]
    
    if command == 'add':
        if len(sys.argv) < 3:
            print("Uso: python todo_cli/todo.py add <descrizione>")
            return
        add(' '.join(sys.argv[2:]))
    
    elif command == 'list':
        list_tasks()
    
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Uso: python todo_cli/todo.py done <id>")
            return
        try:
            done(int(sys.argv[2]))
        except ValueError:
            print("L'id deve essere un numero intero.")
    
    else:
        print(f"Comando sconosciuto: {command}")

if __name__ == '__main__':
    main()

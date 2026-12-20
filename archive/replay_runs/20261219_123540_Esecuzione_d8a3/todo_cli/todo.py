import json
import os
from datetime import datetime

TODO_FILE = "todo.json"

def load_todos():
    """Carica i todo dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, 'r') as f:
        return json.load(f)

def save_todos(todos):
    """Salva i todo nel file JSON."""
    with open(TODO_FILE, 'w') as f:
        json.dump(todos, f, indent=2)

def add_task(description):
    """Aggiunge un nuovo task."""
    todos = load_todos()
    new_task = {
        "id": len(todos) + 1,
        "description": description,
        "completed": False,
        "created_at": datetime.now().isoformat()
    }
    todos.append(new_task)
    save_todos(todos)
    return new_task["id"]

def list_tasks():
    """Lista tutti i task."""
    todos = load_todos()
    if not todos:
        print("Nessun task presente.")
        return
    
    print("\nLista dei task:")
    print("-" * 60)
    for task in todos:
        status = "✓" if task["completed"] else " "
        print(f"[{status}] {task['id']}. {task['description']}")
        if task["completed"]:
            print(f"    Completato il: {task['completed_at']}")
        else:
            print(f"    Creato il: {task['created_at']}")
    print("-" * 60)

def mark_done(task_id):
    """Segna un task come completato."""
    todos = load_todos()
    for task in todos:
        if task["id"] == task_id:
            if task["completed"]:
                print(f"Task {task_id} è già completato.")
                return False
            task["completed"] = True
            task["completed_at"] = datetime.now().isoformat()
            save_todos(todos)
            print(f"Task {task_id} marcato come completato.")
            return True
    print(f"Task {task_id} non trovato.")
    return False

def main():
    """Main CLI."""
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python todo.py <comando> [argomenti]")
        print("Comandi: add <descrizione>, list, done <id>")
        return
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Uso: python todo.py add <descrizione>")
            return
        description = " ".join(sys.argv[2:])
        task_id = add_task(description)
        print(f"Task aggiunto con ID: {task_id}")
    
    elif command == "list":
        list_tasks()
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Uso: python todo.py done <id>")
            return
        try:
            task_id = int(sys.argv[2])
            mark_done(task_id)
        except ValueError:
            print("L'ID deve essere un numero intero.")
    
    else:
        print(f"Comando sconosciuto: {command}")
        print("Comandi disponibili: add, list, done")

if __name__ == "__main__":
    main()

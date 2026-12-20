import json
import os
from datetime import datetime

TODO_FILE = "todo.json"


def load_tasks():
    """Carica i task da todo.json."""
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, 'r') as f:
            return json.load(f)
    return []


def save_tasks(tasks):
    """Salva i task in todo.json."""
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)


def add_task(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    new_task = {
        "id": len(tasks) + 1,
        "description": description,
        "done": False,
        "created_at": datetime.now().isoformat()
    }
    tasks.append(new_task)
    save_tasks(tasks)
    return new_task


def list_tasks():
    """Lista tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return []
    
    print("\nLista dei task:")
    print("-" * 60)
    for task in tasks:
        status = "✓" if task["done"] else " "
        print(f"[{status}] {task['id']}. {task['description']}")
        if task["done"]:
            print(f"    Completato il: {task.get('completed_at', 'N/A')}")
        else:
            print(f"    Creato il: {task['created_at']}")
    print("-" * 60)
    return tasks


def mark_done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    found = False
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            task["completed_at"] = datetime.now().isoformat()
            found = True
            break
    
    if found:
        save_tasks(tasks)
        print(f"Task {task_id} marcato come completato.")
    else:
        print(f"Task {task_id} non trovato.")
    
    return found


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
        task = add_task(description)
        print(f"Task aggiunto: {task['id']}")
    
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
            print("L'id deve essere un numero intero.")
    
    else:
        print(f"Comando sconosciuto: {command}")


if __name__ == "__main__":
    main()

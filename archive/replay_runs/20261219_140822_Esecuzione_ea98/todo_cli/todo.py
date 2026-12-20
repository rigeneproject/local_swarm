import json
import os
from datetime import datetime

TODO_FILE = "todo.json"

def load_tasks():
    """Carica i task dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    try:
        with open(TODO_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def save_tasks(tasks):
    """Salva i task nel file JSON."""
    with open(TODO_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    task = {
        "id": len(tasks) + 1,
        "description": description,
        "done": False,
        "created_at": datetime.now().isoformat()
    }
    tasks.append(task)
    save_tasks(tasks)
    print(f"Task aggiunto: '{description}'")

def list_tasks():
    """Mostra tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return
    
    print("\nLista dei task:")
    print("-" * 60)
    for task in tasks:
        status = "✓" if task["done"] else "○"
        print(f"{status} [{task['id']}] {task['description']}")
        if task["done"]:
            print(f"   Completato il: {task.get('completed_at', 'N/A')}")
        else:
            print(f"   Creato il: {task['created_at']}")
    print("-" * 60)

def done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    found = False
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            task["completed_at"] = datetime.now().isoformat()
            found = True
            print(f"Task '{task['description']}' marcato come completato.")
            break
    
    if not found:
        print(f"Task con ID {task_id} non trovato.")
    
    save_tasks(tasks)

def main():
    """Main function per la CLI."""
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
        add(" ".join(sys.argv[2:]))
    elif command == "list":
        list_tasks()
    elif command == "done":
        if len(sys.argv) < 3:
            print("Uso: python todo.py done <id>")
            return
        try:
            done(int(sys.argv[2]))
        except ValueError:
            print("L'ID deve essere un numero intero.")
    else:
        print(f"Comando sconosciuto: {command}")
        print("Comandi disponibili: add, list, done")

if __name__ == "__main__":
    main()

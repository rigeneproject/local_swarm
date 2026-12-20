import json
import os
from datetime import datetime

TODO_FILE = "todo.json"

def load_tasks():
    """Carica i task dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_tasks(tasks):
    """Salva i task nel file JSON."""
    with open(TODO_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add_task(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    task = {
        "id": len(tasks) + 1,
        "description": description,
        "completed": False,
        "created_at": datetime.now().isoformat()
    }
    tasks.append(task)
    save_tasks(tasks)
    return task

def list_tasks():
    """Lista tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return []
    
    print(f"{'ID':<5} {'Stato':<10} {'Descrizione':<30} {'Creato il'}")
    print("-" * 80)
    for task in tasks:
        status = "✓" if task["completed"] else " "
        created = task["created_at"].split("T")[0]
        print(f"{task['id']:<5} {status:<10} {task['description']:<30} {created}")
    return tasks

def mark_done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True
            save_tasks(tasks)
            return task
    return None

def main():
    """CLI principale."""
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
        print(f"Task aggiunto: {task['description']}")
    
    elif command == "list":
        list_tasks()
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Uso: python todo.py done <id>")
            return
        try:
            task_id = int(sys.argv[2])
        except ValueError:
            print("L'id deve essere un numero intero")
            return
        
        task = mark_done(task_id)
        if task:
            print(f"Task {task_id} marcato come completato")
        else:
            print(f"Task con id {task_id} non trovato")
    
    else:
        print(f"Comando sconosciuto: {command}")

if __name__ == "__main__":
    import sys
    main()
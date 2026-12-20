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

def add_task(description):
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
    return task

def list_tasks():
    """Restituisce la lista dei task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return []
    
    print(f"{'ID':<5} {'Stato':<8} {'Descrizione':<40} {'Creato'}")
    print("-" * 80)
    for task in tasks:
        status = "✓" if task.get("done") else " "
        desc = task.get("description", "")[:40]
        created = task.get("created_at", "")[:19]
        print(f"{task.get('id'):<5} {status:<8} {desc:<40} {created}")
    return tasks

def mark_done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task.get("id") == task_id:
            task["done"] = True
            task["completed_at"] = datetime.now().isoformat()
            save_tasks(tasks)
            return task
    return None

def main():
    """CLI principale."""
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python todo.py <comando> [argomenti]")
        print("Comandi: add <descrizione>, list, done <id>")
        return
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Errore: specifica la descrizione del task")
            return
        description = " ".join(sys.argv[2:])
        task = add_task(description)
        print(f"Task aggiunto: {task['description']}")
    
    elif command == "list":
        list_tasks()
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Errore: specifica l'ID del task")
            return
        try:
            task_id = int(sys.argv[2])
            task = mark_done(task_id)
            if task:
                print(f"Task completato: {task['description']}")
            else:
                print(f"Errore: task con ID {task_id} non trovato")
        except ValueError:
            print("Errore: l'ID deve essere un numero")
    
    else:
        print(f"Comando sconosciuto: {command}")

if __name__ == "__main__":
    main()

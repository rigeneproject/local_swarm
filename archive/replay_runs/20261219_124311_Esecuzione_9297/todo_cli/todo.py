import json
import os
from datetime import datetime

TODO_FILE = "todo.json"

def load_tasks():
    """Carica i task dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, 'r') as f:
        return json.load(f)

def save_tasks(tasks):
    """Salva i task nel file JSON."""
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    new_task = {
        "id": len(tasks) + 1,
        "description": description,
        "completed": False,
        "created_at": datetime.now().isoformat()
    }
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Task aggiunto: {description}")

def list_tasks():
    """Lista tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return
    
    print("\n--- Lista Task ---")
    for task in tasks:
        status = "✓" if task["completed"] else " "
        print(f"[{status}] {task['id']}. {task['description']}")
    print("------------------\n")

def done_task(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    found = False
    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True
            task["completed_at"] = datetime.now().isoformat()
            found = True
            print(f"Task {task_id} segnalato come completato.")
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
    
    command = sys.argv[1].lower()
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Errore: specifica la descrizione del task.")
            return
        description = " ".join(sys.argv[2:])
        add_task(description)
    
    elif command == "list":
        list_tasks()
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Errore: specifica l'ID del task.")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("Errore: l'ID deve essere un numero intero.")
    
    else:
        print(f"Comando sconosciuto: {command}")

if __name__ == "__main__":
    main()

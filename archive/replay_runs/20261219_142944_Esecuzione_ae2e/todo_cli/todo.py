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
    new_task = {
        "id": len(tasks) + 1,
        "description": description,
        "completed": False,
        "created_at": datetime.now().isoformat()
    }
    tasks.append(new_task)
    save_tasks(tasks)
    return new_task

def list_tasks():
    """Restituisce la lista di tutti i task."""
    tasks = load_tasks()
    return tasks

def mark_done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True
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
    
    command = sys.argv[1].lower()
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Errore: specifica una descrizione per il task")
            return
        description = " ".join(sys.argv[2:])
        task = add_task(description)
        print(f"Task aggiunto: {task['description']} (ID: {task['id']})")
    
    elif command == "list":
        tasks = list_tasks()
        if not tasks:
            print("Nessun task presente.")
            return
        print("\nLista dei task:")
        for task in tasks:
            status = "✓" if task["completed"] else " "
            print(f"  [{status}] {task['id']}. {task['description']}")
            if task["completed_at"]:
                print(f"      Completato: {task['completed_at']}")
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Errore: specifica l'ID del task da completare")
            return
        try:
            task_id = int(sys.argv[2])
        except ValueError:
            print("Errore: l'ID deve essere un numero")
            return
        task = mark_done(task_id)
        if task:
            print(f"Task {task_id} marcato come completato: {task['description']}")
        else:
            print(f"Errore: task con ID {task_id} non trovato")
    
    else:
        print(f"Comando sconosciuto: {command}")
        print("Comandi disponibili: add, list, done")

if __name__ == "__main__":
    main()

import json
import os
from datetime import datetime

TODO_FILE = "todo.json"

def load_tasks():
    """Carica i task da todo.json, restituisce lista vuota se non esiste."""
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_tasks(tasks):
    """Salva la lista dei task in todo.json."""
    with open(TODO_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add(description):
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
    print(f"Task aggiunto: '{description}'")

def list_tasks():
    """Mostra tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return
    print("Lista dei task:")
    for task in tasks:
        status = "✓" if task["done"] else " "
        print(f"{task['id']}. [{status}] {task['description']}")

def done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            save_tasks(tasks)
            print(f"Task {task_id} completato.")
            return
    print(f"Task {task_id} non trovato.")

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
            print("Errore: specifica una descrizione per il task.")
            return
        description = " ".join(sys.argv[2:])
        add(description)

    elif command == "list":
        list_tasks()

    elif command == "done":
        if len(sys.argv) < 3:
            print("Errore: specifica l'id del task da completare.")
            return
        try:
            task_id = int(sys.argv[2])
            done(task_id)
        except ValueError:
            print("Errore: l'id deve essere un numero intero.")

    else:
        print(f"Comando sconosciuto: {command}")

if __name__ == "__main__":
    main()

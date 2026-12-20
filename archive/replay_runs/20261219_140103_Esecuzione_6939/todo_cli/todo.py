import json
import os
from pathlib import Path

TODO_FILE = "todo.json"

def load_tasks():
    """Carica i task dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, "r") as f:
        return json.load(f)

def save_tasks(tasks):
    """Salva i task nel file JSON."""
    with open(TODO_FILE, "w") as f:
        json.dump(tasks, f, indent=2)

def add(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    new_task = {"id": len(tasks) + 1, "description": description, "done": False}
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Task aggiunto: {description}")

def list_tasks():
    """Mostra tutti i task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return
    for task in tasks:
        status = "✓" if task["done"] else " "
        print(f"[{status}] {task['id']}. {task['description']}")

def done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            save_tasks(tasks)
            print(f"Task {task_id} segnalato come completato.")
            return
    print(f"Task {task_id} non trovato.")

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
            print("Errore: fornire una descrizione per il task.")
            return
        add(sys.argv[2])
    elif command == "list":
        list_tasks()
    elif command == "done":
        if len(sys.argv) < 3:
            print("Errore: fornire l'id del task.")
            return
        try:
            done(int(sys.argv[2]))
        except ValueError:
            print("Errore: l'id deve essere un numero intero.")
    else:
        print(f"Comando sconosciuto: {command}")

if __name__ == "__main__":
    main()

import json
import os
from datetime import datetime

TODO_FILE = "todo.json"

def load_tasks():
    if not os.path.exists(TODO_FILE):
        return []
    try:
        with open(TODO_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def save_tasks(tasks):
    with open(TODO_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add(description):
    tasks = load_tasks()
    task = {
        "id": len(tasks) + 1,
        "description": description,
        "status": "pending",
        "created_at": datetime.now().isoformat()
    }
    tasks.append(task)
    save_tasks(tasks)
    print(f"Task aggiunto: {description}")

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return
    print("Tasks:")
    for task in tasks:
        status = "✓" if task["status"] == "done" else " "
        print(f"{task['id']}. [{status}] {task['description']}")

def done(task_id):
    tasks = load_tasks()
    found = False
    for task in tasks:
        if task["id"] == task_id:
            task["status"] = "done"
            task["completed_at"] = datetime.now().isoformat()
            found = True
            break
    if found:
        save_tasks(tasks)
        print(f"Task {task_id} marcato come fatto.")
    else:
        print(f"Task {task_id} non trovato.")

def main():
    import sys
    if len(sys.argv) < 2:
        print("Uso: python todo.py <comando> [argomenti]")
        print("Comandi: add <descrizione>, list, done <id>")
        return

    command = sys.argv[1]
    if command == "add" and len(sys.argv) > 2:
        description = " ".join(sys.argv[2:])
        add(description)
    elif command == "list":
        list_tasks()
    elif command == "done" and len(sys.argv) > 2:
        try:
            task_id = int(sys.argv[2])
            done(task_id)
        except ValueError:
            print("L'id deve essere un numero intero.")
    else:
        print("Comando non valido o argomenti mancanti.")

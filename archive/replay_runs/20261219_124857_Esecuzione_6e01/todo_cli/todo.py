import json
import os

TODO_FILE = "todo.json"

def load_tasks():
    """Carica i task dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    try:
        with open(TODO_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def save_tasks(tasks):
    """Salva i task nel file JSON."""
    with open(TODO_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)

def add(description):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    new_task = {"id": len(tasks) + 1, "description": description, "done": False}
    tasks.append(new_task)
    save_tasks(tasks)
    return new_task

def list_tasks():
    """Restituisce la lista dei task."""
    tasks = load_tasks()
    return tasks

def done(task_id):
    """Segna un task come completato."""
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            save_tasks(tasks)
            return task
    return None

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
    return new_task

def list_tasks():
    """Restituisce la lista dei task."""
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
    """Main CLI function."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python todo.py <command> [args]")
        print("Commands: add <description>, list, done <id>")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Error: description required")
            sys.exit(1)
        description = " ".join(sys.argv[2:])
        task = add_task(description)
        print(f"Added task {task['id']}: {description}")
    
    elif command == "list":
        tasks = list_tasks()
        if not tasks:
            print("No tasks found.")
        else:
            for task in tasks:
                status = "✓" if task["completed"] else " "
                print(f"[{status}] {task['id']}. {task['description']}")
                if task["completed"]:
                    print(f"    Completed at: {task['completed_at']}")
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Error: task id required")
            sys.exit(1)
        try:
            task_id = int(sys.argv[2])
        except ValueError:
            print("Error: task id must be a number")
            sys.exit(1)
        
        task = mark_done(task_id)
        if task:
            print(f"Marked task {task['id']} as done")
        else:
            print(f"Error: task {task_id} not found")
            sys.exit(1)
    
    else:
        print(f"Unknown command: {command}")
        print("Usage: python todo.py <command> [args]")
        print("Commands: add <description>, list, done <id>")
        sys.exit(1)

if __name__ == "__main__":
    main()
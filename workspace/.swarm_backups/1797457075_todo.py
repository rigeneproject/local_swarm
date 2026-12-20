import json
import sys
from pathlib import Path

DATA_FILE = Path(__file__).parent / "todo.json"

def load_tasks():
    if not DATA_FILE.exists():
        return []
    with DATA_FILE.open("r") as f:
        return json.load(f)

def save_tasks(tasks):
    with DATA_FILE.open("w") as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    tasks = load_tasks()
    tasks.append({"description": description, "done": False})
    save_tasks(tasks)

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("No tasks.")
        return
    for i, task in enumerate(tasks, 1):
        status = "✓" if task["done"] else " "
        print(f"{i}. [{status}] {task['description']}")

def mark_done(task_id):
    tasks = load_tasks()
    if 1 <= task_id <= len(tasks):
        tasks[task_id - 1]["done"] = True
        save_tasks(tasks)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: todo.py <command> [args]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "add":
        if len(sys.argv) != 3:
            print("Usage: todo.py add <description>")
            sys.exit(1)
        add_task(sys.argv[2])

    elif cmd == "list":
        list_tasks()

    elif cmd == "done":
        if len(sys.argv) != 3:
            print("Usage: todo.py done <task_id>")
            sys.exit(1)
        try:
            task_id = int(sys.argv[2])
        except ValueError:
            print("Task ID must be an integer")
            sys.exit(1)
        if task_id < 1 or task_id > len(tasks):
            print(f"Task ID must be between 1 and {len(tasks)}")
            sys.exit(1)
        mark_done(task_id)

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
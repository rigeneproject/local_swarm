import json
import os

TODO_FILE = 'todo.json'

def load_tasks():
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, 'r') as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    tasks = load_tasks()
    task = {
        'id': len(tasks) + 1,
        'description': description,
        'done': False
    }
    tasks.append(task)
    save_tasks(tasks)
    print(f"Task '{description}' added.")

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("No tasks found.")
        return
    
    for task in tasks:
        status = "✓" if task['done'] else "○"
        print(f"{task['id']}. {status} {task['description']}")

def done_task(task_id):
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['done'] = True
            save_tasks(tasks)
            print(f"Task {task_id} marked as done.")
            return
    print(f"Task {task_id} not found.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python todo.py [add|list|done] [description|task_id]")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Please provide a task description")
            sys.exit(1)
        add_task(sys.argv[2])
    elif command == "list":
        list_tasks()
    elif command == "done":
        if len(sys.argv) < 3:
            print("Please provide a task ID")
            sys.exit(1)
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("Task ID must be a number")
            sys.exit(1)
    else:
        print(f"Unknown command: {command}")
        print("Usage: python todo.py [add|list|done] [description|task_id]")

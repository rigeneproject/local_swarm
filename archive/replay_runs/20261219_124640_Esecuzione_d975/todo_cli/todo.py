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
    tasks.append({'description': description, 'done': False})
    save_tasks(tasks)
    print(f"Task '{description}' added.")

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("No tasks found.")
    else:
        for i, task in enumerate(tasks):
            status = "✓" if task['done'] else "○"
            print(f"{i+1}. {status} {task['description']}")

def done_task(task_number):
    tasks = load_tasks()
    if 0 <= task_number < len(tasks):
        tasks[task_number]['done'] = True
        save_tasks(tasks)
        print(f"Task '{tasks[task_number]['description']}' marked as done.")
    else:
        print("Invalid task number.")

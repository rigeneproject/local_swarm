import json
import os
import sys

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
        print("No tasks.")
    else:
        for i, task in enumerate(tasks):
            status = "✓" if task['done'] else "○"
            print(f"{i+1}. {status} {task['description']}")

def done_task(task_number):
    tasks = load_tasks()
    if 0 <= task_number < len(tasks):
        tasks[task_number]['done'] = True
        save_tasks(tasks)
        print(f"Task {task_number + 1} marked as done.")
    else:
        print("Invalid task number.")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python todo.py [add|list|done] [description|task_number]")
        sys.exit(1)

    command = sys.argv[1]
    if command == 'add':
        if len(sys.argv) < 3:
            print("Please provide a task description.")
            sys.exit(1)
        add_task(sys.argv[2])
    elif command == 'list':
        list_tasks()
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Please provide the task number.")
            sys.exit(1)
        try:
            task_number = int(sys.argv[2]) - 1
            done_task(task_number)
        except ValueError:
            print("Task number must be an integer.")
            sys.exit(1)
    else:
        print("Unknown command. Use: add, list, or done")
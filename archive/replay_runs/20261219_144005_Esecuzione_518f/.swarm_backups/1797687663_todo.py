import json
import sys
import os
from datetime import datetime

TODO_FILE = 'todo.json'

def load_tasks():
    try:
        with open(TODO_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []

def save_tasks(tasks):
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    tasks = load_tasks()
    new_task = {
        'id': len(tasks) + 1,
        'description': description,
        'completed': False,
        'created_at': datetime.now().isoformat()
    }
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Task added with ID {new_task['id']}")

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("No tasks found.")
        return
    
    for task in tasks:
        status = "✓" if task['completed'] else "○"
        print(f"{status} [{task['id']}] {task['description']}")

def done_task(task_id):
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['completed'] = True
            save_tasks(tasks)
            print(f"Task {task_id} marked as done")
            return
    print(f"Task {task_id} not found")

def main():
    if len(sys.argv) < 2:
        print("Usage: python todo.py [add|list|done] [description|task_id]")
        return
    
    command = sys.argv[1]
    
    if command == 'add':
        if len(sys.argv) < 3:
            print("Usage: python todo.py add \"task description\"")
            return
        description = sys.argv[2]
        add_task(description)
    elif command == 'list':
        list_tasks()
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Usage: python todo.py done task_id")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("Task ID must be a number")
    else:
        print("Unknown command. Use: add, list, or done")

if __name__ == '__main__':
    main()
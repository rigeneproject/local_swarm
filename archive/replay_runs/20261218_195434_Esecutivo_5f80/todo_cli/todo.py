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
    new_id = max([task['id'] for task in tasks], default=0) + 1
    tasks.append({
        'id': new_id,
        'description': description,
        'done': False
    })
    save_tasks(tasks)
    print(f"Task added with ID {new_id}")

def list_tasks():
    tasks = load_tasks()
    if not tasks:
        print("No tasks found.")
        return
    
    for task in tasks:
        status = "✓" if task['done'] else "○"
        print(f"{status} [{task['id']}] {task['description']}")

def mark_done(task_id):
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['done'] = True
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
            mark_done(task_id)
        except ValueError:
            print("Task ID must be a number")
    else:
        print("Unknown command. Use: add, list, or done")

if __name__ == '__main__':
    main()
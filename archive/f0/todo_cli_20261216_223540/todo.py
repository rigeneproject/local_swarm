import json
import sys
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

def clear_tasks():
    """For testing purposes only"""
    if os.path.exists(TODO_FILE):
        os.remove(TODO_FILE)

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

def done_task(index):
    tasks = load_tasks()
    if 0 <= index < len(tasks):
        tasks[index]['done'] = True
        save_tasks(tasks)
        print(f"Task '{tasks[index]['description']}' marked as done.")
    else:
        print("Invalid task number.")

def main():
    if len(sys.argv) < 2:
        print("Usage: python todo.py [add|list|done] [description|index]")
        return

    command = sys.argv[1]

    if command == 'add':
        if len(sys.argv) < 3:
            print("Please provide a task description.")
            return
        add_task(' '.join(sys.argv[2:]))
    elif command == 'list':
        list_tasks()
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Please provide the task number.")
            return
        try:
            index = int(sys.argv[2]) - 1
            done_task(index)
        except ValueError:
            print("Please provide a valid task number.")
    else:
        print("Unknown command. Use: add, list, or done.")

if __name__ == '__main__':
    main()
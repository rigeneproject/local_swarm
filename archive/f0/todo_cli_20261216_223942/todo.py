import json
import sys

def load_tasks():
    try:
        with open('todo.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_tasks(tasks):
    with open('todo.json', 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    tasks = load_tasks()
    new_task = {
        "id": len(tasks) + 1,
        "description": description,
        "done": False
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
        status = "✓" if task["done"] else "○"
        print(f"{task['id']}. {status} {task['description']}")

def mark_done(task_id):
    tasks = load_tasks()
    if task_id < 1 or task_id > len(tasks):
        print("Task ID must be between 1 and", len(tasks))
        sys.exit(1)
    
    tasks[task_id - 1]["done"] = True
    save_tasks(tasks)
    print(f"Task {task_id} marked as done")

def main():
    if len(sys.argv) < 2:
        print("Usage: python todo.py [add|list|done]")
        sys.exit(1)

    command = sys.argv[1]

    if command == "add":
        if len(sys.argv) < 3:
            print("Usage: python todo.py add \"task description\"")
            sys.exit(1)
        add_task(sys.argv[2])
    elif command == "list":
        list_tasks()
    elif command == "done":
        if len(sys.argv) < 3:
            print("Usage: python todo.py done ID")
            sys.exit(1)
        try:
            task_id = int(sys.argv[2])
            mark_done(task_id)
        except ValueError:
            print("Task ID must be a number")
            sys.exit(1)
    else:
        print("Unknown command. Use: add, list, or done")
        sys.exit(1)

if __name__ == "__main__":
    main()
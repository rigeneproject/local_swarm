import json
import argparse
import os

TODO_FILE = 'todo.json'

def load_tasks():
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, 'r') as f:
        return json.load(f)

def save_tasks(tasks):
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    tasks = load_tasks()
    new_task = {
        'id': len(tasks) + 1,
        'description': description,
        'done': False
    }
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Task '{description}' added with id {new_task['id']}")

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
    print(f"Task with id {task_id} not found")

def main():
    parser = argparse.ArgumentParser(description='Simple TODO CLI')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new task')
    add_parser.add_argument('description', nargs='+', help='Task description')

    # List command
    list_parser = subparsers.add_parser('list', help='List all tasks')

    # Done command
    done_parser = subparsers.add_parser('done', help='Mark a task as done')
    done_parser.add_argument('task_id', type=int, help='Task ID to mark as done')

    args = parser.parse_args()

    if args.command == 'add':
        description = ' '.join(args.description)
        add_task(description)
    elif args.command == 'list':
        list_tasks()
    elif args.command == 'done':
        mark_done(args.task_id)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
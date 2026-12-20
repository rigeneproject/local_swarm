import sys
from todo import add_task, list_tasks, done_task

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m todo_cli <command> [arguments]")
        return
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Usage: python -m todo_cli add <description>")
            return
        description = ' '.join(sys.argv[2:])
        add_task(description)
        
    elif command == "list":
        list_tasks()
        
    elif command == "done":
        if len(sys.argv) < 3:
            print("Usage: python -m todo_cli done <task_id>")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("Task ID must be an integer")
            
    else:
        print(f"Unknown command: {command}")
        print("Available commands: add, list, done")

if __name__ == "__main__":
    main()

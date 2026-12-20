#!/usr/bin/env python3

import sys
from todo import add_task, list_tasks, done_task

def main():
    if len(sys.argv) < 2:
        print("Usage: python todo_main.py [add|list|done] [description|task_id]")
        return
    
    command = sys.argv[1]
    
    if command == "add":
        if len(sys.argv) < 3:
            print("Please provide a task description.")
            return
        description = ' '.join(sys.argv[2:])
        add_task(description)
    
    elif command == "list":
        list_tasks()
    
    elif command == "done":
        if len(sys.argv) < 3:
            print("Please provide a task ID.")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("Task ID must be a number.")
    else:
        print("Unknown command. Use: add, list, or done")

if __name__ == "__main__":
    main()

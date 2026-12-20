import json
import sys
import os

DATA_FILE = "todo.json"

def load_tasks():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE) as f:
        return json.load(f)

def save_tasks(tasks):
    with open(DATA_FILE, "w") as f:
        json.dump(tasks, f)

def add_task(description):
    tasks = load_tasks()
    tasks.append({"desc": description, "done": False})
    save_tasks(tasks)

def list_tasks():
    tasks = load_tasks()
    for i, t in enumerate(tasks, 1):
        status = "✓" if t["done"] else " "
        print(f"{i}. [{status}] {t['desc']}")

def done_task(idx):
    tasks = load_tasks()
    if 0 < idx <= len(tasks):
        tasks[idx-1]["done"] = True
        save_tasks(tasks)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: todo.py <add|list|done> [args]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "add" and len(sys.argv) > 2:
        add_task(" ".join(sys.argv[2:]))
    elif cmd == "list":
        list_tasks()
    elif cmd == "done" and len(sys.argv) == 3:
        done_task(int(sys.argv[2]))
    else:
        print("Comando non valido o argomenti mancanti.")
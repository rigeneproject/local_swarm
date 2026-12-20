import json
import os
from datetime import datetime

TODO_FILE = "todo.json"


def load_tasks():
    """Carica i task dal file JSON."""
    if not os.path.exists(TODO_FILE):
        return []
    with open(TODO_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_tasks(tasks):
    """Salva i task nel file JSON."""
    with open(TODO_FILE, 'w', encoding='utf-8') as f:
        json.dump(tasks, f, indent=2, ensure_ascii=False)


def add(task_desc):
    """Aggiunge un nuovo task."""
    tasks = load_tasks()
    new_task = {
        "id": len(tasks) + 1,
        "desc": task_desc,
        "done": False
    }
    tasks.append(new_task)
    save_tasks(tasks)
    print(f"Task aggiunto: '{task_desc}'")


def list_tasks():
    """Mostra la lista dei task."""
    tasks = load_tasks()
    if not tasks:
        print("Nessun task presente.")
        return

    print("\nLista task:")
    for task in tasks:
        status = "[x]" if task["done"] else "[ ]"
        print(f"{status} {task['id']}. {task['desc']}")


def done(task_id):
    """Marca un task come completato."""
    tasks = load_tasks()
    found = False
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = True
            found = True
            print(f"Task {task_id} marcato come completato.")
            break

    if not found:
        print(f"Task con ID {task_id} non trovato.")

    save_tasks(tasks)


def main():
    """Main CLI."""
    import sys

    if len(sys.argv) < 2:
        print("Uso: python todo.py <comando> [argomenti]")
        print("Comandi: add <descrizione>, list, done <id>")
        return

    command = sys.argv[1]

    if command == "add":
        if len(sys.argv) < 3:
            print("Uso: python todo.py add <descrizione>")
            return
        add(" ".join(sys.argv[2:]))

    elif command == "list":
        list_tasks()

    elif command == "done":
        if len(sys.argv) < 3:
            print("Uso: python todo.py done <id>")
            return
        try:
            done(int(sys.argv[2]))
        except ValueError:
            print("L'ID deve essere un numero intero.")

    else:
        print(f"Comando sconosciuto: {command}")


if __name__ == "__main__":
    main()

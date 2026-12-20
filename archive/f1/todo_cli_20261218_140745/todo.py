import json
import sys
import os

TODO_FILE = 'todo.json'

def load_tasks():
    """Carica le attività dal file JSON."""
    if os.path.exists(TODO_FILE):
        with open(TODO_FILE, 'r') as f:
            return json.load(f)
    return []

def save_tasks(tasks):
    """Salva le attività nel file JSON."""
    with open(TODO_FILE, 'w') as f:
        json.dump(tasks, f, indent=2)

def add_task(description):
    """Aggiunge una nuova attività."""
    tasks = load_tasks()
    tasks.append({
        'id': len(tasks) + 1,
        'description': description,
        'done': False
    })
    save_tasks(tasks)
    print(f"Attività aggiunta: {description}")

def list_tasks():
    """Elenca tutte le attività."""
    tasks = load_tasks()
    if not tasks:
        print("Nessuna attività trovata.")
        return
    
    for task in tasks:
        status = "✓" if task['done'] else "○"
        print(f"{task['id']}. {status} {task['description']}")

def done_task(task_id):
    """Segna un'attività come completata."""
    tasks = load_tasks()
    for task in tasks:
        if task['id'] == task_id:
            task['done'] = True
            save_tasks(tasks)
            print(f"Attività {task_id} segnata come completata.")
            return
    print(f"Attività {task_id} non trovata.")

def main():
    """Funzione principale per gestire i comandi."""
    if len(sys.argv) < 2:
        print("Uso: todo.py [add|list|done] [descrizione|id]")
        return

    command = sys.argv[1]

    if command == 'add':
        if len(sys.argv) < 3:
            print("Inserisci una descrizione per l'attività.")
            return
        description = ' '.join(sys.argv[2:])
        add_task(description)
    elif command == 'list':
        list_tasks()
    elif command == 'done':
        if len(sys.argv) < 3:
            print("Inserisci l'id dell'attività da segnare come completata.")
            return
        try:
            task_id = int(sys.argv[2])
            done_task(task_id)
        except ValueError:
            print("L'id deve essere un numero.")
    else:
        print("Comando non riconosciuto. Usa: add, list o done.")

if __name__ == '__main__':
    main()
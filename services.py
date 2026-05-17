from typing import Optional
import time

import firebase_service


def generate_task_id():
    tasks = firebase_service.get_all_task_documents()

    existing_numbers = []

    for task in tasks:
        task_id = task.get("task_id", "")

        if task_id.startswith("task_"):
            try:
                number = int(task_id.split("_")[1])
                existing_numbers.append(number)
            except:
                continue

    if not existing_numbers:
        next_number = 1
    else:
        next_number = max(existing_numbers) + 1

    return f"task_{next_number:03d}"


def create_task(command: str, description: Optional[str] = None, source: str = "chat"):
    task_id = generate_task_id()

    return firebase_service.create_task_document(
        task_id=task_id,
        command=command,
        description=description,
        source=source
    )


def get_all_tasks():
    return firebase_service.get_all_task_documents()


def get_task(task_id: str):
    return firebase_service.get_task_document(task_id)


def get_task_status(task_id: str):
    task = firebase_service.get_task_document(task_id)

    if task is None:
        return None

    return {
        "task_id": task["task_id"],
        "status": task["status"],
        "current_step": task["current_step"],
        "progress": task["progress"],
        "updated_at": task["updated_at"]
    }


def cancel_task(task_id: str):
    task = firebase_service.get_task_document(task_id)

    if task is None:
        return None

    return firebase_service.update_task_document(
        task_id,
        {
            "status": "cancelled",
            "current_step": "Task cancelled by user",
            "progress": "Aborted"
        }
    )
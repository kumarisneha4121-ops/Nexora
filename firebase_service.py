import os
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore


load_dotenv()

SERVICE_ACCOUNT_PATH = os.getenv("FIREBASE_CREDENTIALS")

if not firebase_admin._apps:
    cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
    firebase_admin.initialize_app(cred)

db = firestore.client()


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def create_task_document(task_id: str, command: str, description: Optional[str] = None, source: str = "chat"):
    task_data = {
        "task_id": task_id,
        "command": command,
        "description": description,
        "source": source,
        "status": "queued",
        "current_step": "Task created",
        "progress": "0%",
        "result": None,
        "error": None,
        "created_at": now_iso(),
        "updated_at": now_iso()
    }

    db.collection("tasks").document(task_id).set(task_data)

    return task_data


def get_task_document(task_id: str):
    doc = db.collection("tasks").document(task_id).get()

    if not doc.exists:
        return None

    return doc.to_dict()


def get_all_task_documents():
    docs = db.collection("tasks").stream()

    tasks = []

    for doc in docs:
        tasks.append(doc.to_dict())

    return tasks


def update_task_document(task_id: str, update_data: dict):
    update_data["updated_at"] = now_iso()

    db.collection("tasks").document(task_id).update(update_data)

    return get_task_document(task_id)

def get_queued_task():
    docs = (
        db.collection("tasks")
        .where("status", "==", "queued")
        .limit(1)
        .stream()
    )

    for doc in docs:
        data = doc.to_dict()
        data["task_id"] = doc.id
        return data

    return None

def update_task_status(task_id, status, progress, current_step):
    db.collection("tasks").document(task_id).update({
        "status": status,
        "progress": progress,
        "current_step": current_step,
        "updated_at": datetime.now().isoformat(timespec="seconds")
    })

def save_task_result(task_id, result):
    db.collection("tasks").document(task_id).update({
        "result": result,
        "completed_at": datetime.now().isoformat(timespec="seconds")
    })

def get_task_by_id(task_id: str):
    """
    An explicit wrapper for get_task_document to match the exact function 
    name imported inside your isolated new_worker.py.
    """
    return get_task_document(task_id)

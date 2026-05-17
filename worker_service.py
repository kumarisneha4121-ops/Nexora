import json
from pathlib import Path
from datetime import datetime


TASKS_DIR = Path("C:/twin/tasks")


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def find_queued_task():
    if not TASKS_DIR.exists():
        return None

    for task_dir in TASKS_DIR.iterdir():
        if not task_dir.is_dir():
            continue

        status_file = task_dir / "status.json"

        if not status_file.exists():
            continue

        status_data = load_json(status_file)

        if status_data.get("status") == "queued":
            return task_dir

    return None


def run_next_task():
    task_dir = find_queued_task()

    if task_dir is None:
        return {
            "status": "idle",
            "message": "No queued task found"
        }

    task_file = task_dir / "task.json"
    status_file = task_dir / "status.json"
    result_file = task_dir / "result.json"

    task_data = load_json(task_file)
    status_data = load_json(status_file)

    status_data["status"] = "running"
    status_data["current_step"] = "Worker picked task"
    status_data["progress"] = "25%"
    status_data["updated_at"] = now_iso()
    save_json(status_file, status_data)

    command = task_data["command"]

    fake_result = f"Executed command: {command}"

    result_data = {
        "task_id": task_data["task_id"],
        "command": command,
        "result": fake_result,
        "completed_at": now_iso()
    }

    save_json(result_file, result_data)

    status_data["status"] = "completed"
    status_data["current_step"] = "Task completed"
    status_data["progress"] = "100%"
    status_data["result"] = fake_result
    status_data["updated_at"] = now_iso()
    save_json(status_file, status_data)

    return {
        "task_id": task_data["task_id"],
        "status": "completed",
        "message": "Task executed successfully",
        "result": fake_result
    }
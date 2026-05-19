from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

import services as task_service


router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


class TaskCreateRequest(BaseModel):
    command: str
    description: Optional[str] = None
    source: str = "chat"


@router.post("/")
def create_task(request: TaskCreateRequest):
    task = task_service.create_task(
        command=request.command,
        description=request.description,
        source=request.source
    )

    from docker_launcher import launch_container

    container_started = launch_container(task["task_id"])

    return {
        "task_id": task["task_id"],
        "status": task["status"],
        "container_started": container_started,
        "message": "Task created and Docker worker launch requested"
    }


@router.get("/")
def get_all_tasks():
    return task_service.get_all_tasks()


@router.get("/{task_id}")
def get_task(task_id: str):
    task = task_service.get_task(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return task


@router.get("/{task_id}/status")
def get_task_status(task_id: str):
    status = task_service.get_task_status(task_id)

    if status is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return status


@router.post("/{task_id}/cancel")
def cancel_task(task_id: str):
    task = task_service.cancel_task(task_id)

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "task_id": task["task_id"],
        "status": task["status"],
        "message": "Task cancelled successfully"
    }
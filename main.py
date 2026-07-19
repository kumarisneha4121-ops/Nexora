import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from firebase_admin import firestore
from task_routes import router as task_router
import services as task_service

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(task_router)


class DecisionRequest(BaseModel):
    cart_decision: str

@app.get("/")
def home():
    return {"message": "backend is running"}


@app.post("/tasks/{task_id}/decision")
async def update_task_decision(task_id: str, request: DecisionRequest):
    try:
        
        db = firestore.client()
        db.collection("tasks").document(task_id).update({
            "cart_decision": request.cart_decision,
            "status": "running"
        })
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.websocket("/ws/tasks/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await websocket.accept()
    
    try:
        last_status = None
        
        while True:
            task = task_service.get_task(task_id)
            
            if task is None:
                await websocket.send_json({"error": "Task not found"})
                break
                
            current_data = {
                "task_id": task.get("task_id"),
                "status": task.get("status"),
                "progress": task.get("progress"),
                "current_step": task.get("current_step"),
                "result": task.get("result"),
                "live_frame": task.get("live_frame")  
            }
            
            if current_data != last_status:
                await websocket.send_json(current_data)
                last_status = current_data
            
            if task.get("status") in ["completed", "failed", "cancelled"]:
                break
        
            await asyncio.sleep(0.1) 
            
    except WebSocketDisconnect:
        print(f"Client disconnected: {task_id}")
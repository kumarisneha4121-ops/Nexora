import json
import time
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright
from browser_service import BrowserService

load_dotenv()
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
TASKS_DIR = Path("C:/twin/tasks")

def now_iso():
    return datetime.now().isoformat(timespec="seconds")

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def find_queued_task():
    if not TASKS_DIR.exists():
        return None
    for task_dir in TASKS_DIR.iterdir():
        if not task_dir.is_dir(): continue
        status_file = task_dir / "status.json"
        if not status_file.exists(): continue
        status_data = load_json(status_file)
        if status_data.get("status") == "queued":
            return task_dir
    return None

def update_status(task_dir, status, progress, step, result=None):
    status_file = task_dir / "status.json"
    status_data = load_json(status_file)
    status_data["status"] = status
    status_data["progress"] = progress
    status_data["current_step"] = step
    status_data["updated_at"] = now_iso()
    if result:
        status_data["result"] = result
    save_json(status_file, status_data)

def generate_browser_plan(user_command):
    print(" Planning Phase: Deciding how to navigate the web...")
    planner_prompt = f"""
    You are an autonomous web scraper. The user wants to: "{user_command}"
    Generate a JSON array of browser actions to fulfill this request.
    
    CRITICAL RULES:
    1. Always start with {{"action": "open_url", "value": "https://lite.duckduckgo.com/lite/?q=YOUR+SEARCH+QUERY"}} (Format query with +).
    2. Always end with {{"action": "extract_visible_text"}}
    3. You are STRICTLY FORBIDDEN from using any action names other than "open_url", "scroll_down", and "extract_visible_text". Do not try to use "click" or "type".
    
    Output ONLY a valid JSON array. Do not use markdown blocks like ```json.
    """
    response = client.models.generate_content(model='gemini-2.5-flash', contents=planner_prompt)
    raw_text = response.text.replace('```json', '').replace('```', '').strip()
    return json.loads(raw_text)

def run_worker_loop():
    print(" Nexora Unified Brain is online. Listening for tasks in C:/twin/tasks...")
    memory = load_json("memory.json") 

    while True:
        task_dir = find_queued_task()
        if not task_dir:
            time.sleep(2)
            continue

        print(f"\n Task found! Processing: {task_dir.name}")
        task_file = task_dir / "task.json"
        result_file = task_dir / "result.json"
        task_data = load_json(task_file)
        user_command = task_data.get("command", task_data.get("prompt", ""))

        update_status(task_dir, "running", "20%", "AI generating browser plan...")

        try:
            
            actions = generate_browser_plan(user_command)
            update_status(task_dir, "running", "50%", "Scraping target website...")
            extracted_results = []
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                browser_svc = BrowserService(page)
                for action in actions:
                    output = browser_svc.execute_action(action)
                    if output: extracted_results.append(output)
                browser.close()

            update_status(task_dir, "running", "80%", "Analyzing scraped data...")
            raw_scraped_text = str(extracted_results)[:3000]
            analysis_prompt = f"""
            You are {memory['agent_name']}. Style: {memory['writing_style']}. Format: {memory['preferences']['output_format']}.
            User asked: "{user_command}"
            Raw data: {raw_scraped_text}
            Answer the user's question based ONLY on this raw data.
            """
            final_response = client.models.generate_content(model='gemini-2.5-flash', contents=analysis_prompt)
            result_data = {
                "task_id": task_data.get("task_id", task_dir.name),
                "command": user_command,
                "ai_response": final_response.text,
                "completed_at": now_iso()
            }
            save_json(result_file, result_data)
            update_status(task_dir, "completed", "100%", "Task executed successfully", result=final_response.text)
            print(f"Task {task_dir.name} completed successfully.")

        except Exception as e:
            print(f"Error processing task: {e}")
            update_status(task_dir, "failed", "0%", f"Error: {str(e)}")

if __name__ == "__main__":
    run_worker_loop()
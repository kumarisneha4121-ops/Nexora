import json
import time
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright
from browser_service import BrowserService
from firebase_service import get_queued_task,update_task_status,save_task_result
load_dotenv()
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
def now_iso():
    return datetime.now().isoformat(timespec="seconds")

from firebase_service import (get_queued_task,update_task_status,save_task_result)




def generate_browser_plan(user_command):
    print(" Planning Phase: Deciding how to navigate the web...")
    planner_prompt = f"""
    You are an autonomous web scraper. The user wants to: "{user_command}"
    Generate a JSON array of browser actions to fulfill this request.
    
    CRITICAL RULES:
    1. Always start with {{"action": "open_url", "value": "https://search.yahoo.com/search?p=YOUR+SEARCH+QUERY"}} (Format query with +).
    2. Always end with {{"action": "extract_visible_text"}}
    3. You are STRICTLY FORBIDDEN from using any action names other than "open_url", "scroll_down", and "extract_visible_text". Do not try to use "click" or "type".
    
    Output ONLY a valid JSON array. Do not use markdown blocks like ```json.
    """
    response = client.models.generate_content(model='gemini-2.5-flash', contents=planner_prompt)
    raw_text = response.text.replace('```json', '').replace('```', '').strip()
    return json.loads(raw_text)

def run_worker_loop():
    print("Worker online. Listening for Firebase tasks...")

    while True:
        task_data = get_queued_task()

        if not task_data:
            time.sleep(2)
            continue

        task_id = task_data["task_id"]
        user_command = task_data.get("command", "")

        try:
            update_task_status(task_id, "running", "20%", "AI generating browser plan...")

            actions = generate_browser_plan(user_command)

            update_task_status(task_id, "running", "50%", "Scraping website...")

            extracted_results = []

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
                browser_svc = BrowserService(page)

                for action in actions:
                    output = browser_svc.execute_action(action)
                    if output:
                        extracted_results.append(output)

                browser.close()

            update_task_status(task_id, "running", "80%", "Analyzing scraped data...")

            raw_scraped_text = str(extracted_results)[:3000]

            final_response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"""
                User asked: "{user_command}"
                Raw data: {raw_scraped_text}
                Answer based only on this data.
                """
            )

            save_task_result(task_id, final_response.text)

            update_task_status(
                task_id,
                "completed",
                "100%",
                "Task executed successfully"
            )

        except Exception as e:
            update_task_status(task_id, "failed", "0%", str(e))

if __name__ == "__main__":
    run_worker_loop()
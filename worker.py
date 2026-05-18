import json
import time
import os
from email_service import send_email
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
    You are an autonomous web research and communication agent. The user wants to: "{user_command}"
    Generate a JSON array of actions to fulfill this request.
    
    CRITICAL RULES:
    1. Always start with {{"action": "open_url", "value": "https://search.yahoo.com/search?p=YOUR+SEARCH+QUERY"}} (Format query with +).
    2. Always use {{"action": "extract_visible_text"}} to get the data.
    3. If the user asks to email the results, add a final action: {{"action": "send_email", "value": {{"to": "extract_email_address_here", "subject": "Nexora Research Result"}}}}
    4. You are STRICTLY FORBIDDEN from using any other actions.
    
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
            email_target = None
            email_subject = None

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
                browser_svc = BrowserService(page)

                for action in actions:
                
                    if action["action"] == "send_email":
                        email_target = action["value"].get("to")
                        email_subject = action["value"].get("subject", "Nexora Research")
                        continue 
                    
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
                Answer based only on this data. Format it cleanly.
                """
            )

            
            final_text = final_response.text
            save_task_result(task_id, final_text)

            
            if email_target:
                print(f" Sending email to {email_target}...")
                update_task_status(task_id, "running", "95%", f"Sending email to {email_target}...")
                send_email(email_target, email_subject, final_text)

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
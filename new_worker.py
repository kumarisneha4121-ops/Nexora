import json
import time
import os
import sys
import argparse  # Added to read the incoming task_id from Docker
from email_service import send_email
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq  
from playwright.sync_api import sync_playwright
from browser_service import BrowserService

# Import your explicit ID fetcher alongside status tools
from firebase_service import get_task_by_id, update_task_status, save_task_result

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def now_iso():
    return datetime.now().isoformat(timespec="seconds")

def generate_browser_plan(user_command):
    print(" Planning Phase: Deciding how to navigate the web...")
    planner_prompt = f"""
    You are an autonomous web research and communication agent. The user wants to: "{user_command}"
    
    CRITICAL RULES:
    1. Always start with {{"action": "open_url", "value": "https://search.yahoo.com/search?p=YOUR+SEARCH+QUERY"}} (Format query with +).
    2. Always use {{"action": "extract_visible_text"}} to get the data.
    3. If the user asks to email the results, add a final action: {{"action": "send_email", "value": {{"to": "extract_email_address_here", "subject": "Nexora Research Result"}}}}
    4. You are STRICTLY FORBIDDEN from using any other actions.
    
    Output a JSON object containing a key called "actions" which holds the array of tasks. Example:
    {{
      "actions": [
         {{"action": "open_url", "value": "..."}},
         {{"action": "extract_visible_text"}}
      ]
    }}
    """
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": planner_prompt}],
        response_format={"type": "json_object"}
    )
    
    raw_text = response.choices[0].message.content.strip()
    parsed_json = json.loads(raw_text)
    return parsed_json.get("actions", [])

def run_single_task():
    """
    Parses the command line arguments provided by Docker, pulls the single targeted
    task context from Firebase, executes it headlessly, and shuts down.
    """
    # 1. Setup argument parsing to catch the --task_id from docker_launcher.py
    parser = argparse.ArgumentParser(description="Nexora Isolated Worker Process Instance")
    parser.add_argument("--task_id", required=True, help="The target Firestore tracking document ID")
    args = parser.parse_args()
    
    task_id = args.task_id
    print(f" Container Booted. Targeted Task Context ID: {task_id}")

    # 2. Grab the unique task directly by its ID instead of looping through a queue
    task_data = get_task_by_id(task_id)

    if not task_data:
        print(f"Critical Error: Task ID {task_id} could not be retrieved from Firestore context.")
        sys.exit(1) # Crash the container safely so logs show the failure

    user_command = task_data.get("command", "")

    try:
        update_task_status(task_id, "running", "20%", "AI generating browser plan...")

        actions = generate_browser_plan(user_command)

        update_task_status(task_id, "running", "50%", "Scraping website...")

        extracted_results = []
        email_target = None
        email_subject = None

        with sync_playwright() as p:
            # Headless is True here so Playwright doesn't crash inside the background Linux kernel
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

        final_response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "user", 
                    "content": f"""
                    User asked: "{user_command}"
                    Raw data: {raw_scraped_text}
                    Answer based only on this data. Format it cleanly.
                    """
                }
            ]
        )

        final_text = final_response.choices[0].message.content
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
        print("Task execution finished perfectly. Exiting worker container cleanly...")

    except Exception as e:
        print(f" Exception caught during isolation loop execution: {str(e)}")
        update_task_status(task_id, "failed", "0%", str(e))
        sys.exit(1)

if __name__ == "__main__":
    run_single_task()
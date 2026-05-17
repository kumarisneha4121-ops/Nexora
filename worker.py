import json
import time
import os
from dotenv import load_dotenv
from google import genai
from playwright.sync_api import sync_playwright
from browser_service import BrowserService


load_dotenv()
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def load_json(filepath):
    with open(filepath, 'r') as file:
        return json.load(file)

def save_json(filepath, data):
    with open(filepath, 'w') as file:
        json.dump(data, file, indent=4)

def wait_for_approval():
    print("Risky action detected. Requesting user approval...")
    save_json("approval_request.json", {"status": "waiting", "action": "execute_browser_sequence"})
    
    while not os.path.exists("approved.json"):
        time.sleep(1) 
        
    print(" Approval received! Resuming task...")
    os.remove("approval_request.json")
    if os.path.exists("approved.json"):
        os.remove("approved.json")

def main():
    print(" Nexora Brain Booting Up...")
    task = load_json("task.json")
    memory = load_json("memory.json")
    
    wait_for_approval()

    extracted_results = []

    print(" Launching Browser for Data Collection...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True) 
        page = browser.new_page()
        browser_svc = BrowserService(page)
        
        for action_data in task.get("actions", []):
            output = browser_svc.execute_action(action_data)
            if output:
                extracted_results.append(output)
                
        browser.close()

    print(" Processing data through Gemini AI...")
    raw_scraped_text = str(extracted_results)[:3000] 
    system_instruction = f"""
    You are {memory['agent_name']}. 
    Your writing style MUST be: {memory['writing_style']}.
    Output format: {memory['preferences']['output_format']}.
    You are forbidden from talking about: {', '.join(memory['restricted_topics'])}.
    
    The user asked: "{task['prompt']}"
    
    Based ONLY on the following raw scraped data from the web, answer the user's question.
    RAW DATA:
    {raw_scraped_text}
    """
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=system_instruction
    )
    final_output = {
        "status": "success",
        "agent_used": memory["agent_name"],
        "user_prompt": task["prompt"],
        "ai_response": response.text
    }
    save_json("result.json", final_output)
    print(" Task Complete. response saved to result.json.")

if __name__ == "__main__":
    main()
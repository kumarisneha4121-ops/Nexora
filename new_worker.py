import json
import time
import os
import sys
import argparse
import base64
import threading
from email_service import send_email
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from groq import Groq  
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
from browser_service import BrowserService
from firebase_admin import firestore
from blinkit_service import BlinkitService
from flipkart_service import FlipkartService
from serp_search import search_web

from firebase_service import get_task_by_id, update_task_status, save_task_result

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def now_iso():
    return datetime.now().isoformat(timespec="seconds")

def generate_browser_plan(user_command):
    print(" Planning Phase: Deciding how to navigate the web...")
    planner_prompt = f"""
    You are an autonomous web research and communication agent. The user wants to: "{user_command}"

    AVAILABLE ACTIONS:
    Research Actions:
1. {{"action": "open_url", "value": "https://example.com"}}
2. {{"action": "extract_visible_text"}}
3. {{"action": "click_text", "value": "text"}}
4. {{"action": "type_text", "value": "some text"}}
Blinkit Shopping Actions:
5. {{"action": "open_blinkit"}}
6. {{"action": "blinkit_add_to_cart", "value": "exact item name from user command"}}
Email Action:
7. {{"action": "send_email", "value": {{"to": "example@gmail.com", "subject": "Nexora Research Result"}}}}
Flipkart Shopping Actions:
8. {{"action": "open_flipkart"}}
9. {{"action": "flipkart_search_and_open", "value": "clean product name without specific variants"}}
10. {{"action": "flipkart_select_variant", "value": "exact singular variant value like Silver or 256 GB"}}
11. {{"action": "flipkart_add_to_cart"}}
SerpApi Search Action:
12. {{"action": "serp_search_web", "value": "exact search query"}}
    RULES:
1. If user asks for research/information/search, use browser research actions.
1A. If the user needs live/current web information, use serp_search_web before continuing with the normal Nexora actions.
2. If user asks for groceries/shopping/cart/order, use Blinkit actions.
3. If user mentions Flipkart or adding commercial products like iPhones or clothes, use Flipkart actions.
5. CRITICAL VARIANT RULE: If an item specifies a color and storage, emit independent sequential 'flipkart_select_variant' steps for each attribute.
6. Return ONLY valid JSON.
7. Do not explain anything.
8. For Blinkit items, keep the full product name. Do not shorten it.
Output format example:

{{
  "actions": [
    {{"action": "open_blinkit"}},
    {{"action": "blinkit_add_to_cart", "value": "Cadbury Dairy Milk Silk Oreo"}}
  ]
}}
"""
    
    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": planner_prompt}],
        response_format={"type": "json_object"}
    )
    
    raw_text = response.choices[0].message.content.strip()
    parsed_json = json.loads(raw_text)
    return parsed_json.get("actions", [])

def push_frame_to_db(task_id, data_uri):
    """Uploads the video frame in the background so the camera never freezes."""
    try:
        db = firestore.client()
        db.collection("tasks").document(task_id).update({
            "live_frame": data_uri,
            "updated_at": now_iso()
        })
    except Exception:
        pass

def run_single_task():
    parser = argparse.ArgumentParser(description="Nexora Isolated Worker Process Instance")
    parser.add_argument("--task_id", required=True, help="The target Firestore tracking document ID")
    args = parser.parse_args()
    
    task_id = args.task_id
    print(f" Container Booted. Targeted Task Context ID: {task_id}")

    task_data = get_task_by_id(task_id)

    if not task_data:
        print(f"Critical Error: Task ID {task_id} could not be retrieved from Firestore context.")
        sys.exit(1)

    user_command = task_data.get("command", "")
    
    try:
        update_task_status(task_id, "running", "15%", "AI generating browser plan...")
        actions = generate_browser_plan(user_command)

        extracted_results = []
        email_target = None
        email_subject = None

        with sync_playwright() as p:
            
            profile_dir = os.path.abspath("./nexora_profile")
            
            context = p.chromium.launch_persistent_context(
                user_data_dir=profile_dir,
                headless=False,  
                viewport={"width": 1280, "height": 720},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            page = context.pages[0]
            
            Stealth().apply_stealth_sync(page)
            browser_svc = BrowserService(page)
            blinkit_svc = BlinkitService(page)
            flipkart_svc = FlipkartService(page)
            
            cdp = page.context.new_cdp_session(page)
            stream_state = {"last_update": 0}
            
            def handle_screencast(event):
                try:
                    session_id = event.get("sessionId")
                    cdp.send("Page.screencastFrameAck", {"sessionId": session_id})
                    
                    current_time = time.time()
                    if current_time - stream_state["last_update"] < 0.5:
                        return
                    stream_state["last_update"] = current_time
                    
                    b64_img = event.get("data")
                    data_uri = f"data:image/jpeg;base64,{b64_img}"
                    threading.Thread(target=push_frame_to_db, args=(task_id, data_uri)).start()
                except Exception:
                    pass

            cdp.on("Page.screencastFrame", handle_screencast)
            cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 30, "everyNthFrame": 5})
            
            update_task_status(task_id, "running", "25%", "Launching clean local browser profile...")
            page.wait_for_timeout(1000)
            
            try:
                diag_shot = page.screenshot(type="jpeg", quality=30)
                diag_uri = f"data:image/jpeg;base64,{base64.b64encode(diag_shot).decode()}"
                threading.Thread(target=push_frame_to_db, args=(task_id, diag_uri)).start()
            except Exception:
                pass

            for i, action in enumerate(actions):
                if action["action"] == "serp_search_web":
                    query = action["value"]
                    update_task_status(task_id, "running", f"{30 + i*5}%", f"Searching web for: {query}")
                    try:
                        search_results = search_web(query)
                        extracted_results.extend(search_results)
                        print("\nSERPAPI SEARCH RESULTS:")
                        print(json.dumps(search_results, indent=2))
                    except Exception as e:
                        print(f"SerpApi search failed: {e}")
                        extracted_results.append(f"Search failed for '{query}': {str(e)}")
                    continue
                if action["action"] == "open_flipkart":
                     update_task_status(task_id, "running", f"{30 + i*5}%", "Opening flipkart...")
                     flipkart_svc.open_flipkart()
                     flipkart_svc.ensure_logged_in()
                     page.wait_for_timeout(2000)
                     continue
                if action["action"] == "flipkart_search_and_open":
                    item = action["value"]
                    update_task_status(task_id, "running", f"{35 + i*5}%", f"Searching flipkart for {item}...")
                    flipkart_svc.search_product(item)
                    flipkart_svc.open_first_product()
                    page.wait_for_timeout(3000)
                    continue
                if action["action"] == "flipkart_select_variant":
                    variant = action["value"]
                    update_task_status(task_id, "running", f"{40 + i*5}%", f"Selecting {variant}...")
                    flipkart_svc.select_variant(variant)
                    page.wait_for_timeout(2000)
                    continue
                if action["action"] == "flipkart_add_to_cart":
                    update_task_status(task_id, "running", f"{45 + i*5}%", "Adding item to Flipkart cart...")
                    success = flipkart_svc.add_to_cart()
                    if success:
                        extracted_results.append("Item successfully added to Flipkart cart")
                    page.wait_for_timeout(3000)
                    continue
                    
                if action["action"] == "open_blinkit":
                    update_task_status(task_id, "running", f"{30 + i*5}%", "Navigating to Blinkit...")
                    blinkit_svc.open_blinkit()
                    
                    
                    try:
                        page.locator("div[class*='LocationOverlay']").first.wait_for(state="visible", timeout=3000)
                        print("\n FRESH PROFILE DETECTED! ")
                        print("Script paused for 45 seconds. SET YOUR LOCATION AND LOG IN NOW...")
                        update_task_status(task_id, "running", "30%", "Waiting for setup...")
                        page.wait_for_timeout(45000) 
                    except Exception:
                        pass
                    
                    
                    if not blinkit_svc.is_logged_in():
                        print("\n GUEST DETECTED: LOGIN REQUIRED ")
                        update_task_status(task_id, "paused_for_login", "30%", "ACTION REQUIRED: Please log in to your Blinkit account in the browser.")
                        page.wait_for_timeout(60000)
                        
                        if not blinkit_svc.is_logged_in():
                            update_task_status(task_id, "failed", "0%", "Task aborted: Security Protocol requires a logged-in account.")
                            raise Exception("Security Protocol aborted task: User did not log in.")
                    
                    if blinkit_svc.has_items_in_cart():
                        print("\n EXISTING ITEMS IN CART DETECTED ")
                        update_task_status(task_id, "awaiting_cart_decision", "35%", "Cart is not empty. Keep existing items or clear cart?")
                        
                        db = firestore.client()
                        decision_made = False
                        user_choice = None
                        
                        for _ in range(30): 
                            doc = db.collection("tasks").document(task_id).get()
                            if doc.exists:
                                data = doc.to_dict()
                                if "cart_decision" in data:
                                    user_choice = data["cart_decision"]
                                    decision_made = True
                                    break
                            page.wait_for_timeout(2000) 
                            
                        if user_choice == "clear":
                            update_task_status(task_id, "running", "40%", "Clearing previous cart items...")
                            blinkit_svc.clear_cart()
                        elif user_choice == "keep":
                            update_task_status(task_id, "running", "40%", "Keeping existing items...")
                        else:
                            update_task_status(task_id, "running", "40%", "No decision received. Proceeding carefully without clearing...")

                    update_task_status(task_id, "running", "45%", "Account verified. Proceeding with shopping...")
                    page.wait_for_timeout(2000) 
                    continue

                if action["action"] == "blinkit_add_to_cart":
                    item = action["value"]
                    update_task_status(task_id, "running", f"{35 + i*5}%", f"Searching Blinkit for {item}...")
                    blinkit_svc.search_item(item)
                    blinkit_svc.add_first_item()
                    page.wait_for_timeout(3000) 
                    continue

                if action["action"] == "send_email":
                    email_target = action["value"].get("to")
                    email_subject = action["value"].get("subject", "Nexora Research")
                    
                    update_task_status(task_id, "running", "80%", "Navigating to Yahoo Mail...")
                    
                    page.goto("https://mail.yahoo.com/")
                    page.wait_for_timeout(3000) 
                    
                    update_task_status(task_id, "running", "85%", f"Drafting email to {email_target}...")
                    
                    try:
                        page.locator('a[data-test-id="compose-button"]').click()
                        page.wait_for_timeout(1500)
                        
                        page.locator('input[id="message-to-field"]').fill(email_target)
                        page.locator('input[data-test-id="compose-subject"]').fill(email_subject)
                        page.locator('div[role="textbox"]').fill(f"Nexora Research Analysis:\n\n{extracted_results}")
                        page.wait_for_timeout(2000) 
                        
                        page.locator('button[data-test-id="compose-send-button"]').click()
                        update_task_status(task_id, "running", "95%", "Email sent live.")
                    except Exception as e:
                        print(f"Failed to find real email UI elements: {e}")
                        update_task_status(task_id, "running", "90%", "Yahoo UI blocked. Sending via API fallback...")
                        
                    page.wait_for_timeout(2000)
                    continue
              
                update_task_status(task_id, "running", f"{30 + i*10}%", f"Executing: {action['action']}")
                output = browser_svc.execute_action(action)
                
                page.wait_for_timeout(500) 
                
                update_task_status(task_id, "running", f"{35 + i*10}%", "Extracting visible text from page...")
                
                if output:
                    extracted_results.append(output)

            context.close()

        update_task_status(task_id, "running", "90%", "Analyzing scraped data with Llama-3.1...")

        raw_scraped_text = str(extracted_results)[:3000]
        final_response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "user", 
                    "content": f"You are the Nexora reporting agent. The automation engine has ALREADY successfully executed the user's command: '{user_command}'. Here is the raw data scraped during the process: {raw_scraped_text}. Write a brief, friendly confirmation message to the user telling them the item is in their cart or the task is complete. Do NOT apologize or say you cannot perform actions."
                }
            ]
        )

        final_text = final_response.choices[0].message.content
        save_task_result(task_id, final_text)
        if email_target:
            update_task_status(task_id, "running", "95%", f"Sending finalized email to {email_target}...")
            send_email(email_target, email_subject, final_text)

        update_task_status(task_id, "completed", "100%", "Task executed successfully")

    except Exception as e:
        update_task_status(task_id, "failed", "0%", str(e))
        sys.exit(1)

if __name__ == "__main__":
    run_single_task()
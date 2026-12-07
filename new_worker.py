import json
import time
import os
import sys
import argparse
import base64
import threading
import traceback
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
from firebase_service import get_task_by_id, update_task_status, save_task_result

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

WEBMAIL_DOMAINS = (
    "mail.google.com",
    "mail.yahoo.com",
    "login.yahoo.com",
    "outlook.live.com",
    "outlook.office.com",
    "accounts.google.com",
)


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

    RULES:
1. If user asks for research/information/search, use browser research actions.
2. If user asks for groceries/shopping/cart/order, use Blinkit actions.
3. If user mentions Flipkart or adding commercial products like iPhones or clothes, use Flipkart actions.
4. CRITICAL VARIANT RULE: If an item specifies a color and storage, emit independent sequential 'flipkart_select_variant' steps for each attribute.
5. Return ONLY valid JSON.
6. Do not explain anything.
7. For Blinkit items, keep the full product name. Do not shorten it.
8. NEVER use 'open_url' to visit Gmail, Yahoo Mail, Outlook, or any webmail/login page. Use ONLY the 'send_email' action to send emails.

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
        response_format={"type": "json_object"},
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
            "updated_at": now_iso(),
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
        print("Generated plan:", actions)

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
                args=["--disable-blink-features=AutomationControlled"],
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
                act_name = action.get("action")

                if act_name == "open_url":
                    url = str(action.get("value", ""))
                    if any(domain in url.lower() for domain in WEBMAIL_DOMAINS):
                        print(f"Skipping webmail login URL: {url}")
                        continue

                if act_name == "open_flipkart":
                    update_task_status(task_id, "running", f"{30 + i*5}%", "Opening flipkart...")
                    flipkart_svc.open_flipkart()
                    flipkart_svc.ensure_logged_in()
                    page.wait_for_timeout(2000)
                    continue

                if act_name == "flipkart_search_and_open":
                    item = action["value"]
                    update_task_status(task_id, "running", f"{35 + i*5}%", f"Searching flipkart for {item}...")
                    flipkart_svc.search_product(item)
                    flipkart_svc.open_first_product()
                    page.wait_for_timeout(3000)
                    continue

                if act_name == "flipkart_select_variant":
                    variant = action["value"]
                    update_task_status(task_id, "running", f"{40 + i*5}%", f"Selecting {variant}...")
                    flipkart_svc.select_variant(variant)
                    page.wait_for_timeout(2000)
                    continue

                if act_name == "flipkart_add_to_cart":
                    update_task_status(task_id, "running", f"{45 + i*5}%", "Adding item to Flipkart cart...")
                    success = flipkart_svc.add_to_cart()
                    if success:
                        extracted_results.append("Item successfully added to Flipkart cart")
                    page.wait_for_timeout(3000)
                    continue

                if act_name == "open_blinkit":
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
                        user_choice = None

                        for _ in range(30):
                            doc = db.collection("tasks").document(task_id).get()
                            if doc.exists:
                                data = doc.to_dict()
                                if "cart_decision" in data:
                                    user_choice = data["cart_decision"]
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

                if act_name == "blinkit_add_to_cart":
                    item = action["value"]
                    update_task_status(task_id, "running", f"{35 + i*5}%", f"Searching Blinkit for {item}...")
                    blinkit_svc.search_item(item)
                    blinkit_svc.add_first_item()
                    page.wait_for_timeout(3000)
                    continue

                if act_name == "send_email":
                    email_val = action.get("value", {})
                    if isinstance(email_val, dict):
                        email_target = email_val.get("to")
                        email_subject = email_val.get("subject", "Nexora Research")
                    else:
                        email_target = str(email_val).strip()
                        email_subject = "Nexora Research"

                    update_task_status(task_id, "running", "85%", f"Prepared SMTP email delivery to {email_target}...")
                    continue

                update_task_status(task_id, "running", f"{30 + i*10}%", f"Executing: {act_name}")
                output = browser_svc.execute_action(action)

                page.wait_for_timeout(500)

                if output:
                    extracted_results.append(output)

            context.close()

        update_task_status(task_id, "running", "90%", "Analyzing scraped data...")

        raw_scraped_text = str(extracted_results)[:3000]
        final_response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"You are the Nexora reporting agent. The automation engine executed the user's command: "
                        f"'{user_command}'. Raw data collected: {raw_scraped_text}. "
                        f"If the user asked for research or a summary, write a clean, concise summary using the raw data. "
                        f"If the user asked for a shopping action, confirm the item was added to the cart. "
                        f"Do NOT apologize or say you cannot perform actions."
                    ),
                }
            ],
        )

        final_text = final_response.choices[0].message.content
        save_task_result(task_id, final_text)

        if email_target:
            update_task_status(task_id, "running", "95%", f"Sending finalized email to {email_target}...")
            mail_status = send_email(email_target, email_subject, final_text)
            print("Email delivery status:", mail_status)

        update_task_status(task_id, "completed", "100%", "Task executed successfully")

    except Exception as e:
        traceback.print_exc()
        update_task_status(task_id, "failed", "0%", str(e))
        sys.exit(1)


if __name__ == "__main__":
    run_single_task()
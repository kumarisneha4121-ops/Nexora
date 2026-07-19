from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import os

print("Booting Clean Authentication Profile...")

with sync_playwright() as p:
    profile_dir = os.path.abspath("./nexora_profile")
    
    context = p.chromium.launch_persistent_context(
        user_data_dir=profile_dir,
        headless=False,
        viewport={"width": 1280, "height": 720},
        args=["--disable-blink-features=AutomationControlled"]
    )
    
    page = context.pages[0]
    Stealth().apply_stealth_sync(page)
    
    print("\nNavigating to Blinkit...")
    page.goto("https://blinkit.com")
    
    print("\n ACTION REQUIRED: ")
    print("1. Log in with your phone number and OTP.")
    print("2. Set your EXACT delivery address (match your phone exactly).")
    print("3. Do not close the window. Wait for the timer to finish.")
    print("\nYou have 2 minutes. Go!")
    
    
    page.wait_for_timeout(120000)
    
    print("\nTime is up. Saving cookies to hard drive...")
    
    
    context.close()
    
    print(" Profile saved securely! You can now use Nexora.")
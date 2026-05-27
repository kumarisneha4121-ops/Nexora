from playwright.sync_api import sync_playwright
from blinkit_service import BlinkitService

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    


    blinkit = BlinkitService(page)

    blinkit.open_blinkit()
    blinkit.set_location("Motihari Bus Stand")
    blinkit.search_item("tomato")
    blinkit.add_first_item()

    page.wait_for_timeout(60000)

browser.close()
from playwright.sync_api import Page

class BrowserService:
    def __init__(self, page: Page):
        self.page = page

    def execute_action(self, action_dict):
        action = action_dict.get("action")
        value = action_dict.get("value", "")

        print(f" Executing: {action} {value}")

        if action == "open_url":
            self.page.goto(value)
            self.page.wait_for_load_state("domcontentloaded")
            
        elif action == "click_text":
            self.page.get_by_text(value).first.click()
            self.page.wait_for_load_state("domcontentloaded")
            
        elif action == "type_text":
            self.page.keyboard.type(value)
            
        elif action == "search_text":
            search_box = self.page.locator('input[name="q"], textarea[name="q"], input[type="search"], input[type="text"]').first
            search_box.fill(value)
            self.page.keyboard.press("Enter")
            
    
            try:
                self.page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                pass 
            self.page.wait_for_timeout(2000)
            
        elif action == "scroll_down":
            self.page.evaluate("window.scrollBy(0, window.innerHeight)")
            
        elif action == "extract_visible_text":
            
            try:
                self.page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:
                pass
            self.page.wait_for_timeout(1000)
            return self.page.locator("body").inner_text()
            
        elif action == "extract_links":
            return self.page.evaluate("Array.from(document.querySelectorAll('a')).map(a => a.href)")
            
        else:
            print(f" Unknown action: {action}")
        
        return None
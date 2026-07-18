class BlinkitService:
    def __init__(self, page):
        self.page = page

    def open_blinkit(self):
        try:
            self.page.goto("https://blinkit.com", wait_until="domcontentloaded", timeout=60000)
        except Exception as e:
            
            print(f"Navigation warning: {e}")
            pass
            
        self.page.wait_for_timeout(3000)


    def set_location(self, location):
    
       location_box = self.page.locator("input").first
       location_box.click()
       location_box.fill(location)

       self.page.wait_for_timeout(1500)

    
       print(self.page.locator("body").inner_text())

    
       self.page.get_by_text(location, exact=False).last.click()

       self.page.wait_for_timeout(2000)


    def search_item(self, item_name):
        self.page.wait_for_timeout(1500)

    # Click the stable search bar container, not the animated Search text
        search_bar = self.page.locator('[class*="SearchBar"]').first
        search_bar.click(force=True)

        self.page.wait_for_timeout(1000)

    # After clicking search bar, Blinkit should show actual input
        inputs = self.page.locator("input")
        count = inputs.count()

        print("INPUT COUNT AFTER SEARCH CLICK:", count)

        for i in range(count):
         try:
            print(i, inputs.nth(i).get_attribute("placeholder"))
         except:
            pass

    # Use the last input because product search usually opens as a new active input
        search_box = inputs.last
        search_box.click(force=True)
        search_box.fill(item_name)

        self.page.wait_for_timeout(1000)
        self.page.keyboard.press("Enter")

        self.page.wait_for_timeout(3000)

    def add_first_matching_item(self, item_name):
        page_text = self.page.locator("body").inner_text().lower()

        if item_name.lower() not in page_text:
            print(f"Item not found: {item_name}")
            return False

        add_button = self.page.get_by_text("ADD").first
        add_button.click()
        self.page.wait_for_timeout(1000)

        print(f"Added item: {item_name}")
        return True

    def add_first_item(self):
        self.page.wait_for_timeout(3000)
        add_button = self.page.get_by_text("ADD", exact=True).first
        add_button.click()
        self.page.wait_for_timeout(3000)
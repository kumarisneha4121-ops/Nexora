class BlinkitService:
    def __init__(self, page):
        self.page = page

    def open_blinkit(self):
        self.page.goto("https://blinkit.com")
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(3000)


    def set_location(self, location):
    
       location_box = self.page.locator("input").first
       location_box.click()
       location_box.fill(location)

       self.page.wait_for_timeout(3000)

    
       print(self.page.locator("body").inner_text())

    
       self.page.get_by_text(location, exact=False).last.click()

       self.page.wait_for_timeout(3000)


    def search_item(self, item_name):
         self.page.wait_for_timeout(3000)

    
         self.page.get_by_text("Search", exact=False).first.click()
         self.page.wait_for_timeout(1000)

    
         self.page.keyboard.type(item_name)
         self.page.wait_for_timeout(1000)
         self.page.keyboard.press("Enter")

         self.page.wait_for_timeout(4000)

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
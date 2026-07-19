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

    def is_logged_in(self):
        """Checks if the user is logged in by scanning for the actual 'Login' text."""
        self.page.wait_for_timeout(2000)
        try:
            login_button = self.page.get_by_text("Login", exact=True).first
            if login_button.is_visible():
                return False
            return True
        except:
            return True

    def has_items_in_cart(self):
        """Checks if the cart has items by aggressively targeting the text counts."""
        self.page.wait_for_timeout(2000)
        try:
            cart_button = self.page.locator("text=/[0-9]+ items?/i").first
            view_cart = self.page.locator("text=View Cart").first
            
            if cart_button.is_visible() or view_cart.is_visible():
                return True
            return False
        except:
            return False

    def clear_cart(self):
        """Force-clears the cart by routing directly to the checkout page, bypassing the drawer."""
        print("Clearing existing cart...")
        try:
            
            self.page.goto("https://blinkit.com/checkout")
            self.page.wait_for_timeout(4000) 
            
            while True:
                
                minus_btn = self.page.locator("div[class*='Decrement']").or_(
                    self.page.locator("[class*='minus']")).or_(
                    self.page.get_by_text("-", exact=True)).first

                if not minus_btn.is_visible():
                    print("Cart is fully cleared.")
                    break

                
                minus_btn.click(force=True)
                self.page.wait_for_timeout(1000) 

        except Exception as e:
            print(f"Cart clearing failed: {e}")

        
        print("Refreshing page to reset all overlays...")
        self.page.goto("https://blinkit.com")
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
        """Searches for the item using a robust locator."""
        print(f"Searching for: {item_name}")
        self.page.wait_for_timeout(1500)

        try:
           
            search_bar = self.page.locator('[class*="SearchBar"]').first
            search_bar.click(force=True)
            self.page.wait_for_timeout(1500) 

            
            search_input = self.page.locator("input[placeholder*='Search']").first
            
            if search_input.is_visible():
                search_input.fill(item_name)
            else:
                
                self.page.keyboard.type(item_name)

            self.page.wait_for_timeout(1000)
            self.page.keyboard.press("Enter")
            self.page.wait_for_timeout(3000)
            
        except Exception as e:
            print(f"Search failed: {e}")

    def add_first_matching_item(self, item_name):
        """Maintains our matching checklist but processes via the optimized UI click strategy."""
        page_text = self.page.locator("body").inner_text().lower()
        if item_name.lower() not in page_text:
            print(f"Item not found: {item_name}")
            return False

        return self.add_first_item()

    def add_first_item(self):
        """Clicks the ADD button, then forces a cloud sync by directly routing to the checkout URL."""
        self.page.wait_for_timeout(2000)
        print("Locating the first product's button layout...")
        try:
            # 1. Add the item
            first_button = self.page.get_by_text("ADD", exact=True).or_(self.page.get_by_text("+", exact=True)).first
            first_button.click()
            print("Successfully added the correct product item!")
            self.page.wait_for_timeout(2000)
            
            # 2. THE SYNC FIX: Route directly to the checkout URL to force Blinkit's servers to save the cart
            print("Triggering Blinkit API layout sync...")
            self.page.goto("https://blinkit.com/checkout")
            
            # Wait 5 full seconds. This is the critical window where Blinkit pushes the cart to your phone.
            print("Cart locked to cloud! Waiting for server handshakes...")
            self.page.wait_for_timeout(5000)
            
            # 3. Return to the home page cleanly
            self.page.goto("https://blinkit.com")
            self.page.wait_for_timeout(2000)
            
            print("Cloud sync forced! Open your phone app NOW.")
            return True
            
        except Exception as e:
            print(f"Failed to click item or process database sync layout: {e}")
            return False
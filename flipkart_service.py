from playwright.sync_api import TimeoutError


class FlipkartService:
    def __init__(self, page):
        self.page = page

    def open_flipkart(self):
        self.page.goto(
            "https://www.flipkart.com",
            wait_until="domcontentloaded",
            timeout=60000,
        )
        self.page.wait_for_timeout(3000)

    def ensure_logged_in(self):
        """
        First run:
        user logs in manually.

        Later runs:
        persistent profile reuses cookies.
        """
        try:
            self.page.get_by_text(
                "Login",
                exact=False,
            ).first.wait_for(timeout=5000)

            print("Flipkart login required.")
            print("Please login manually.")

            self.page.pause()

        except Exception:
            print("Already logged in.")

    def search_product(self, product_name):
        search_box = self.page.get_by_placeholder(
            "Search for Products, Brands and More"
        ).first

        search_box.wait_for(timeout=15000)
        search_box.click()
        search_box.fill(product_name)
        self.page.keyboard.press("Enter")

        try:
            self.page.wait_for_url("**/search**", timeout=15000)
        except TimeoutError:
            pass

        self.page.wait_for_load_state("domcontentloaded")
        self.page.locator('a[href*="/p/"]').first.wait_for(timeout=15000)
        self.page.wait_for_timeout(2000)

    def open_first_product(self):
        products = self.page.locator('a[href*="/p/"]')
        products.first.wait_for(timeout=15000)

        if products.count() == 0:
            raise Exception("No products found")

        product_url = products.first.get_attribute("href")

        if not product_url:
            raise Exception("Product URL not found")

        if product_url.startswith("/"):
            product_url = "https://www.flipkart.com" + product_url

        print("Opening:", product_url)

        self.page.goto(
            product_url,
            wait_until="domcontentloaded",
            timeout=60000,
        )
        self.page.wait_for_timeout(3000)

    def select_variant(self, value):
        try:
            option = self.page.get_by_text(
                str(value),
                exact=False,
            ).first

            option.scroll_into_view_if_needed()
            option.click()

            self.page.wait_for_timeout(2000)

            print(f"Selected variant: {value}")
            return True

        except Exception:
            print(f"Variant not found: {value}")
            return False

    def add_to_cart(self):
        candidates = [
            self.page.get_by_role("button", name="Add to cart"),
            self.page.get_by_text("ADD TO CART", exact=False),
            self.page.get_by_text("Add to cart", exact=False),
        ]

        for btn in candidates:
            try:
                btn.first.wait_for(timeout=5000)
                btn.first.scroll_into_view_if_needed()
                btn.first.click()

                self.page.wait_for_timeout(3000)

                print("Added to cart")
                return True

            except Exception:
                pass

        raise Exception("Add to Cart button not found")

    def get_clickable_elements(self):
        return self.page.evaluate(
            """
            () => {
                const elements = document.querySelectorAll(
                    "button, a, [role='button']"
                );

                return Array.from(elements).map((el, index) => ({
                    index,
                    text: el.innerText ? el.innerText.trim() : "",
                    aria: el.getAttribute("aria-label"),
                    title: el.getAttribute("title"),
                    tag: el.tagName.toLowerCase()
                }));
            }
            """
        )
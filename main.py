# main.py
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import pandas as pd
import json
import time
import random
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

# PROXIES = [
#     {
#         "server": "http://proxy1:8000",
#         "username": "user",
#         "password": "pass"
#     },
#     {
#         "server": "http://proxy2:8000",
#         "username": "user",
#         "password": "pass"
#     },
#     {
#         "server": "http://proxy3:8000",
#         "username": "user",
#         "password": "pass"
#     }
# ]

# def get_proxy():
#     return random.choice(PROXIES)


class PlaywrightScraper:
    def __init__(
        self,
        headless=True,
        use_proxy=False,
        use_blocker=True,
        proxy_config=None,
        # proxy_config=get_proxy()
    ):
        # Run browser without opening UI if headless=True
        self.headless = headless

        # Whether to route traffic through a proxy
        self.use_proxy = use_proxy

        # Whether to block heavy resources like images/fonts for speed
        self.use_blocker = use_blocker

        # Proxy settings dictionary, if any
        self.proxy_config = proxy_config

        # List that will store all scraped records
        self.data = []

    def block_resources(self, route, request):
        """
        This function intercepts every browser request.
        It blocks unnecessary resources to make scraping faster.
        """
        blocked_types = ["image", "stylesheet", "font", "media"]

        # If request type is in blocked list, stop it
        if request.resource_type in blocked_types:
            route.abort()
        else:
            # Otherwise allow request
            route.continue_()

    def safe_text(self, locator, timeout=2000):
        """
        Safely get text from a locator.
        Returns None instead of crashing if selector is missing.
        """
        try:
            value = locator.first.text_content(timeout=timeout)
            return value.strip() if value else None
        except Exception:
            return None

    def safe_attr(self, locator, attr, timeout=2000):
        """
        Safely get an attribute from a locator.
        Returns None instead of crashing if selector is missing.
        """
        try:
            value = locator.first.get_attribute(attr, timeout=timeout)
            return value.strip() if value else None
        except Exception:
            return None

    def scrape_paginated_products(self, url, max_page=2):
        """
        Scrape pages where pagination is controlled by URL query params
        like ?page=1, ?page=2, etc.
        """
        with sync_playwright() as p:
            # Launch options for browser
            launch_args = {
                "headless": self.headless
            }

            # Add proxy config if enabled
            if self.use_proxy and self.proxy_config:
                launch_args["proxy"] = self.proxy_config

            # Start Chromium browser
            browser = p.chromium.launch(**launch_args)

            # Create browser context to mimic a real browser session
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1366, "height": 768},
                locale="en-US",
                timezone_id="America/New_York"
            )

            # Open a new tab/page
            page = context.new_page()

            # Enable request blocking if desired
            if self.use_blocker:
                page.route("**/*", self.block_resources)

            # Extra headers to look more like a normal browser
            page.set_extra_http_headers({
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1"
            })

            current_page = 1

            # Loop through paginated pages
            while current_page <= max_page:
                target_url = f"{url}?page={current_page}"
                print(f"Scraping page {current_page}: {target_url}")

                try:
                    # Open target page
                    page.goto(target_url, wait_until="domcontentloaded", timeout=30000)

                    # Wait until network becomes quieter
                    page.wait_for_load_state("networkidle", timeout=10000)

                    # Wait until at least one product card appears
                    page.wait_for_selector(".product-card", timeout=10000)

                    # Small wait so dynamic content finishes loading
                    page.wait_for_timeout(random.randint(1000, 2000))

                except PlaywrightTimeoutError:
                    print(f"Timeout while loading page {current_page}")
                    current_page += 1
                    continue
                except Exception as e:
                    print(f"Error loading page {current_page}: {e}")
                    current_page += 1
                    continue

                # Use count() + nth() instead of .all() for more stable iteration
                products = page.locator(".product-card")
                product_count = products.count()

                # If nothing found, stop loop
                if product_count == 0:
                    print(f"No products found on page {current_page}. Stopping.")
                    break

                print(f"Found {product_count} products on page {current_page}")

                # Loop through each product card and extract fields
                for i in range(product_count):
                    product = products.nth(i)
                    print(f"Parsing product {i + 1}/{product_count} on page {current_page}...")

                    try:
                        # Try original selectors first, then fallback selectors
                        title = (
                            self.safe_text(product.locator(".product-card__title"))
                            or self.safe_text(product.locator("h3"))
                            or self.safe_text(product.locator("h2"))
                            or self.safe_text(product.locator("a"))
                        )

                        price = (
                            self.safe_text(product.locator(".product-card__price"))
                            or self.safe_text(product.locator("[class*='price']"))
                            or self.safe_text(product.locator("text=/€|\\$|£/"))
                        )

                        link = self.safe_attr(product.locator("a"), "href")

                        # Save parsed result into self.data
                        self.data.append({
                            "page": current_page,
                            "title": title,
                            "price": price,
                            "link": link
                        })

                    except Exception as e:
                        print(f"Error parsing product {i + 1}: {e}")

                current_page += 1

                # Small delay between page requests
                time.sleep(random.uniform(1, 2))

            # Close browser when done
            browser.close()

    def scrape_load_more_products(self, url):
        """
        Scrape pages where items load after clicking a 'Load More' button.
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context()
            page = context.new_page()

            if self.use_blocker:
                page.route("**/*", self.block_resources)

            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            while True:
                try:
                    # Count products before clicking
                    old_count = page.locator(".product-card").count()

                    # Try to find the load more button
                    button = page.locator("text=Load more")

                    # Stop if button does not exist
                    if button.count() == 0:
                        print("No 'Load more' button found. Done.")
                        break

                    # Stop if button is hidden
                    if not button.is_visible():
                        print("'Load more' button not visible. Done.")
                        break

                    # Click button
                    button.click()
                    page.wait_for_timeout(2000)

                    # Count products again after click
                    new_count = page.locator(".product-card").count()

                    # If no new products appeared, stop loop
                    if new_count == old_count:
                        print("No new products loaded. Done.")
                        break

                except Exception as e:
                    print(f"Load more loop stopped: {e}")
                    break

            # After all items are loaded, extract them
            products = page.locator(".product-card")
            product_count = products.count()
            print(f"Found total {product_count} products")

            for i in range(product_count):
                product = products.nth(i)
                try:
                    title = (
                        self.safe_text(product.locator(".product-card__title"))
                        or self.safe_text(product.locator("h3"))
                        or self.safe_text(product.locator("h2"))
                        or self.safe_text(product.locator("a"))
                    )

                    price = (
                        self.safe_text(product.locator(".product-card__price"))
                        or self.safe_text(product.locator("[class*='price']"))
                        or self.safe_text(product.locator("text=/€|\\$|£/"))
                    )

                    link = self.safe_attr(product.locator("a"), "href")

                    self.data.append({
                        "title": title,
                        "price": price,
                        "link": link
                    })
                except Exception as e:
                    print(f"Error parsing product {i + 1}: {e}")

            browser.close()

    def scrape_infinite_scroll_products(self, url):
        """
        Scrape pages where new content appears while scrolling down.
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context()
            page = context.new_page()

            if self.use_blocker:
                page.route("**/*", self.block_resources)

            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            previous_count = 0

            while True:
                # Count current visible products
                current_count = page.locator(".product-card").count()
                print(f"Visible products: {current_count}")

                # If count did not increase, assume loading has ended
                if current_count == previous_count:
                    print("No more new products found. Done scrolling.")
                    break

                previous_count = current_count

                # Scroll to page bottom
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

                # Wait for more products to load
                page.wait_for_timeout(2000)

            # Extract all loaded products
            products = page.locator(".product-card")
            product_count = products.count()

            for i in range(product_count):
                product = products.nth(i)
                try:
                    title = (
                        self.safe_text(product.locator(".product-card__title"))
                        or self.safe_text(product.locator("h3"))
                        or self.safe_text(product.locator("h2"))
                        or self.safe_text(product.locator("a"))
                    )

                    price = (
                        self.safe_text(product.locator(".product-card__price"))
                        or self.safe_text(product.locator("[class*='price']"))
                        or self.safe_text(product.locator("text=/€|\\$|£/"))
                    )

                    link = self.safe_attr(product.locator("a"), "href")

                    self.data.append({
                        "title": title,
                        "price": price,
                        "link": link
                    })
                except Exception as e:
                    print(f"Error parsing product {i + 1}: {e}")

            browser.close()

    def to_dataframe(self):
        """
        Convert scraped list of dictionaries into a pandas DataFrame.
        Useful for analysis and export.
        """
        return pd.DataFrame(self.data)

    def export_csv(self, filename="output/products_output.csv"):
        """
        Save scraped data to CSV file.
        """
        df = self.to_dataframe()
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(filename, index=False)
        return filename

    def export_json(self, filename="output/products_output.json"):
        """
        Save scraped data to JSON file.
        """
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)
        return filename


def main():
    # Create scraper object
    scraper = PlaywrightScraper(
        headless=False,      # show browser while testing
        use_proxy=False,     # change to True if using proxy
        use_blocker=True,    # block images/fonts for speed
        proxy_config={
            # "server": "http://proxy-host:port",
            # "username": "your-username",
            # "password": "your-password"
        },
        # proxy_config = {
        # "server": os.getenv("PROXY_SERVER"),
        # "username": os.getenv("PROXY_USER"),
        # "password": os.getenv("PROXY_PASS")
        # }
    )

    # Choose ONE depending on the site style:

    # 1. For paginated websites like ?page=1, ?page=2
    scraper.scrape_paginated_products(
        url="https://sandbox.oxylabs.io/products",
        max_page=2
    )

    # 2. For sites with a 'Load more' button
    # scraper.scrape_load_more_products("https://example.com/products")

    # 3. For sites with infinite scrolling
    # scraper.scrape_infinite_scroll_products("https://example.com/products")

    # Convert results to dataframe
    df = scraper.to_dataframe()
    print(df.head(10).to_string())

    # Save results
    csv_file = scraper.export_csv("output/products_output.csv")
    json_file = scraper.export_json("output/products_output.json")

    print(f"\nSaved CSV: {csv_file}")
    print(f"Saved JSON: {json_file}")


if __name__ == "__main__":
    main()
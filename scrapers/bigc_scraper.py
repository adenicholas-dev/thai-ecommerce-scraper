#!/usr/bin/env python3
"""
BigC.co.th Product Scraper - FIXED FOR MASTER SCRAPER
======================================================
Fixed the async/await issue for proper integration
✅ ADDED: Stock status checking and filtering
"""

import asyncio
import json
from datetime import datetime
import os
import aiohttp
from urllib.parse import urlencode
from typing import List, Dict


class ProductFilter:
    """Filter products based on discount percentage and accessory keywords"""

    def __init__(self, min_discount_percent=10):
        self.min_discount_percent = min_discount_percent

        # Keywords to identify and exclude accessories
        self.exclude_keywords = [
            # Phone/Tablet Accessories
            'case', 'cover', 'shell', 'bumper', 'holder', 'mount', 'stand',
            'cable', 'charger', 'adapter', 'cord', 'wire', 'usb',
            'screen protector', 'tempered glass', 'film', 'protector',
            'stylus', 'pen', 'pencil',
            'card holder', 'wallet', 'pouch', 'sleeve', 'bag',
            'strap', 'band', 'wrist', 'clip', 'hook',
            'battery back cover', 'power bank', 'portable charger',
            'memory card', 'sd card', 'flash drive',
            'replacement part', 'spare part', 'back cover', 'housing',
            'lcd frame', 'bezel', 'flex cable', 'sensor', 'speaker earpiece',
            'front camera module', 'rear camera', 'fingerprint', 'button',
            'sim tray', 'charging port', 'headphone jack',
            'kickstand', 'ring', 'grip', 'popsocket',
            'cleaning', 'cleaner', 'wipe', 'cloth',
            'sticker', 'skin', 'decal', 'wrap',

            # Watch/Wearable Accessories
            'watch band', 'watch strap', 'watch case', 'watch cover',
            'watch charger', 'watch stand', 'watch holder',

            # Camera Accessories
            'lens', 'tripod', 'camera bag', 'camera case', 'camera strap',
            'camera battery', 'battery grip',

            # Computer Accessories
            'mouse', 'keyboard', 'mouse pad', 'webcam', 'usb hub',
            'laptop bag', 'laptop case', 'laptop sleeve', 'laptop stand',
            'cooling pad', 'external hard drive', 'usb drive',

            # TV/Monitor Accessories
            'hdmi cable', 'tv mount', 'tv stand', 'remote control',
            'antenna', 'wall mount', 'bracket',

            # Audio Accessories
            'earphone tips', 'ear tips', 'foam tips', 'earbud tips',
            'headphone case', 'headphone stand', 'aux cable',

            # Gaming Accessories
            'controller', 'game controller', 'joystick', 'game case',
            'charging dock', 'controller grip',

            # General Accessories
            'extension cord', 'power strip', 'surge protector',
            'organizer', 'storage box', 'carrying case',
            'screen cleaning', 'dust cover', 'protective film',

            # Kitchen Accessories (small items)
            'knife', 'spoon', 'fork', 'spatula', 'whisk',
            'cutting board', 'measuring cup', 'container',
            'bottle', 'cup', 'mug', 'plate', 'bowl',

            # Toy Accessories
            'toy car', 'action figure', 'doll', 'puzzle',
            'ball', 'blocks', 'cards',
        ]

    def is_accessory(self, product_name, brand_name=""):
        """Check if product is an accessory based on keywords"""
        combined_text = f"{product_name} {brand_name}".lower()

        for keyword in self.exclude_keywords:
            if keyword in combined_text:
                return True
        return False

    def calculate_discount_percent(self, original_price, current_price):
        """Calculate discount percentage"""
        try:
            original = float(str(original_price).replace(',', '').replace('฿', '').strip())
            current = float(str(current_price).replace(',', '').replace('฿', '').strip())

            if original > current and original > 0:
                discount_pct = round(((original - current) / original) * 100)
                return discount_pct
            return 0
        except:
            return 0

    def categorize_discount(self, discount_percent):
        """Categorize discount percentage into tiers"""
        if discount_percent >= 70:
            return "Critical Alert"
        elif discount_percent >= 50:
            return "Very High"
        elif discount_percent >= 40:
            return "High"
        elif discount_percent >= 30:
            return "Medium"
        elif discount_percent >= 20:
            return "Low"
        else:
            return "Very Low"

    def passes_filter(self, product):
        """Check if product passes all filters"""
        # ✅ FIX: Check stock status first
        stock_status = product.get('stock_status', 1)
        in_stock = product.get('in_stock', True)

        # Check if out of stock (stock_status == 0 or in_stock == False)
        if stock_status == 0 or not in_stock:
            return False, 'out_of_stock'

        # Check discount percentage
        discount_percent = product.get('discount_percent', 0)
        if discount_percent < self.min_discount_percent:
            return False, 'low_discount'

        # Check if accessory
        product_name = product.get('name', '')
        brand_name = product.get('brand', '')
        if self.is_accessory(product_name, brand_name):
            return False, 'accessory'

        return True, 'passed'


class BigCScraperScrapfly:
    def __init__(self, scrapfly_api_key, min_discount_percent=10):
        """
        Initialize the BigC scraper with ScrapFly

        Args:
            scrapfly_api_key: Your ScrapFly API key
            min_discount_percent: Minimum discount percentage to filter (default: 10%)
        """
        self.scrapfly_api_key = scrapfly_api_key
        self.scrapfly_base_url = "https://api.scrapfly.io/scrape"
        self.bigc_base_url = "https://www.bigc.co.th"

        # Categories to scrape
        self.categories = [
            {
                'url': "https://www.bigc.co.th/category/home-appliances-electronic-products",
                'name': 'home-appliances',
                'max_pages': 59
            },
            {
                'url': "https://www.bigc.co.th/category/smartphone",
                'name': 'smartphone',
                'max_pages': 10
            },
            {
                'url': "https://www.bigc.co.th/category/smart-television",
                'name': 'smart-television',
                'max_pages': 4
            },
            {
                'url': "https://www.bigc.co.th/category/computer-laptop",
                'name': 'computer-laptop',
                'max_pages': 6
            },
            {
                'url': "https://www.bigc.co.th/category/refrigerator",
                'name': 'refrigerator',
                'max_pages': 4
            },
            {
                'url': "https://www.bigc.co.th/category/home-lifestyle",
                'name': 'home-lifestyle',
                'max_pages': 85
            },
            {
                'url': "https://www.bigc.co.th/category/rice-cooker",
                'name': 'rice-cooker',
                'max_pages': 3
            },
            {
                'url': "https://www.bigc.co.th/category/washing-machine",
                'name': 'wash-machine',
                'max_pages': 3
            },
            {
                'url': "https://www.bigc.co.th/category/microwave-oven",
                'name': 'microwave-oven',
                'max_pages': 1
            },
            {
                'url': "https://www.bigc.co.th/category/air-conditioner",
                'name': 'air-conditioner',
                'max_pages': 2
            },
            {
                'url': "https://www.bigc.co.th/category/stationery-and-office-supplies",
                'name': 'stationery-and-office-supplies',
                'max_pages': 73
            }
        ]

        self.all_products = []
        self.product_filter = ProductFilter(min_discount_percent=min_discount_percent)

        # Track filtering statistics
        self.filter_stats = {
            'total_scraped': 0,
            'passed_filter': 0,
            'filtered_low_discount': 0,
            'filtered_accessory': 0,
            'filtered_out_of_stock': 0  # ✅ FIX: Added
        }

    async def scrapfly_request(self, url, render_js=True, max_retries=3):
        """Make a request through ScrapFly API with retry logic"""

        for attempt in range(max_retries):
            params = {
                'key': self.scrapfly_api_key,
                'url': url,
                'asp': 'true',
                'country': 'th',
                'render_js': 'true' if render_js else 'false',
            }

            scrapfly_url = f"{self.scrapfly_base_url}?{urlencode(params)}"

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(scrapfly_url) as response:
                        if response.status == 200:
                            data = await response.json()
                            return data
                        else:
                            error_text = await response.text()
                            try:
                                error_data = json.loads(error_text)
                                is_retryable = error_data.get('result', {}).get('error', {}).get('retryable', False)
                            except:
                                error_data = {}
                                is_retryable = False

                            # Check if error is retryable
                            if attempt < max_retries - 1 and (
                                    response.status in [422, 429, 500, 502, 503, 504] or is_retryable):
                                wait_time = 10 * (attempt + 1)
                                print(
                                    f"      ⚠️  Request failed (attempt {attempt + 1}/{max_retries}). Retrying in {wait_time}s...")
                                await asyncio.sleep(wait_time)
                                continue

                            print(f"      ❌ ScrapFly error {response.status}: {error_text[:500]}")
                            raise Exception(f"ScrapFly request failed: {response.status}")

            except aiohttp.ClientError as e:
                if attempt < max_retries - 1:
                    wait_time = 10 * (attempt + 1)
                    print(f"      ⚠️  Network error (attempt {attempt + 1}/{max_retries}). Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue
                raise

        raise Exception(f"Failed after {max_retries} attempts")

    def extract_products_from_html(self, html_content, category_name, page_number):
        """Extract products from HTML content"""
        products = []

        try:
            import re
            next_data_match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                                        html_content, re.DOTALL)

            if next_data_match:
                next_data = json.loads(next_data_match.group(1))

                # Get products from the correct location
                page_props = next_data.get('props', {}).get('pageProps', {})
                product_category = page_props.get('productCategory', {})
                products_summary = product_category.get('products_summary', {})
                product_list = products_summary.get('products', [])

                for product in product_list:
                    # ✅ FIX: Extract and validate stock status
                    stock_status = product.get('stock', 1)  # Default to 1 (in stock)
                    qty = product.get('qty', 0)

                    # Determine if in stock
                    in_stock = stock_status == 1 and qty > 0

                    products.append({
                        'name': product.get('name'),
                        'sku': product.get('sku'),
                        'current_price': product.get('final_price_incl_tax') or product.get('price_sales'),
                        'original_price': product.get('price_incl_tax') or product.get('price_base'),
                        'discount': None,
                        'image_url': product.get('thumbnail_image'),
                        'product_url': f"https://www.bigc.co.th/product/{product.get('slug')}.{product.get('product_id')}" if product.get(
                            'slug') else None,
                        'brand': None,
                        'stock_status': stock_status,  # ✅ FIX: Keep raw value
                        'in_stock': in_stock,  # ✅ FIX: Added boolean flag
                        'product_id': product.get('product_id'),
                        'category': category_name,
                        'page_number': page_number,
                        'unit': product.get('unit'),
                        'qty': qty,  # ✅ FIX: Store quantity
                        'scraped_at': datetime.now().isoformat()
                    })

        except Exception as e:
            print(f"      ⚠️  Error extracting from __NEXT_DATA__: {e}")

        # Calculate discount percentages
        for product in products:
            if product.get('original_price') and product.get('current_price'):
                discount_pct = self.product_filter.calculate_discount_percent(
                    product['original_price'],
                    product['current_price']
                )
                product['discount_percent'] = discount_pct

                if discount_pct > 0:
                    product['discount_tier'] = self.product_filter.categorize_discount(discount_pct)
                    if not product.get('discount'):
                        product['discount'] = f"ลด {discount_pct}%"
                else:
                    product['discount_percent'] = 0
                    product['discount_tier'] = None
            else:
                product['discount_percent'] = 0
                product['discount_tier'] = None

        return products

    async def scrape_category(self, category_info, category_index, start_page=1):
        """Scrape all pages of a category"""
        category_url = category_info['url']
        category_name = category_info['name']
        max_pages = category_info['max_pages']

        print(f"   📦 Category: {category_name} ({max_pages} pages)")

        page_number = start_page
        consecutive_errors = 0
        max_consecutive_errors = 5

        while page_number <= max_pages:
            page_url = f"{category_url}?page={page_number}" if page_number > 1 else category_url

            try:
                result = await self.scrapfly_request(page_url, render_js=True)
                html_content = result.get('result', {}).get('content', '')
                products = self.extract_products_from_html(html_content, category_name, page_number)

                # Apply filters
                filtered_products = []
                for product in products:
                    self.filter_stats['total_scraped'] += 1
                    passes, reason = self.product_filter.passes_filter(product)

                    if passes:
                        filtered_products.append(product)
                        self.filter_stats['passed_filter'] += 1
                    else:
                        if reason == 'low_discount':
                            self.filter_stats['filtered_low_discount'] += 1
                        elif reason == 'accessory':
                            self.filter_stats['filtered_accessory'] += 1
                        elif reason == 'out_of_stock':  # ✅ FIX: Track out of stock
                            self.filter_stats['filtered_out_of_stock'] += 1

                if len(filtered_products) > 0:
                    self.all_products.extend(filtered_products)

                consecutive_errors = 0
                page_number += 1

                if page_number <= max_pages:
                    await asyncio.sleep(3)

            except Exception as e:
                consecutive_errors += 1
                print(f"      ❌ Error on page {page_number}: {str(e)[:100]}")

                if consecutive_errors >= max_consecutive_errors:
                    print(f"      ⚠️  Too many errors. Skipping rest of category.")
                    break

                await asyncio.sleep(15 * consecutive_errors)
                page_number += 1

    async def scrape_all_categories(self):
        """Main scraping function"""
        for idx, category_info in enumerate(self.categories):
            await self.scrape_category(category_info, idx)

            if idx < len(self.categories) - 1:
                await asyncio.sleep(5)


# ============================================================================
# ENTRY POINT FOR MASTER SCRAPER (FIXED)
# ============================================================================
async def scrape_bigc_async() -> List[Dict]:
    """
    ASYNC entry point for master scraper
    Returns list of deals from BigC.co.th

    THIS IS AN ASYNC FUNCTION - call with await or asyncio.run()
    """
    print("   Starting BigC scraper...")

    scraper = BigCScraperScrapfly(
        scrapfly_api_key=os.getenv("SCRAPFLY_API_KEY", "your-scrapfly-api-key"),
        min_discount_percent=10
    )

    await scraper.scrape_all_categories()

    # Standardize deal format
    deals = []
    for deal in scraper.all_products:
        standardized = {
            'site': 'BigC.co.th',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('original_price', 0)) - float(deal.get('current_price', 0)),
            'url': deal.get('product_url', ''),
            'image': deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'sku': deal.get('sku', ''),
            'in_stock': deal.get('in_stock', True),  # ✅ FIX: Added field
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    print(f"   ✅ BigC complete: {len(deals)} deals")

    # ✅ FIX: Print filter statistics
    print(f"   📊 Filter Stats:")
    print(f"      Total scraped: {scraper.filter_stats['total_scraped']}")
    print(f"      Passed filter: {scraper.filter_stats['passed_filter']}")
    print(f"      Out of stock: {scraper.filter_stats['filtered_out_of_stock']}")
    print(f"      Low discount: {scraper.filter_stats['filtered_low_discount']}")
    print(f"      Accessories: {scraper.filter_stats['filtered_accessory']}")

    return deals


# For standalone testing
async def main():
    print("=" * 60)
    print("BIGC SCRAPER - ScrapFly Edition")
    print("=" * 60)

    deals = await scrape_bigc_async()

    print(f"\n💾 Found {len(deals)} total deals")

    # Save to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"bigc_deals_{timestamp}.json"

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({
            'scraped_at': datetime.now().isoformat(),
            'total_deals': len(deals),
            'deals': deals
        }, f, ensure_ascii=False, indent=2)

    print(f"Saved to: {filename}")


if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
import os
"""
PowerBuy.co.th Scraper - ENHANCED ACCESSORY FILTERING
====================================================
✅ UPDATED: Comprehensive Thai + English keyword filtering
Uses stockAvail field from listing data (no extra API calls!)
- Fast as version 1 (5 workers, 0.5s delay)
- Filters out-of-stock using stockAvail field
- Enhanced accessory detection with Thai keywords
- 40% minimum discount
"""

import requests
import json
from urllib.parse import urlencode
import re
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import List, Dict
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading


class ProductFilter:
    def __init__(self):
        # ✅ ENHANCED: Combined English + Thai accessory keywords
        self.exclude_keywords = [
            # English keywords
            'case', 'cases', 'cover', 'covers', 'shell', 'bumper',
            'cable', 'cables', 'charger', 'charging', 'adapter', 'cord', 'wire', 'usb',
            'screen protector', 'protector', 'tempered glass', 'glass film', 'film',
            'stylus', 'pen', 'pencil', 'strap', 'band', 'holder', 'mount', 'stand',
            'battery', 'power bank', 'powerbank', 'portable charger',
            'memory card', 'sd card', 'micro sd', 'flash drive',
            'bag', 'pouch', 'sleeve', 'skin', 'sticker',
            'earphone tips', 'ear tips', 'earbud tips', 'foam tips',
            'watch band', 'watch strap', 'smartwatch band',
            'lens protector', 'camera lens', 'lens film',
            'anti-reflecting', 'anti-glare', 'privacy screen',
            'replacement part', 'spare part',
            'cleaning kit', 'cleaner', 'cloth',
            'grip', 'ring', 'popsocket',
            'note paper screen',  # Specific Samsung accessory

            # Mouse and keyboard accessories
            'mouse', 'mice', 'mouse pad', 'mousepad',
            'keyboard', 'keycap', 'key cap',

            # Audio accessories
            'headphone stand', 'headset stand', 'aux cable', 'audio cable',
            'earphone case', 'headphone case', 'earbud case',
            'microphone', 'mic',

            # Gaming accessories
            'controller grip', 'charging dock', 'game case',

            # Laptop accessories
            'laptop bag', 'laptop case', 'laptop sleeve', 'laptop stand',
            'notebook bag', 'notebook case', 'notebook sleeve',
            'cooling pad', 'laptop cooler',

            # Storage accessories
            'usb drive', 'thumb drive', 'storage box', 'carrying case',

            # Thai keywords - CRITICAL FOR POWERBUY
            'เคส',  # case
            'ฟิล์ม',  # film/screen protector
            'ฟิล์มกันรอย',  # screen protector film
            'ฟิล์มกันแสง',  # anti-glare film
            'ฟิล์มกันสะท้อน',  # anti-reflecting film
            'ฟิล์มกันเลนส์',  # lens protector film
            'กระเป๋า',  # bag
            'กระเป๋าโน๊ตบุ๊ค',  # notebook/laptop bag
            'ที่ชาร์จ',  # charger
            'สายชาร์จ',  # charging cable
            'สาย',  # cable/wire
            'ที่วางโทรศัพท์',  # phone stand
            'แท่นชาร์จ',  # charging dock
            'ปากกา',  # pen/stylus
            'แบตสำรอง',  # power bank
            'พาวเวอร์แบงค์',  # power bank
            'ซิลิโคน',  # silicone
            'หนัง',  # leather
            'เมาส์',  # mouse
            'คีย์บอร์ด',  # keyboard
            'แผ่นรองเมาส์',  # mouse pad
            'หูฟัง',  # headphone/earphone (but not in brand/model context)
            'ลำโพง',  # speaker (but not in brand/model context)
            'ไมโครโฟน',  # microphone
            'ที่วาง',  # stand/holder
            'แท่น',  # dock/stand
            'กันรอย',  # scratch protection
            'กันกระแทก',  # shock protection
            'ป้องกัน',  # protection/protective
        ]

        # High-value keywords to KEEP (even if they contain Thai words like หูฟัง/ลำโพง)
        # These are actual products, not accessories
        self.high_value_override = [
            'headphone', 'headphones', 'headset', 'earphone', 'earphones', 'earbud', 'earbuds',
            'speaker', 'speakers', 'bluetooth speaker', 'wireless speaker',
            'gaming headset', 'gaming headphone',
            'studio', 'pro', 'wireless',
            'หูฟังเกมมิ่ง',  # gaming headphones
            'หูฟังไร้สาย',  # wireless headphones
            'ลำโพงบลูทูธ',  # bluetooth speaker
            'ลำโพงไร้สาย',  # wireless speaker
        ]

        self.min_discount_percent = 40

    def is_accessory(self, product_name, brand_name, product_url=''):
        """
        Enhanced accessory detection with Thai keyword support
        """
        combined_text = f"{product_name} {brand_name} {product_url}".lower()

        # First check if this is a high-value product that should be kept
        # (e.g., actual headphones vs headphone case)
        is_high_value = any(keyword.lower() in combined_text for keyword in self.high_value_override)

        # Check for accessory keywords
        for keyword in self.exclude_keywords:
            if keyword.lower() in combined_text:
                # Special handling for ambiguous keywords like หูฟัง (headphone)
                # If product contains หูฟัง but also contains high-value indicators, keep it
                if keyword in ['หูฟัง', 'ลำโพง'] and is_high_value:
                    continue
                return True

        return False


def create_session():
    session = requests.Session()
    retry_strategy = Retry(
        total=5,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def scrape_category(category, page, session, max_retries=3):
    """Scrape a single page - thread-safe"""
    url = f"https://www.powerbuy.co.th/th/category/{category}?page={page}"

    params = {
        'key': os.getenv("SCRAPFLY_API_KEY", "your-scrapfly-api-key"),
        'url': url,
        'render_js': 'true',
        'country': 'th',
        'asp': 'true',  # Anti-bot protection
        'retry': 'true',
    }

    for attempt in range(max_retries):
        try:
            response = session.get(
                url='https://api.scrapfly.io/scrape',
                params=params,
                timeout=180,
            )

            result = response.json()

            if not result.get('result', {}).get('success', False):
                error = result.get('result', {}).get('error', 'Unknown error')
                if attempt < max_retries - 1:
                    time.sleep(5 * (attempt + 1))
                    continue
                else:
                    return []

            html = result['result']['content']
            match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.+?)</script>', html, re.DOTALL)

            if not match:
                if attempt < max_retries - 1:
                    time.sleep(3)
                    continue
                else:
                    return []

            json_str = match.group(1)

            try:
                next_data = json.loads(json_str)
            except json.JSONDecodeError as e:
                # Try to recover partial products from truncated JSON
                try:
                    products_match = re.search(r'"products":\s*\[(.*)', json_str, re.DOTALL)
                    if products_match:
                        products_text = products_match.group(1)
                        complete_products = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', products_text[:e.pos])
                        if complete_products:
                            parsed_products = []
                            for prod_str in complete_products:
                                try:
                                    parsed_products.append(json.loads(prod_str))
                                except:
                                    continue
                            if parsed_products:
                                return parsed_products
                except Exception as recovery_error:
                    pass

                if attempt < max_retries - 1:
                    time.sleep(5)
                    continue
                else:
                    return []

            products = next_data['props']['pageProps']['productListData']['products']
            return products

        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            else:
                return []

    return []


def extract_discount_products(products, category_name, product_filter):
    """
    Extract and filter products using stockAvail field from listing data
    ✅ ENHANCED: Better accessory filtering with Thai keywords
    """
    discounted_products = []
    filtered_count = {
        'accessories': 0,
        'low_discount': 0,
        'out_of_stock': 0
    }

    def safe_float(value):
        try:
            return float(str(value).replace(',', ''))
        except (ValueError, AttributeError):
            return 0.0

    for product in products:
        discount_percent = product.get('discountPercent', 0)

        if discount_percent >= product_filter.min_discount_percent:
            product_name = product.get('name', '')
            brand_name = product.get('brand', '')
            sale_price = product.get('price', 0)
            slugname = product.get('slugname', '')
            product_url = f"https://www.powerbuy.co.th/th/product/{slugname}"

            # ✅ ENHANCED: Filter accessories with Thai keyword support
            if product_filter.is_accessory(product_name, brand_name, product_url):
                filtered_count['accessories'] += 1
                continue

            # Check stock using stockAvail field
            stock_avail = product.get('stockAvail', 0)

            if stock_avail == 0:
                filtered_count['out_of_stock'] += 1
                continue

            # Product is in stock and not an accessory, add to results
            product_info = {
                'site': 'PowerBuy.co.th',
                'name': product_name,
                'brand': brand_name,
                'category': category_name,
                'original_price': safe_float(product.get('discount', 0)),
                'sale_price': safe_float(sale_price),
                'discount_percent': float(discount_percent),
                'savings': safe_float(product.get('priceSaved', 0)),
                'url': product_url,
                'image': '',
                'sku': product.get('sku', ''),
                'stock_level': stock_avail,
                'in_stock': True,
                'scraped_at': datetime.now().isoformat()
            }

            discounted_products.append(product_info)
        else:
            filtered_count['low_discount'] += 1

    return discounted_products, filtered_count


def scrape_category_parallel(category, session, product_filter, max_workers=5):
    """
    Scrape a category using parallel processing
    Fast and efficient - no product page checks needed!
    """
    print(f"\n   {'─' * 60}")
    print(f"   📂 Category: {category}")
    print(f"   {'─' * 60}")

    all_products = []
    total_filtered = {'accessories': 0, 'low_discount': 0, 'out_of_stock': 0}

    print_lock = threading.Lock()

    page = 1
    consecutive_empty = 0
    max_consecutive_empty = 3

    while page <= 100:
        batch_size = min(max_workers, 100 - page + 1)
        page_batch = list(range(page, page + batch_size))

        # Scrape pages in parallel
        batch_results = {}
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_page = {
                executor.submit(scrape_category, category, p, session): p
                for p in page_batch
            }

            for future in as_completed(future_to_page):
                page_num = future_to_page[future]
                try:
                    products = future.result()
                    batch_results[page_num] = products
                except Exception as e:
                    with print_lock:
                        print(f"      ❌ Error on page {page_num}: {str(e)[:50]}")
                    batch_results[page_num] = []

        # Process results in order
        for p in sorted(batch_results.keys()):
            products = batch_results[p]

            if len(products) == 0:
                consecutive_empty += 1
                with print_lock:
                    print(f"      Page {p:3d}/100 - No products (empty {consecutive_empty}/{max_consecutive_empty})")

                if consecutive_empty >= max_consecutive_empty:
                    with print_lock:
                        print(f"      ⏹️  Stopping after {consecutive_empty} consecutive empty pages")
                    return all_products, total_filtered
            else:
                consecutive_empty = 0

                # Extract and filter products (using stockAvail field)
                discounted, filtered_count = extract_discount_products(products, category, product_filter)
                all_products.extend(discounted)

                total_filtered['accessories'] += filtered_count['accessories']
                total_filtered['low_discount'] += filtered_count['low_discount']
                total_filtered['out_of_stock'] += filtered_count['out_of_stock']

                with print_lock:
                    print(f"      Page {p:3d}/100 - Found: {len(discounted):2d} deals | "
                          f"Filtered: {filtered_count['accessories']:2d} accessories, "
                          f"{filtered_count['low_discount']:2d} low-discount, "
                          f"{filtered_count['out_of_stock']:2d} out-of-stock | "
                          f"Total: {len(all_products):4d} deals")

        page += batch_size
        time.sleep(0.5)  # Fast like version 1

    return all_products, total_filtered


# ============================================================================
# ENTRY POINT FOR MASTER SCRAPER
# ============================================================================
def scrape_powerbuy() -> List[Dict]:
    """
    Entry point for master scraper - ENHANCED ACCESSORY FILTERING
    - Uses stockAvail field from listing data
    - No extra API calls for stock checking
    - Enhanced Thai + English keyword filtering
    """
    print("🛍️  Scraping PowerBuy.co.th (ENHANCED FILTERING)")
    print("   Minimum discount: 40% | Filtering: Accessories + Out-of-Stock")
    print("   ✅ Enhanced: Thai + English accessory keywords")
    print("   Workers: 5 concurrent page requests")
    print("   Stock check: Using stockAvail field (no extra API calls!)")

    categories = ["phone-and-tablet", "tv-and-entertainment", "home-appliance",
                  "game", "computers-and-offices", "smart-tech-and-gadgets"]

    all_discounted_products = []
    product_filter = ProductFilter()
    session = create_session()

    total_filtered = {
        'accessories': 0,
        'low_discount': 0,
        'out_of_stock': 0
    }

    for cat_idx, cat in enumerate(categories, 1):
        category_products, category_filtered = scrape_category_parallel(
            cat, session, product_filter, max_workers=5
        )

        all_discounted_products.extend(category_products)
        total_filtered['accessories'] += category_filtered['accessories']
        total_filtered['low_discount'] += category_filtered['low_discount']
        total_filtered['out_of_stock'] += category_filtered['out_of_stock']

        print(f"\n   ✅ Finished {cat} - Running total: {len(all_discounted_products)} deals")

    print(f"\n   {'─' * 60}")
    print(f"   ✅ PowerBuy Complete!")
    print(f"   Total IN-STOCK deals found: {len(all_discounted_products)}")
    print(f"   Accessories filtered: {total_filtered['accessories']}")
    print(f"   Low-discount filtered: {total_filtered['low_discount']}")
    print(f"   Out-of-stock filtered: {total_filtered['out_of_stock']}")
    print(f"   {'─' * 60}")

    return all_discounted_products


# Standalone execution
if __name__ == '__main__':
    start_time = time.time()
    deals = scrape_powerbuy()
    elapsed = time.time() - start_time

    print(f"\n✅ Total IN-STOCK deals: {len(deals)}")
    print(f"⏱️  Time elapsed: {elapsed:.1f} seconds ({elapsed / 60:.1f} minutes)")
    if len(deals) > 0:
        print(f"📊 Speed: {len(deals) / elapsed:.1f} deals/second")
    print(f"\n🎉 All deals are IN STOCK and have 40%+ discount!")
    print(f"✅ Enhanced accessory filtering with Thai keywords!")
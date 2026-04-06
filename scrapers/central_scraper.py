#!/usr/bin/env python3
"""
Central.co.th Scraper - TARGETED CLASS VERSION
===============================================
✅ FIX: Targets specific class 'font-cpn!' for product names
✅ FIX: Targets 'font-bebas-neue!' for brand names
✅ FIX: Aggressive price text filtering (catches "save฿" patterns)
✅ FIX: Multiple fallback strategies if classes don't exist
✅ FIX: Validates names don't look like prices

Based on actual Central.co.th HTML structure analysis
"""

import requests
import json
import time
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
from urllib.parse import urlencode
from bs4 import BeautifulSoup
import re

# ============================================================================
# CONFIGURATION
# ============================================================================

import os
SCRAPEFLY_API_KEY = os.getenv("SCRAPFLY_API_KEY", "your-scrapfly-api-key")
SCRAPEFLY_ENDPOINT = 'https://api.scrapfly.io/scrape'

# Filters
MIN_DISCOUNT_PERCENT = 15
MIN_PRICE = 500
MAX_PAGES = 100

# Output
OUTPUT_DIR = 'central_deals'
DEBUG = True

# ============================================================================
# SMART FILTERING SYSTEM
# ============================================================================

# EXCLUDE these keywords (accessories and low-value items)
EXCLUDE_KEYWORDS = [
    # Phone/Tablet/Laptop accessories
    'case', 'cover', 'pouch', 'sleeve', 'skin',
    'screen protector', 'tempered glass', 'protector',
    'cable', 'charger', 'charging cable', 'usb cable',
    'adapter', 'plug', 'power adapter', 'wall charger',
    'earphone case', 'airpod case', 'earbud',
    'phone holder', 'phone stand', 'tablet stand',
    'stylus', 'stylus pen', 'apple pencil tip',
    'keyboard cover', 'mouse pad', 'laptop stand',
    'webcam cover', 'privacy screen',

    # Camera accessories
    'camera strap', 'lens cap', 'lens hood', 'lens filter',
    'camera bag', 'camera case', 'tripod', 'monopod',
    'memory card', 'sd card', 'cf card',
    'battery grip', 'remote shutter',

    # TV/Audio accessories
    'hdmi cable', 'av cable', 'antenna cable',
    'remote control', 'universal remote',
    'tv mount', 'wall mount', 'bracket',
    'speaker cable', 'audio cable', 'aux cable',

    # Gaming accessories
    'controller case', 'joy-con', 'joycon',
    'game card case', 'carrying case',

    # Watch accessories
    'watch band', 'watch strap', 'watch case',
    'screen protector watch',

    # Small electronics
    'usb hub', 'card reader', 'usb drive', 'flash drive',
    'power bank', 'portable charger',
    'bluetooth adapter', 'wifi adapter',
    'extension cord', 'power strip',

    # Consumables
    'ink cartridge', 'toner', 'ribbon',
    'battery aa', 'battery aaa', 'batteries',
    'paper', 'photo paper',

    # Appliance accessories
    'vacuum bag', 'dust bag', 'hepa filter',
    'coffee filter', 'water filter',
    'replacement blade', 'replacement brush',
    'dryer balls', 'washing machine cleaner',

    # Office/stationery
    'pen', 'pencil', 'marker', 'highlighter',
    'notebook', 'notepad', 'sticky note', 'memo pad',
    'eraser', 'ruler', 'scissors', 'stapler', 'staple',
    'tape', 'glue', 'paper clip', 'binder',
    'calculator', 'desk organizer', 'file folder',

    # Home decor
    'vase', 'picture frame', 'wall clock', 'alarm clock',
    'statue', 'figurine', 'collectible',
    'air freshener', 'candle', 'diffuser',
    'carpet', 'rug', 'doormat', 'curtain',
    'towel', 'bath mat', 'slippers',

    # Storage/organization
    'storage box', 'storage bin', 'container',
    'drawer organizer', 'closet organizer',
    'hanger', 'clothes rack', 'shoe rack',
    'laundry basket', 'hamper',

    # Travel/luggage
    'luggage', 'suitcase', 'trolley bag', 'backpack', 'กระเป๋า',
    'กระเป๋าเดินทาง', 'travel bag',

    # Low-value items
    'towel', 'cloth', 'cleaning', 'cleaner', 'wipe',
    'sticker', 'skin', 'decal', 'wrap',

    # Thai keywords
    'เคส', 'ที่ชาร์จ', 'ที่วางโทรศัพท์', 'แท่นชาร์จ',
]

# Categories to scrape
CATEGORIES = {
    'electronics': 'https://www.central.co.th/th/electronic-gadgets',
    'home-appliances': 'https://www.central.co.th/th/home-appliances',
    'kitchen': 'https://www.central.co.th/th/kitchen-dining',
}


# ============================================================================
# SCRAPER CLASS
# ============================================================================

class CentralScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = 155
        self.all_deals = []
        self.stats = {
            'total_products_checked': 0,
            'total_deals_found': 0,
            'categories_scraped': 0,
            'api_calls': 0,
            'parsing_failures': 0,
            'price_extraction_failures': 0,
            'name_extraction_failures': 0,
            'filtered_by_keywords': 0,
            'filtered_by_price': 0,
            'filtered_by_discount': 0,
            'errors': [],
            'discount_distribution': {
                '0-10%': 0,
                '10-20%': 0,
                '20-30%': 0,
                '30-40%': 0,
                '40-50%': 0,
                '50%+': 0
            }
        }
        Path(OUTPUT_DIR).mkdir(exist_ok=True)

    def is_price_text(self, text: str) -> bool:
        """
        Aggressive detection of price text patterns
        Returns True if text looks like price/discount info

        NOTE: This is used to SKIP price text when extracting product names.
        It does NOT reject the entire product - only prevents using price text as the name.
        Products are only rejected if NO valid non-price name can be found.
        """
        text_lower = text.lower().strip()

        # Pattern 1: Contains currency symbol
        if '฿' in text:
            return True

        # Pattern 2: Contains "save" with numbers
        if 'save' in text_lower and re.search(r'\d', text):
            return True

        # Pattern 3: Starts with numbers (like "3,990")
        if re.match(r'^[\d,]+', text):
            return True

        # Pattern 4: Percentage discount (like "-68%", "68%")
        if re.match(r'^-?\d+%', text):
            return True

        # Pattern 5: Price patterns like "1,290" or "3990"
        if re.match(r'^[\d,]+\.?\d*$', text.replace(' ', '')):
            return True

        # Pattern 6: Contains "discount", "off", "sale" with numbers
        price_keywords = ['discount', 'off', 'sale', 'ส่วนลด', 'ลด']
        for keyword in price_keywords:
            if keyword in text_lower and re.search(r'\d', text):
                return True

        return False

    def is_excluded_product(self, name: str, brand: str) -> bool:
        """Check if product should be excluded based on keywords"""
        text_to_check = f"{name} {brand}".lower()

        for keyword in EXCLUDE_KEYWORDS:
            if keyword in text_to_check:
                self.stats['filtered_by_keywords'] += 1
                if DEBUG:
                    print(f"     ✗ Excluded by keyword: '{keyword}' in '{name[:50]}'")
                return True

        return False

    def fetch_page(self, url: str) -> Optional[str]:
        """Fetch page via Scrapfly"""
        try:
            params = {
                'key': SCRAPEFLY_API_KEY,
                'url': url,
                'render_js': 'true',
                'asp': 'true',
                'country': 'th',
                'rendering_wait': 10000,
                'js_rendering_wait': 10000,
            }

            response = self.session.get(
                f"{SCRAPEFLY_ENDPOINT}?{urlencode(params)}",
                timeout=155
            )
            self.stats['api_calls'] += 1

            if response.status_code == 200:
                data = response.json()
                return data.get('result', {}).get('content')
            else:
                print(f"  ✗ HTTP {response.status_code}")
                return None

        except Exception as e:
            print(f"  ✗ Error: {e}")
            return None

    def parse_price(self, text: str) -> float:
        """Extract numeric price from text"""
        try:
            numbers = re.sub(r'[^\d.]', '', text)
            numbers = numbers.replace(',', '')
            return float(numbers) if numbers else 0.0
        except:
            return 0.0

    def find_all_price_elements(self, container) -> dict:
        """Find all potential price elements"""
        prices = {
            'sale_prices': [],
            'original_prices': [],
            'all_prices': []
        }

        # Bold prices (sale prices)
        bold_prices = container.find_all(['p', 'span', 'div'], class_=re.compile(r'font-\[700\]|font-bold'))
        for elem in bold_prices:
            text = elem.get_text(strip=True)
            if '฿' in text or any(c.isdigit() for c in text):
                price = self.parse_price(text)
                if price > 0:
                    prices['sale_prices'].append((price, text))

        # Strikethrough prices (original prices)
        strikethrough = container.find_all(['span', 'p', 'div'], class_=re.compile(r'line-through'))
        for elem in strikethrough:
            text = elem.get_text(strip=True)
            price = self.parse_price(text)
            if price > 0:
                prices['original_prices'].append((price, text))

        # All elements with ฿
        all_text_elems = container.find_all(['p', 'span', 'div'])
        for elem in all_text_elems:
            text = elem.get_text(strip=True)
            if '฿' in text and re.search(r'\d+', text):
                price = self.parse_price(text)
                if price > 0:
                    prices['all_prices'].append((price, text))

        return prices

    def _check_stock_status(self, container) -> bool:
        """Check if product is in stock from HTML"""
        try:
            stock_text = container.get_text(strip=True).lower()
            out_of_stock_keywords = ['out of stock', 'สินค้าหมด', 'sold out', 'หมดแล้ว', 'out-of-stock']
            return not any(keyword in stock_text for keyword in out_of_stock_keywords)
        except:
            return True

    def extract_product_name(self, container, url: str, product_index: int) -> Optional[str]:
        """
        Multi-strategy product name extraction with aggressive price filtering
        """
        name = None

        if DEBUG and product_index < 3:
            print(f"\n     🔍 DEBUG Product {product_index}:")
            print(f"        URL: {url[:60]}")

        # ===================================================================
        # STRATEGY 0: Look for Central.co.th specific class 'font-cpn!' (PRIORITY)
        # This is where product names are stored on Central.co.th
        # ===================================================================
        cpn_elem = container.find(['div', 'p', 'span'], class_=re.compile(r'font-cpn!'))
        if cpn_elem:
            text = cpn_elem.get_text(strip=True)
            if DEBUG and product_index < 3:
                print(f"        Found font-cpn! element ({len(text)} chars): '{text[:80]}'")

            if len(text) >= 10 and not self.is_price_text(text):
                name = text
                if DEBUG and product_index < 3:
                    print(f"        ✓ Found in font-cpn! class: '{name[:80]}'")
                return name

        # ===================================================================
        # STRATEGY 1: Look for title/aria-label attributes
        # ===================================================================
        name_link = container.find('a', href=url)
        if name_link:
            # Try title attribute
            title = name_link.get('title', '').strip()
            if title and len(title) >= 10 and not self.is_price_text(title):
                name = title
                if DEBUG and product_index < 3:
                    print(f"        ✓ Found in title attr: '{name[:80]}'")
                return name

            # Try aria-label
            aria_label = name_link.get('aria-label', '').strip()
            if aria_label and len(aria_label) >= 10 and not self.is_price_text(aria_label):
                name = aria_label
                if DEBUG and product_index < 3:
                    print(f"        ✓ Found in aria-label: '{name[:80]}'")
                return name

        # ===================================================================
        # STRATEGY 2: Look for heading elements (h1-h4)
        # ===================================================================
        for heading in container.find_all(['h1', 'h2', 'h3', 'h4']):
            text = heading.get_text(strip=True)
            if DEBUG and product_index < 3:
                print(f"        Heading ({len(text)} chars): '{text[:80]}'")

            if len(text) >= 10 and not self.is_price_text(text):
                name = text
                if DEBUG and product_index < 3:
                    print(f"        ✓ Found in heading: '{name[:80]}'")
                return name

        # ===================================================================
        # STRATEGY 3: Look for largest non-price text in link
        # ===================================================================
        if name_link:
            valid_texts = []
            for elem in name_link.find_all(['p', 'span', 'div']):
                text = elem.get_text(strip=True)

                if DEBUG and product_index < 3:
                    is_price = self.is_price_text(text)
                    status = "SKIPPED (price text)" if is_price else "candidate"
                    print(f"        Text ({len(text)} chars, {status}): '{text[:80]}'")

                # Strict filtering
                if len(text) >= 10 and not self.is_price_text(text):
                    valid_texts.append(text)
                    if DEBUG and product_index < 3:
                        print(f"        ✓ Valid candidate: '{text[:80]}'")

            # Pick longest valid text
            if valid_texts:
                name = max(valid_texts, key=len)
                if DEBUG and product_index < 3:
                    print(f"        ✓ Selected (longest valid): '{name[:80]}'")
                    print(f"        → Product KEPT with real name (price text was skipped)")
                return name

        # ===================================================================
        # STRATEGY 4: Search entire container for ANY valid text
        # ===================================================================
        all_texts = []
        for elem in container.find_all(['h1', 'h2', 'h3', 'h4', 'p', 'span', 'div', 'a']):
            text = elem.get_text(strip=True)
            if len(text) >= 10 and not self.is_price_text(text):
                all_texts.append(text)

        if all_texts:
            # Remove duplicates and pick longest
            unique_texts = list(set(all_texts))
            name = max(unique_texts, key=len)
            if DEBUG and product_index < 3:
                print(f"        ✓ Found in container search: '{name[:80]}'")
            return name

        # ===================================================================
        # FAILED - No valid name found
        # ===================================================================
        if DEBUG and product_index < 3:
            print(f"        ✗ No valid product name found after all strategies")

        return None

    def parse_product(self, container, url: str, product_index: int) -> Optional[Dict]:
        """Parse product with ANTI-PRICE-TEXT extraction"""
        try:
            # Extract product name
            name = self.extract_product_name(container, url, product_index)

            if not name:
                self.stats['name_extraction_failures'] += 1
                return None

            # Final validation - ensure name doesn't look like price text
            if self.is_price_text(name):
                if DEBUG and product_index < 3:
                    print(f"     ✗ Final validation failed - looks like price: '{name[:50]}'")
                self.stats['name_extraction_failures'] += 1
                return None

            # Get brand
            brand = 'Unknown'
            # Brand is in font-bebas-neue! class on Central.co.th
            brand_elem = container.find('a', class_=re.compile(r'font-bebas-neue!'))
            if not brand_elem:
                # Fallback to generic bebas class
                brand_elem = container.find('a', class_=re.compile(r'font-bebas-neue|bebas'))
            if not brand_elem:
                # Try brand class
                brand_elem = container.find(['p', 'span', 'div'], class_=re.compile(r'brand'))
            if brand_elem:
                brand = brand_elem.get_text(strip=True)

            # Find prices
            price_data = self.find_all_price_elements(container)

            if DEBUG and product_index < 3:
                print(f"     Name: {name[:80]}")
                print(f"     Brand: {brand}")

            # Extract sale and original prices
            sale_price = 0
            original_price = 0

            if price_data['sale_prices']:
                sale_price = min([p[0] for p in price_data['sale_prices']])

            if price_data['original_prices']:
                original_price = max([p[0] for p in price_data['original_prices']])

            if not sale_price and not original_price and len(price_data['all_prices']) >= 2:
                all_prices = sorted([p[0] for p in price_data['all_prices']])
                sale_price = all_prices[0]
                original_price = all_prices[-1]

            # Validate prices
            if not all([sale_price > 0, original_price > 0, original_price > sale_price]):
                self.stats['price_extraction_failures'] += 1
                return None

            discount_pct = ((original_price - sale_price) / original_price) * 100

            # Track discount distribution
            if discount_pct < 10:
                self.stats['discount_distribution']['0-10%'] += 1
            elif discount_pct < 20:
                self.stats['discount_distribution']['10-20%'] += 1
            elif discount_pct < 30:
                self.stats['discount_distribution']['20-30%'] += 1
            elif discount_pct < 40:
                self.stats['discount_distribution']['30-40%'] += 1
            elif discount_pct < 50:
                self.stats['discount_distribution']['40-50%'] += 1
            else:
                self.stats['discount_distribution']['50%+'] += 1

            # Filter by keywords
            if self.is_excluded_product(name, brand):
                return None

            # Filter by price
            if sale_price < MIN_PRICE:
                self.stats['filtered_by_price'] += 1
                if DEBUG and product_index < 3:
                    print(f"     ✗ Price too low: ฿{sale_price} < ฿{MIN_PRICE}")
                return None

            # Filter by discount
            if discount_pct < MIN_DISCOUNT_PERCENT:
                self.stats['filtered_by_discount'] += 1
                if DEBUG and product_index < 3:
                    print(f"     ✗ Discount too low: {discount_pct:.1f}% < {MIN_DISCOUNT_PERCENT}%")
                return None

            # Get image
            image = ''
            img = container.find('img')
            if img:
                image = img.get('src', '') or img.get('data-src', '') or img.get('srcset', '').split(',')[0].split()[0]
                if image and not image.startswith('http'):
                    image = f"https://www.central.co.th{image}"

            if DEBUG and product_index < 3:
                print(f"     ✓ DEAL FOUND: {discount_pct:.1f}% off, ฿{sale_price:,.0f}")

            return {
                'site': 'Central.co.th',
                'name': name,
                'brand': brand,
                'category': '',
                'original_price': round(original_price, 2),
                'sale_price': round(sale_price, 2),
                'discount_percent': round(discount_pct, 1),
                'savings': round(original_price - sale_price, 2),
                'url': f"https://www.central.co.th{url}",
                'image': image,
                'in_stock': self._check_stock_status(container),
                'scraped_at': datetime.now().isoformat()
            }

        except Exception as e:
            self.stats['parsing_failures'] += 1
            if DEBUG:
                print(f"     ✗ Parse error: {e}")
            return None

    def find_products(self, html: str) -> List[Dict]:
        """Find all products in HTML"""
        products = []
        soup = BeautifulSoup(html, 'html.parser')

        product_links = soup.find_all('a', href=re.compile(r'/th/.+-mkp\d+$'))
        print(f"  🔍 Found {len(product_links)} product links")

        seen_urls = {}
        for link in product_links:
            url = link.get('href', '')
            if url and url not in seen_urls:
                seen_urls[url] = link

        print(f"  📦 Unique products: {len(seen_urls)}")

        for idx, (url, link) in enumerate(seen_urls.items()):
            try:
                container = link.find_parent('div')

                for level in range(10):
                    if not container:
                        break

                    has_any_price = (
                            container.find(['p', 'span'], string=re.compile(r'฿')) or
                            container.find(['p', 'span'], class_=re.compile(r'font-\[700\]')) or
                            container.find(['p', 'span'], class_='line-through')
                    )

                    if has_any_price:
                        product = self.parse_product(container, url, idx)
                        if product:
                            products.append(product)
                            self.stats['total_products_checked'] += 1
                        break

                    container = container.find_parent('div')
            except:
                continue

        return products

    def scrape_category(self, name: str, url: str, idx: int, total: int) -> List[Dict]:
        """Scrape category with progress tracking"""
        deals = []

        print(f"\n   {'=' * 60}")
        print(f"   📦 Category [{idx}/{total}]: {name.upper()}")
        print(f"   {'=' * 60}")

        consecutive_empty = 0
        max_consecutive_empty = 5

        for page in range(1, MAX_PAGES + 1):
            page_url = f"{url}?page={page}#productlist" if page > 1 else url
            html = self.fetch_page(page_url)

            if not html:
                print(f"      Page {page:3d}/{MAX_PAGES} - ✗ Failed to fetch")
                consecutive_empty += 1
                if consecutive_empty >= max_consecutive_empty:
                    break
                continue

            products = self.find_products(html)

            if not products:
                print(
                    f"      Page {page:3d}/{MAX_PAGES} - Found: {len(products):2d} deals | Total: {len(deals):4d} deals")
                consecutive_empty += 1
                if consecutive_empty >= max_consecutive_empty:
                    print(f"      ⏹️  Stopping after {max_consecutive_empty} empty pages")
                    break
            else:
                print(
                    f"      Page {page:3d}/{MAX_PAGES} - Found: {len(products):2d} deals | Total: {len(deals):4d} deals")
                consecutive_empty = 0
                deals.extend(products)

            time.sleep(2)

        self.stats['total_deals_found'] += len(deals)
        self.stats['categories_scraped'] += 1

        print(f"\n   ✅ Finished {name} - Total: {len(deals)} deals")
        return deals

    def save_results(self):
        """Save results"""
        print(f"\n{'=' * 60}")
        print(f"📊 DISCOUNT DISTRIBUTION:")
        print(f"{'=' * 60}")
        for range_name, count in self.stats['discount_distribution'].items():
            if count > 0:
                print(f"   {range_name:10} : {count:4} products")

        print(f"\n📊 FILTERING STATS:")
        print(f"   Filtered by keywords: {self.stats['filtered_by_keywords']}")
        print(f"   Filtered by price: {self.stats['filtered_by_price']}")
        print(f"   Filtered by discount: {self.stats['filtered_by_discount']}")
        print(f"   Name extraction failures: {self.stats['name_extraction_failures']}")
        print(f"   Price extraction failures: {self.stats['price_extraction_failures']}")

        if not self.all_deals:
            print(f"\n⚠️  NO DEALS FOUND")
            print(f"💡 Try: Lower MIN_DISCOUNT_PERCENT or MIN_PRICE")
            return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        sorted_deals = sorted(self.all_deals, key=lambda x: x['discount_percent'], reverse=True)

        output = {
            'metadata': {
                'scraped_at': datetime.now().isoformat(),
                'total_deals': len(sorted_deals),
                'min_discount': MIN_DISCOUNT_PERCENT,
                'min_price': MIN_PRICE,
                'stats': self.stats
            },
            'top_deals': sorted_deals[:20],
            'all_deals': sorted_deals
        }

        filename = f"{OUTPUT_DIR}/deals_{timestamp}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"\n{'=' * 60}")
        print(f"✅ SAVED: {filename}")
        print(f"🎯 Total deals: {len(sorted_deals)}")
        print(f"{'=' * 60}")

        print(f"\n🏆 TOP 5 DEALS:")
        for i, deal in enumerate(sorted_deals[:5], 1):
            print(f"\n{i}. {deal['name'][:80]}")
            print(f"   {deal['brand']}")
            print(f"   ฿{deal['sale_price']:,.0f} (was ฿{deal['original_price']:,.0f})")
            print(f"   {deal['discount_percent']}% off - Save ฿{deal['savings']:,.0f}")

    def run(self):
        """Run scraper with progress tracking"""
        print(f"\n{'=' * 60}")
        print("🛍️  CENTRAL.CO.TH - TARGETED CLASS VERSION")
        print(f"{'=' * 60}")
        print(f"⚙️  Config:")
        print(f"   Min discount: {MIN_DISCOUNT_PERCENT}%")
        print(f"   Min price: ฿{MIN_PRICE:,}")
        print(f"   Max pages: {MAX_PAGES}")
        print(f"   Debug: Shows first 3 products per page")
        print(f"   Strategy: Targets font-cpn! class for names")

        start = time.time()

        total_cats = len(CATEGORIES)
        for idx, (name, url) in enumerate(CATEGORIES.items(), 1):
            deals = self.scrape_category(name, url, idx, total_cats)
            for deal in deals:
                deal['category'] = name
            self.all_deals.extend(deals)

            print(f"\n   📊 Running total: {len(self.all_deals):,} deals")

        self.save_results()

        print(f"\n⏱️  Completed in {time.time() - start:.1f}s\n")


if __name__ == '__main__':
    scraper = CentralScraper()
    scraper.run()
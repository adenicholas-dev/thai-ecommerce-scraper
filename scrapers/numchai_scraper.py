#!/usr/bin/env python3
"""
Numchai.com Scraper - ADAPTED FOR MASTER SCRAPER
WITH PROGRESS TRACKING
=================================================
"""

import requests
import json
import time
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
from bs4 import BeautifulSoup
import re

# Configuration
MIN_DISCOUNT_PERCENT = 15
MIN_PRICE = 500
MAX_PAGES = 50
OUTPUT_DIR = 'numchai_deals'
DEBUG = False

# Categories
CATEGORIES = {
    'home-appliances': 61,
    'electronics': 71,
    'TV-Entertainment': 70,
    'Air-condition': 66,
    'kitchen-appliances': 72,
    'small-appliance': 67,
}

# Exclude accessories
EXCLUDE_KEYWORDS = [
    'case', 'cover', 'pouch', 'sleeve',
    'screen protector', 'tempered glass',
    'cable', 'charger', 'adapter', 'plug',
    'holder', 'stand', 'mount',
    'strap', 'band', 'stylus',
    'battery', 'batteries',
    'memory card', 'sd card',
    'remote control',
    'accessory', 'accessories',
]


class NumchaiScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        })

        self.all_deals = []
        self.stats = {
            'total_products_checked': 0,
            'total_deals_found': 0,
            'products_with_discount': 0,
            'products_no_discount': 0,
            'filtered_by_keywords': 0,
            'filtered_by_price': 0,
            'filtered_by_discount': 0,
        }

    def fetch_page(self, category_id: int, page: int = 1) -> Optional[str]:
        try:
            if page == 1:
                url = f'https://numchai.com/index.php?route=product/category&path={category_id}'
            else:
                url = f'https://numchai.com/index.php?route=product/category&path={category_id}&page={page}'

            response = self.session.get(url, timeout=30)
            if response.status_code == 200:
                return response.text
            return None
        except:
            return None

    def parse_price(self, text: str) -> float:
        try:
            numbers = re.sub(r'[^\d.]', '', text.strip())
            return float(numbers) if numbers else 0.0
        except:
            return 0.0

    def is_excluded_product(self, name: str) -> bool:
        name_lower = name.lower()
        for keyword in EXCLUDE_KEYWORDS:
            if keyword in name_lower:
                self.stats['filtered_by_keywords'] += 1
                return True
        return False

    def parse_product(self, product_elem) -> Optional[Dict]:
        try:
            self.stats['total_products_checked'] += 1

            name_elem = product_elem.find('h4', class_='name')
            if not name_elem:
                return None

            name_link = name_elem.find('a')
            if not name_link:
                return None

            brand = ''
            brand_elem = name_link.find('strong')
            if brand_elem:
                brand = brand_elem.get_text(strip=True)
                full_text = name_link.get_text(strip=True)
                name = full_text.replace(brand, '').strip()
            else:
                name = name_link.get_text(strip=True)

            if not name or len(name) < 3:
                return None

            url = name_link.get('href', '')

            price_container = product_elem.find('p', class_='price')
            if not price_container:
                return None

            price_new_elem = price_container.find('span', class_='price-new')
            price_old_elem = price_container.find('span', class_='price-old')

            if price_new_elem and price_old_elem:
                sale_price = self.parse_price(price_new_elem.get_text())
                original_price = self.parse_price(price_old_elem.get_text())
                self.stats['products_with_discount'] += 1
            else:
                self.stats['products_no_discount'] += 1
                return None

            if not all([sale_price > 0, original_price > 0, original_price > sale_price]):
                return None

            discount_pct = ((original_price - sale_price) / original_price) * 100

            if self.is_excluded_product(name):
                return None

            if sale_price < MIN_PRICE:
                self.stats['filtered_by_price'] += 1
                return None

            if discount_pct < MIN_DISCOUNT_PERCENT:
                self.stats['filtered_by_discount'] += 1
                return None

            image = ''
            img_elem = product_elem.find('div', class_='image')
            if img_elem:
                img = img_elem.find('img')
                if img:
                    image = img.get('src', '')
                    if image and not image.startswith('http'):
                        image = f"https://numchai.com/{image.lstrip('/')}"

            # ✅ FIX: Check stock status
            stock_div = product_elem.find('div', class_='stock')
            in_stock = True
            if stock_div:
                stock_text = stock_div.get_text(strip=True).lower()
                if 'out of stock' in stock_text or 'สินค้าหมด' in stock_text:
                    in_stock = False

            # Skip if out of stock
            if not in_stock:
                return None

            return {
                'site': 'Numchai.com',
                'name': name,
                'brand': brand,
                'original_price': round(original_price, 2),
                'sale_price': round(sale_price, 2),
                'discount_percent': round(discount_pct, 1),
                'savings': round(original_price - sale_price, 2),
                'url': url,
                'image': image,
                'in_stock': in_stock,  # ✅ FIX: Added
                'category': '',
                'scraped_at': datetime.now().isoformat()
            }

        except:
            return None

    def scrape_category(self, name: str, category_id: int, idx: int, total: int) -> List[Dict]:
        """Scrape category with progress tracking"""
        print(f"\n{'═' * 70}")
        print(f"📦 CATEGORY [{idx}/{total}]: {name.upper()}")
        print(f"{'═' * 70}\n")

        deals = []
        consecutive_empty = 0

        for page in range(1, MAX_PAGES + 1):
            html = self.fetch_page(category_id, page)
            if not html:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    print(f"      ⏹️  Stopping after {consecutive_empty} empty pages")
                    break
                continue

            soup = BeautifulSoup(html, 'html.parser')
            product_elements = soup.find_all('div', class_='product-layout')

            if not product_elements:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    print(f"      ⏹️  Stopping after {consecutive_empty} empty pages")
                    break
                continue

            page_deals = []
            for elem in product_elements:
                product = self.parse_product(elem)
                if product:
                    product['category'] = name
                    page_deals.append(product)

            deals.extend(page_deals)

            # Show progress - matching other scrapers format
            print(f"      Page {page:3d} - Found: {len(page_deals):3d} deals | Total: {len(deals):4d} deals")

            if page_deals:
                consecutive_empty = 0
            else:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    print(f"      ⏹️  Stopping after {consecutive_empty} empty pages")
                    break

            time.sleep(2)

        print(f"\n   ✅ Category complete: {len(deals)} deals")
        return deals

    def run(self):
        print(f"\n{'=' * 70}")
        print("🛒 NUMCHAI.COM SCRAPER - HIGH VALUE DEALS")
        print(f"{'=' * 70}")
        print(f"   Min discount: {MIN_DISCOUNT_PERCENT}%")
        print(f"   Min price: ฿{MIN_PRICE:,}")
        print(f"   Max pages per category: {MAX_PAGES}")
        print(f"   Categories: {len(CATEGORIES)}")
        print(f"{'=' * 70}\n")

        total_cats = len(CATEGORIES)
        for idx, (name, category_id) in enumerate(CATEGORIES.items(), 1):
            deals = self.scrape_category(name, category_id, idx, total_cats)
            self.all_deals.extend(deals)

            # Show running total
            print(f"\n   📊 Running total: {len(self.all_deals):,} deals\n")

        print(f"\n{'=' * 70}")
        print("✅ SCRAPING COMPLETE")
        print(f"{'=' * 70}")
        print(f"   Total deals found: {len(self.all_deals):,}")
        print(f"{'=' * 70}\n")

        return self.all_deals


# ============================================================================
# ENTRY POINT FOR MASTER SCRAPER
# ============================================================================
def scrape_numchai() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from Numchai.com
    """
    scraper = NumchaiScraper()
    return scraper.run()


# Standalone execution
if __name__ == '__main__':
    deals = scrape_numchai()

    if deals:
        print("\n🏆 TOP 10 DEALS:")
        print("=" * 70)
        sorted_deals = sorted(deals, key=lambda x: x['discount_percent'], reverse=True)[:10]
        for i, deal in enumerate(sorted_deals, 1):
            print(f"\n{i}. {deal['name'][:60]}")
            print(f"   {deal['brand']}")
            print(f"   {deal['discount_percent']:.1f}% off | {deal['category']}")
            print(f"   ฿{deal['sale_price']:,.0f} (was ฿{deal['original_price']:,.0f})")
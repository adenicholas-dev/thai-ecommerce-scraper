#!/usr/bin/env python3
"""
HomePro.co.th Scraper - High-Value Electronics with Discounts
Version with HARDCODED subcategories and PROGRESS TRACKING
✅ ADDED: Stock status checking and filtering
"""

import requests
from bs4 import BeautifulSoup
import json
import time
from datetime import datetime
from typing import List, Dict, Optional
import re
from urllib.parse import urljoin


class HomeProScraper:
    def __init__(self):
        """Initialize HomePro scraper"""
        self.base_url = "https://www.homepro.co.th"
        self.products = []
        self.min_discount = 5  # Minimum discount percentage
        self.min_price = 500  # ✅ FIXED

        # Request headers - SIMPLE headers that work!
        self.headers = {
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36'
        }

        # HARDCODED subcategories - COMPREHENSIVE LIST
        # Format: {'name': 'Category Name', 'url': 'full URL'}
        self.subcategories = [
            # Mobile IT & Gadgets (MIG)
            {'name': 'Computer & Laptop', 'url': 'https://www.homepro.co.th/c/MIG01'},
            {'name': 'Mobile & Tablets Accessories', 'url': 'https://www.homepro.co.th/c/MIG02'},
            {'name': 'Printer & Accessories', 'url': 'https://www.homepro.co.th/c/MIG03'},
            {'name': 'Camera & Accessories', 'url': 'https://www.homepro.co.th/c/MIG04'},
            {'name': 'Smart Watch & Wearable', 'url': 'https://www.homepro.co.th/c/MIG05'},
            {'name': 'MIG06', 'url': 'https://www.homepro.co.th/c/MIG06'},
            {'name': 'MIG07', 'url': 'https://www.homepro.co.th/c/MIG07'},
            {'name': 'MIG08', 'url': 'https://www.homepro.co.th/c/MIG08'},
            {'name': 'MIG09', 'url': 'https://www.homepro.co.th/c/MIG09'},
            {'name': 'MIG10', 'url': 'https://www.homepro.co.th/c/MIG10'},

            # TV & Audio (TVA)
            {'name': 'Television', 'url': 'https://www.homepro.co.th/c/TVA01'},
            {'name': 'Audio & Hi-Fi', 'url': 'https://www.homepro.co.th/c/TVA02'},
            {'name': 'TVA03', 'url': 'https://www.homepro.co.th/c/TVA03'},
            {'name': 'TVA04', 'url': 'https://www.homepro.co.th/c/TVA04'},
            {'name': 'TVA05', 'url': 'https://www.homepro.co.th/c/TVA05'},
            {'name': 'TVA06', 'url': 'https://www.homepro.co.th/c/TVA06'},
            {'name': 'TVA07', 'url': 'https://www.homepro.co.th/c/TVA07'},
            {'name': 'TVA08', 'url': 'https://www.homepro.co.th/c/TVA08'},
            {'name': 'TVA09', 'url': 'https://www.homepro.co.th/c/TVA09'},
            {'name': 'TVA10', 'url': 'https://www.homepro.co.th/c/TVA10'},

            # Appliances (APP)
            {'name': 'Refrigerator', 'url': 'https://www.homepro.co.th/c/APP01'},
            {'name': 'Washing Machine', 'url': 'https://www.homepro.co.th/c/APP02'},
            {'name': 'Dryer', 'url': 'https://www.homepro.co.th/c/APP03'},
            {'name': 'Air Conditioner', 'url': 'https://www.homepro.co.th/c/APP04'},
            {'name': 'APP05', 'url': 'https://www.homepro.co.th/c/APP05'},
            {'name': 'APP06', 'url': 'https://www.homepro.co.th/c/APP06'},
            {'name': 'APP07', 'url': 'https://www.homepro.co.th/c/APP07'},
            {'name': 'APP08', 'url': 'https://www.homepro.co.th/c/APP08'},
            {'name': 'APP09', 'url': 'https://www.homepro.co.th/c/APP09'},
            {'name': 'APP10', 'url': 'https://www.homepro.co.th/c/APP10'},

            # Small Appliances (SMA)
            {'name': 'Vacuum Cleaner', 'url': 'https://www.homepro.co.th/c/SMA01'},
            {'name': 'Fan', 'url': 'https://www.homepro.co.th/c/SMA02'},
            {'name': 'Water Heater', 'url': 'https://www.homepro.co.th/c/SMA03'},
            {'name': 'SMA04', 'url': 'https://www.homepro.co.th/c/SMA04'},
            {'name': 'SMA05', 'url': 'https://www.homepro.co.th/c/SMA05'},
            {'name': 'SMA06', 'url': 'https://www.homepro.co.th/c/SMA06'},
            {'name': 'SMA07', 'url': 'https://www.homepro.co.th/c/SMA07'},
            {'name': 'SMA08', 'url': 'https://www.homepro.co.th/c/SMA08'},
            {'name': 'SMA09', 'url': 'https://www.homepro.co.th/c/SMA09'},
            {'name': 'SMA10', 'url': 'https://www.homepro.co.th/c/SMA10'},

            # Kitchen (KIT)
            {'name': 'Cooking Appliances', 'url': 'https://www.homepro.co.th/c/KIT01'},
            {'name': 'Food Preparation', 'url': 'https://www.homepro.co.th/c/KIT02'},
            {'name': 'KIT03', 'url': 'https://www.homepro.co.th/c/KIT03'},
            {'name': 'KIT04', 'url': 'https://www.homepro.co.th/c/KIT04'},
            {'name': 'KIT05', 'url': 'https://www.homepro.co.th/c/KIT05'},
            {'name': 'KIT06', 'url': 'https://www.homepro.co.th/c/KIT06'},
            {'name': 'KIT07', 'url': 'https://www.homepro.co.th/c/KIT07'},
            {'name': 'KIT08', 'url': 'https://www.homepro.co.th/c/KIT08'},
            {'name': 'KIT09', 'url': 'https://www.homepro.co.th/c/KIT09'},
            {'name': 'KIT10', 'url': 'https://www.homepro.co.th/c/KIT10'},

            # Air Treatment & Massager (ATM)
            {'name': 'Air Purifier', 'url': 'https://www.homepro.co.th/c/ATM01'},
            {'name': 'Humidifier', 'url': 'https://www.homepro.co.th/c/ATM02'},
            {'name': 'ATM03', 'url': 'https://www.homepro.co.th/c/ATM03'},
            {'name': 'ATM04', 'url': 'https://www.homepro.co.th/c/ATM04'},
            {'name': 'ATM05', 'url': 'https://www.homepro.co.th/c/ATM05'},
            {'name': 'ATM06', 'url': 'https://www.homepro.co.th/c/ATM06'},
            {'name': 'ATM07', 'url': 'https://www.homepro.co.th/c/ATM07'},
            {'name': 'ATM08', 'url': 'https://www.homepro.co.th/c/ATM08'},
            {'name': 'ATM09', 'url': 'https://www.homepro.co.th/c/ATM09'},
            {'name': 'ATM10', 'url': 'https://www.homepro.co.th/c/ATM10'},

            # Tools (TOO)
            {'name': 'Power Tools', 'url': 'https://www.homepro.co.th/c/TOO01'},
            {'name': 'Hand Tools', 'url': 'https://www.homepro.co.th/c/TOO02'},
            {'name': 'TOO03', 'url': 'https://www.homepro.co.th/c/TOO03'},
            {'name': 'TOO04', 'url': 'https://www.homepro.co.th/c/TOO04'},
            {'name': 'TOO05', 'url': 'https://www.homepro.co.th/c/TOO05'},
            {'name': 'TOO06', 'url': 'https://www.homepro.co.th/c/TOO06'},
            {'name': 'TOO07', 'url': 'https://www.homepro.co.th/c/TOO07'},
            {'name': 'TOO08', 'url': 'https://www.homepro.co.th/c/TOO08'},
            {'name': 'TOO09', 'url': 'https://www.homepro.co.th/c/TOO09'},
            {'name': 'TOO10', 'url': 'https://www.homepro.co.th/c/TOO10'},
        ]

        # Electronics keywords (INCLUDE)
        self.include_keywords = [
            'iphone', 'samsung galaxy', 'galaxy s', 'galaxy z', 'xiaomi', 'oppo', 'vivo', 'realme',
            'smartphone', 'phone', 'mobile', 'cell phone', 'unlocked', 'android',
            'htc', 'motorola', 'moto g', 'sony xperia', 'nokia', 'oneplus', 'pixel',
            'huawei', 'honor', 'asus', 'lg', 'lenovo',
            'ulefone', 'doogee', 'oukitel', 'umidigi', 'agm', 'rugged phone',
            'flip phone', 'senior phone', 'basic phone',
            'dual sim', '5g phone', '4g phone', 'gsm',
            'tablet', 'ipad', 'kindle', 'e-reader',
            'laptop', 'notebook', 'macbook', 'chromebook', 'computer', 'pc',
            'smartwatch', 'watch', 'fitness tracker', 'wearable',
            'headphones', 'earbuds', 'airpods', 'speaker', 'soundbar',
            'camera', 'gopro', 'drone', 'projector',
            'tv', 'television', 'monitor', 'display', 'smart tv',
            'console', 'playstation', 'ps5', 'xbox', 'nintendo', 'gaming',
            'router', 'modem', 'wifi', 'network',
            'vacuum', 'robot vacuum', 'air purifier', 'humidifier',
            'blender', 'mixer', 'coffee maker', 'toaster', 'microwave',
            'kettle', 'pressure cooker', 'air fryer', 'food processor',
            'refrigerator', 'fridge', 'freezer', 'washing machine', 'dryer',
            'dishwasher', 'oven', 'stove', 'cooktop', 'hood',
        ]

        # Accessories keywords (EXCLUDE) - AGGRESSIVE FILTERING
        self.exclude_keywords = [
            # Phone/Tablet Accessories
            'case', 'cover', 'shell', 'bumper', 'holder', 'mount', 'stand',
            'cable', 'charger', 'adapter', 'cord', 'wire', 'usb',
            'screen protector', 'tempered glass', 'film', 'protector',
            'stylus', 'pen', 'pencil',
            'card holder', 'wallet', 'pouch', 'sleeve', 'bag',
            'strap', 'band', 'wrist', 'clip', 'hook',
            'battery back cover', 'power bank', 'powerbank', 'portable charger',
            'memory card', 'sd card', 'flash drive',
            'replacement part', 'spare part', 'back cover', 'housing',
            'lcd frame', 'bezel', 'flex cable', 'sensor', 'speaker earpiece',
            'front camera module', 'rear camera', 'fingerprint', 'button',
            'sim tray', 'charging port', 'headphone jack',
            'kickstand', 'ring', 'grip', 'popsocket',
            'cleaning', 'cleaner', 'wipe', 'cloth',
            'sticker', 'skin', 'decal', 'wrap',
            'bundle accessory', 'mount pro', 'armor mount',

            # Watch/Wearable Accessories
            'watch band', 'watch strap', 'watch case', 'watch cover',
            'watch charger', 'watch stand', 'watch holder',

            # Camera Accessories
            'lens', 'tripod', 'camera bag', 'camera case', 'camera strap',
            'sd card', 'memory card', 'camera battery', 'battery grip',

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
            'hdmi cable', 'charging dock', 'controller grip',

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
            'ball', 'blocks', 'cards', 'game',
        ]

    def is_high_value_electronics(self, title: str, brand: str, price: float) -> bool:
        """Check if product is high-value electronics (not accessories)"""
        combined_text = f"{title} {brand}".lower()

        # Check if product contains excluded keywords (accessories)
        for exclude in self.exclude_keywords:
            if exclude.lower() in combined_text:
                return False

        # Check if product contains included keywords (electronics)
        for include in self.include_keywords:
            if include.lower() in combined_text:
                return True

        # If expensive, likely electronics
        if price >= 5000:
            return True

        return False

    def extract_price(self, price_text: str) -> float:
        """Extract numeric price from text"""
        try:
            if not price_text:
                return 0
            # Remove all non-numeric characters except decimal point
            price_clean = re.sub(r'[^\d.]', '', str(price_text).strip())
            return float(price_clean) if price_clean else 0
        except:
            return 0

    def calculate_discount(self, original_price: float, sale_price: float) -> float:
        """Calculate discount percentage"""
        if original_price > sale_price and original_price > 0:
            return round(((original_price - sale_price) / original_price) * 100, 2)
        return 0

    def categorize_discount(self, discount: float) -> str:
        """Categorize product by discount tier"""
        if discount >= 70:
            return "🔥 Critical Deal (70%+)"
        elif discount >= 50:
            return "⭐ Excellent (50-69%)"
        elif discount >= 30:
            return "✨ Great (30-49%)"
        elif discount >= 20:
            return "👍 Good (20-29%)"
        elif discount >= 10:
            return "💰 Fair (10-19%)"
        elif discount > 0:
            return "📌 Small (1-9%)"
        else:
            return "💵 No Discount"

    def get_total_pages(self, soup: BeautifulSoup) -> int:
        """Determine total number of pages for a category"""
        try:
            # Look for pagination elements
            pagination = soup.find('div', class_='pagination') or soup.find('ul', class_='pagination')

            if pagination:
                # Find all page links
                page_links = pagination.find_all('a', href=True)
                max_page = 1

                for link in page_links:
                    href = link.get('href', '')
                    # Extract page number from URL
                    match = re.search(r'page=(\d+)', href)
                    if match:
                        page_num = int(match.group(1))
                        max_page = max(max_page, page_num)

                # Also check text content for page numbers
                page_texts = pagination.find_all(string=re.compile(r'^\d+$'))
                for text in page_texts:
                    try:
                        page_num = int(str(text).strip())
                        max_page = max(max_page, page_num)
                    except:
                        pass

                return max_page

            # Alternative: look for "showing X of Y products" text
            showing_text = soup.find(string=re.compile(r'showing.*of.*products', re.IGNORECASE))
            if showing_text:
                match = re.search(r'of\s+(\d+)', str(showing_text), re.IGNORECASE)
                if match:
                    total_products = int(match.group(1))
                    return (total_products + 99) // 100  # Ceiling division for 100 per page

            return 1  # Default to 1 page if can't determine

        except Exception as e:
            print(f"      ⚠️  Error determining page count: {e}")
            return 1

    def extract_product_from_card(self, card, category_name: str) -> Optional[Dict]:
        """Extract product information from a product card (from hidden input fields)"""
        try:
            # Get the SKU from the card's id attribute
            card_id = card.get('id', '')
            if not card_id.startswith('product-'):
                return None

            sku = card_id.replace('product-', '')

            # Extract data from hidden input fields
            item_data = card.find('div', class_='item-data')
            if not item_data:
                return None

            # Helper function to get input value
            def get_input_value(input_id):
                input_elem = item_data.find('input', id=input_id)
                if input_elem:
                    return input_elem.get('value', '')
                return ''

            # Extract all data
            title = get_input_value(f'gtmName-{sku}')
            title_en = get_input_value(f'gtmNameEN-{sku}')
            brand = get_input_value(f'gtmBrand-{sku}')
            sale_price = self.extract_price(get_input_value(f'gtmPrice-{sku}'))
            original_price = self.extract_price(get_input_value(f'gtmPriceOriginal-{sku}'))

            # Use English title if Thai title is empty
            if not title and title_en:
                title = title_en

            if not title:
                return None

            # If no sale price, skip
            if sale_price == 0:
                return None

            # If original price not found or less than sale price, set it equal
            if original_price == 0 or original_price < sale_price:
                original_price = sale_price

            # ✅ FIX: Extract stock status from hidden input
            stock_input = item_data.find('input', id=f'gtmStock-{sku}')
            in_stock = True
            if stock_input:
                stock_value = stock_input.get('value', '1')
                in_stock = stock_value != '0' and stock_value.lower() != 'out of stock'

            # Skip if out of stock
            if not in_stock:
                return None

            # Calculate discount
            discount = self.calculate_discount(original_price, sale_price)

            # Apply filters
            if sale_price < self.min_price:
                return None

            if discount < self.min_discount:
                return None

            if not self.is_high_value_electronics(title, brand, sale_price):
                return None

            # Extract URL
            link_elem = card.find('a', href=True)
            product_url = ''
            if link_elem:
                href = link_elem.get('href', '')
                product_url = urljoin(self.base_url, href)

            # Extract image - look for background-image style
            image_elem = card.find('div', class_='main-img')
            image_url = ''
            if image_elem:
                style = image_elem.get('style', '')
                match = re.search(r"url\(['\"]?(.*?)['\"]?\)", style)
                if match:
                    image_url = match.group(1)

            # Calculate savings
            savings = original_price - sale_price

            return {
                'site': 'HomePro.co.th',
                'title': title,
                'brand': brand if brand else 'Unknown',
                'category': category_name,
                'original_price': round(original_price, 2),
                'sale_price': round(sale_price, 2),
                'discount_percent': discount,
                'discount_tier': self.categorize_discount(discount),
                'savings': round(savings, 2),
                'currency': 'THB',
                'sku': sku,
                'url': product_url,
                'thumbnail': image_url,
                'in_stock': in_stock,  # ✅ FIX: Added
                'scraped_at': datetime.now().isoformat()
            }

        except Exception as e:
            # print(f"      ⚠️  Error extracting product: {e}")
            return None

    def scrape_category_page(self, url: str, page_num: int, category_name: str) -> List[Dict]:
        """Scrape a single page of a category"""
        try:
            # Build paginated URL
            if page_num > 1:
                # Add pagination parameters
                separator = '&' if '?' in url else '?'
                paginated_url = f"{url}{separator}page={page_num}"
            else:
                # No parameters for first page
                paginated_url = url

            response = requests.get(paginated_url, headers=self.headers, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Find product cards
            cards = soup.find_all('div', class_='product-plp-card')

            products = []
            for card in cards:
                product = self.extract_product_from_card(card, category_name)
                if product:
                    products.append(product)

            return products

        except Exception as e:
            print(f"      ❌ Error scraping page {page_num}: {e}")
            return []

    def scrape_subcategory(self, subcategory: Dict, max_pages: int = None) -> List[Dict]:
        """Scrape all products from a subcategory"""
        name = subcategory['name']
        url = subcategory['url']

        print(f"\n   📂 Subcategory: {name}")
        print(f"      URL: {url}")

        max_retries = 3
        retry_delay = 5

        for attempt in range(max_retries):
            try:
                # First request to determine total pages
                response = requests.get(url, headers=self.headers, timeout=30)
                response.raise_for_status()

                soup = BeautifulSoup(response.content, 'html.parser')
                total_pages = self.get_total_pages(soup)

                print(f"      📄 Total pages: {total_pages}")

                # Limit pages if specified
                if max_pages:
                    total_pages = min(total_pages, max_pages)
                    print(f"      ⚠️  Limiting to {max_pages} pages")

                all_products = []

                # Scrape first page (already have the soup)
                cards = soup.find_all('div', class_='product-plp-card')

                print(f"      Page   1/{total_pages:3d} - Found: {len(cards):2d} cards | Deals: {len(all_products):4d}")

                for card in cards:
                    product = self.extract_product_from_card(card, name)
                    if product:
                        all_products.append(product)

                # Scrape remaining pages
                for page_num in range(2, total_pages + 1):
                    products = self.scrape_category_page(url, page_num, name)
                    all_products.extend(products)

                    print(
                        f"      Page {page_num:3d}/{total_pages:3d} - Found: {len(products):2d} deals | Total: {len(all_products):4d} deals")

                    # Be respectful - small delay between pages
                    time.sleep(1)

                print(f"\n      ✅ Subcategory complete: {len(all_products)} qualifying products")
                return all_products

            except requests.exceptions.Timeout as e:
                if attempt < max_retries - 1:
                    print(
                        f"      ⚠️  Timeout error, retrying in {retry_delay}s... (attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                else:
                    print(f"      ❌ Timeout after {max_retries} attempts, skipping subcategory")
                    return []
            except Exception as e:
                print(f"      ❌ Error scraping subcategory: {e}")
                return []

    def scrape(self, max_pages_per_subcategory: int = None):
        """Main scraping function"""
        print(f"\n{'=' * 70}")
        print("🛒 HOMEPRO.CO.TH SCRAPER - HIGH VALUE DEALS")
        print(f"{'=' * 70}")
        print(f"   Target: HIGH-VALUE ELECTRONICS WITH DISCOUNTS")
        print(f"   Minimum discount: {self.min_discount}%")
        print(f"   Minimum price: ฿{self.min_price:,}")
        print(f"   Subcategories: {len(self.subcategories)}")
        print(f"   Aggressive accessory filtering: ENABLED")
        if max_pages_per_subcategory:
            print(f"   Max pages per subcategory: {max_pages_per_subcategory}")
        print(f"{'=' * 70}\n")

        all_products = []

        for idx, subcategory in enumerate(self.subcategories, 1):
            print(f"\n{'═' * 70}")
            print(f"📦 SUBCATEGORY {idx}/{len(self.subcategories)}")
            print(f"{'═' * 70}")

            products = self.scrape_subcategory(subcategory, max_pages_per_subcategory)
            all_products.extend(products)

            print(f"\n   📊 Running total: {len(all_products):,} deals")

            # Small delay between subcategories
            time.sleep(2)

        # Sort by discount
        all_products.sort(key=lambda x: x['discount_percent'], reverse=True)
        self.products = all_products

        print(f"\n{'=' * 70}")
        print(f"✅ SCRAPING COMPLETE")
        print(f"{'=' * 70}")
        print(f"   Total high-value electronics found: {len(all_products):,}")
        print(f"   All products have {self.min_discount}%+ discount")
        print(f"{'=' * 70}\n")

        if all_products:
            self.print_summary()

        return all_products

    def print_summary(self):
        """Print summary statistics"""
        if not self.products:
            return

        print(f"\n{'=' * 70}")
        print("📊 DISCOUNT TIER BREAKDOWN")
        print(f"{'=' * 70}\n")

        tiers = {}
        for product in self.products:
            tier = product['discount_tier']
            tiers[tier] = tiers.get(tier, 0) + 1

        tier_order = [
            "🔥 Critical Deal (70%+)",
            "⭐ Excellent (50-69%)",
            "✨ Great (30-49%)",
            "👍 Good (20-29%)",
            "💰 Fair (10-19%)",
            "📌 Small (1-9%)",
        ]

        for tier in tier_order:
            count = tiers.get(tier, 0)
            if count > 0:
                pct = (count / len(self.products) * 100)
                print(f"   {tier:30s}: {count:5,d} products ({pct:5.1f}%)")

        print(f"\n{'=' * 70}")
        print("🏆 TOP 20 HIGH VALUE DEALS")
        print(f"{'=' * 70}\n")

        for i, product in enumerate(self.products[:20], 1):
            title = product['title'][:55] if len(product['title']) > 55 else product['title']
            print(f"{i:2d}. [{product['discount_percent']:.0f}% OFF] {title}")
            print(
                f"    {product['brand'][:20]:20s} | Was: ฿{product['original_price']:>8,.0f} → Now: ฿{product['sale_price']:>8,.0f}")
            print(f"    💰 SAVE: ฿{product['savings']:,.0f}")
            print()

    def save_to_json(self, filename: str = None):
        """Save results to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"homepro_{timestamp}.json"

        output_data = {
            'scrape_info': {
                'scraped_at': datetime.now().isoformat(),
                'total_products': len(self.products),
                'min_discount': self.min_discount,
                'min_price': self.min_price,
                'source': 'homepro.co.th',
                'method': 'requests + beautifulsoup'
            },
            'products': self.products
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        print(f"💾 JSON saved to: {filename}")
        return filename


def main():
    """Main execution"""
    try:
        scraper = HomeProScraper()

        print("🚀 Starting HomePro.co.th scraper...")
        print(f"   Scraping {len(scraper.subcategories)} hardcoded subcategories")
        print(f"   Only products with {scraper.min_discount}%+ discount will be collected\n")

        # Run scraper - FULL SCRAPE MODE
        products = scraper.scrape()  # Scrape ALL pages in all categories

        if products:
            scraper.save_to_json()
            print(f"\n🎉 Successfully scraped {len(products)} HIGH VALUE products!")
            print(f"   All products have {scraper.min_discount}%+ discount")
            print(f"   All accessories filtered out")
        else:
            print("\n⚠️  No products found matching criteria")
            print("   This might mean:")
            print(f"   - No products with {scraper.min_discount}%+ discount")
            print("   - Try lowering min_discount or min_price")
            print("   - Check if subcategory URLs are correct")

    except KeyboardInterrupt:
        print("\n\n⚠️  Scraping interrupted by user")
        if scraper.products:
            print(f"   Saving {len(scraper.products)} products collected so far...")
            scraper.save_to_json()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

from typing import List, Dict
from datetime import datetime


def scrape_homepro() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from HomePro.co.th
    """
    scraper = HomeProScraper()
    scraper.scrape()

    # Standardize deal format
    deals = []
    for deal in scraper.products:
        standardized = {
            'site': 'HomePro.co.th',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('sale_price') or deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('savings', 0)),
            'url': deal.get('url') or deal.get('product_url', ''),
            'image': deal.get('image') or deal.get('thumbnail') or deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'in_stock': deal.get('in_stock', True),  # ✅ FIX: Added field
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    return deals
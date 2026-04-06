#!/usr/bin/env python3
"""
Jaymart Store High-Value Electronics Scraper - FAST PARALLEL VERSION
Uses ThreadPoolExecutor for concurrent API requests (5-10x faster)
✅ ADDED: Stock status checking and filtering
"""

import requests
import json
from datetime import datetime
from typing import List, Dict
import time
import os
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading


class JaymartElectronicsScraper:
    def __init__(self):
        """Initialize Jaymart electronics scraper with direct connection"""
        self.base_url = "https://jaymart-ecom.pams.ai/api"
        self.products = []
        self.min_discount = 15  # Minimum discount percentage
        self.min_price = 500  # ✅ FIXED
        self.session = self._create_session()

        # Keywords to EXCLUDE (accessories and non-electronics)
        self.exclude_keywords = [
            # Accessories
            'case', 'cover', 'ฝาปิด', 'เคส', 'กระเป๋า', 'สาย', 'cable', 'adapter', 'อแดปเตอร์',
            'ฟิล์ม', 'film', 'screen protector', 'กันรอย', 'strap', 'สายรัด', 'แท่นวาง',
            'holder', 'stand', 'ขาตั้ง', 'แบตสำรอง', 'power bank', 'หัวชาร์จ', 'charger',
            'เมาส์แพด', 'mouse pad', 'แป้นพิมพ์', 'คีย์บอร์ด', 'เม้าส์', 'mouse',
            'หูฟัง', 'earphone', 'earbud', 'ลำโพง', 'speaker', 'ที่ชาร์จ', 'ที่วางโทรศัพท์',
            'กระจกกันรอย', 'tempered glass', 'แท่นชาร์จ', 'wireless charger',
            'สายชาร์จ', 'charging cable', 'usb cable', 'hdmi cable', 'จอย', 'controller',
            'เกมส์', 'game disc', 'แผ่นเกม', 'memory card', 'เมมโมรี่การ์ด', 'sd card',
            'otg', 'แฟลชไดร์ฟ', 'flash drive', 'usb drive', 'ไม้เซลฟี่', 'selfie stick',
            'tripod', 'ขาตั้งกล้อง', 'เลนส์', 'lens', 'ไฟแฟลช', 'flash', 'แบตเตอรี่',
            'battery', 'แบต', 'หัวแปลง', 'converter', 'ปลั๊ก', 'plug', 'extension',
            'ปลั๊กพ่วง', 'surge protector', 'ที่กรองไฟ', 'remote', 'รีโมท', 'คอนโทรล',
            'แผ่น dvd', 'dvd', 'cd', 'bluray', 'กล่อง', 'box', 'กระดาษ', 'paper',
            'หนังสือ', 'book', 'เสื้อ', 'shirt', 'หมวก', 'hat', 'กางเกง', 'pants',
            'รองเท้า', 'shoes', 'นาฬิกา', 'watch band', 'สายนาฬิกา', 'bracelet',

            # Non-electronics
            'น้ำหอม', 'perfume', 'เครื่องสำอาง', 'cosmetic', 'makeup', 'ครีม', 'cream',
            'โลชั่น', 'lotion', 'แชมพู', 'shampoo', 'สบู่', 'soap', 'ยาสีฟัน', 'toothpaste',
            'แปรงสีฟัน', 'toothbrush', 'ผ้า', 'cloth', 'towel', 'ผ้าเช็ดตัว',
            'เครื่องครัว', 'kitchen', 'ช้อน', 'spoon', 'จาน', 'plate', 'แก้ว', 'glass',
            'ขวด', 'bottle', 'กระบอก', 'tumbler', 'ถุง', 'bag (not electronics)',
            'เฟอร์นิเจอร์', 'furniture', 'ผ้าปูที่นอน', 'bedsheet', 'หมอน', 'pillow',
            'ผ้าห่ม', 'blanket', 'พรม', 'carpet', 'ม่าน', 'curtain'
        ]

        # Keywords to INCLUDE (high-value electronics)
        self.include_keywords = [
            # Smartphones & Tablets
            'iphone', 'samsung galaxy', 'xiaomi', 'oppo', 'vivo', 'realme', 'huawei',
            'smartphone', 'สมาร์ทโฟน', 'โทรศัพท์', 'มือถือ', 'tablet', 'แท็บเล็ต',
            'ipad', 'android tablet',

            # Computers & Laptops
            'laptop', 'notebook', 'แล็ปท็อป', 'โน้ตบุ๊ค', 'macbook', 'ultrabook',
            'gaming laptop', 'desktop', 'คอมพิวเตอร์', 'pc', 'all-in-one', 'aio',
            'workstation', 'imac', 'mac mini', 'mac studio',

            # Smart Watches
            'apple watch', 'galaxy watch', 'smartwatch', 'นาฬิกาอัจฉริยะ',
            'fitness tracker', 'wear os', 'watchos', 'garmin', 'fitbit', 'amazfit',

            # TVs & Displays
            'tv', 'television', 'ทีวี', 'โทรทัศน์', 'smart tv', 'android tv', 'oled',
            'qled', 'led tv', 'monitor', 'มอนิเตอร์', 'จอคอมพิวเตอร์', 'gaming monitor',
            '4k tv', '8k tv', 'ultra hd', 'uhd tv', 'projector', 'โปรเจคเตอร์',

            # Cameras
            'camera', 'กล้อง', 'dslr', 'mirrorless', 'action camera', 'gopro',
            'dji', 'drone', 'โดรน', 'กล้องวิดีโอ', 'camcorder', 'instant camera',

            # Gaming Consoles
            'playstation', 'ps5', 'ps4', 'xbox', 'nintendo switch', 'gaming console',
            'เครื่องเล่นเกม',

            # Audio Equipment (High-Value Only)
            'airpods pro', 'airpods max', 'bose', 'sony wh', 'jbl speaker', 'soundbar',
            'ซาวด์บาร์', 'home theater', 'โฮมเธียเตอร์', 'amplifier', 'receiver',
            'เครื่องเสียง', 'hi-fi', 'hifi',

            # Home Appliances (Electronics)
            'เครื่องซักผ้า', 'washing machine', 'ตู้เย็น', 'refrigerator', 'fridge',
            'เครื่องปรับอากาศ', 'air conditioner', 'แอร์', 'air purifier',
            'เครื่องฟอกอากาศ', 'vacuum', 'เครื่องดูดฝุ่น', 'robot vacuum',
            'หม้อหุงข้าว', 'rice cooker', 'เตาอบ', 'oven', 'microwave', 'ไมโครเวฟ',
            'เครื่องทำน้ำร้อน', 'water heater', 'เครื่องกรองน้ำ', 'water purifier',
            'เครื่องล้างจาน', 'dishwasher', 'เครื่องอบผ้า', 'dryer',

            # Smart Home
            'smart home', 'สมาร์ทโฮม', 'google home', 'amazon echo', 'alexa',
            'smart speaker', 'smart display', 'smart plug', 'smart light',
            'robot', 'หุ่นยนต์', 'ai speaker',

            # Other Electronics
            'printer', 'เครื่องพิมพ์', 'scanner', 'เครื่องสแกน', 'router', 'เราเตอร์',
            'mesh wifi', 'nas', 'external hdd', 'ssd external', 'ups',
            'เครื่องสำรองไฟ', 'stabilizer', 'e-reader', 'kindle'
        ]

    def _create_session(self):
        """Create a requests session with retry logic"""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def _get_headers(self):
        """Generate headers matching the browser request"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'currency': 'thb',
            'language': 'th',
            'x-device': 'browser',
            'x-timestamp': timestamp,
            'origin': 'https://jaymartstore.com',
            'referer': 'https://jaymartstore.com/',
            'sec-ch-ua': '"Not(A:Brand";v="8", "Chromium";v="144", "Google Chrome";v="144"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'cross-site',
            'dnt': '1',
            'cache-control': 'no-cache',
            'pragma': 'no-cache'
        }

    def is_high_value_electronics(self, product: Dict) -> bool:
        """Check if product is high-value electronics (not accessories)"""
        title = product.get('title', '').lower()
        category = product.get('categories', {}).get('title', '').lower()
        brand = product.get('brand', {}).get('title', '').lower()

        combined_text = f"{title} {category} {brand}"

        # Check if product contains excluded keywords (accessories/non-electronics)
        for exclude in self.exclude_keywords:
            if exclude.lower() in combined_text:
                return False

        # Check if product contains included keywords (high-value electronics)
        for include in self.include_keywords:
            if include.lower() in combined_text:
                return True

        # If no match, check price threshold - if expensive, likely electronics
        price = product.get('price_number', 0)
        if price and float(price) >= 5000:  # ฿5,000+ likely electronics
            return True

        return False

    def make_request(self, url: str, params: dict = None, max_retries: int = 3) -> dict:
        """Make API request with error handling - thread-safe"""
        for attempt in range(max_retries):
            try:
                headers = self._get_headers()
                response = self.session.get(url, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                return response.json()
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2
                    time.sleep(wait_time)
                else:
                    raise e

    def fetch_page(self, page_num: int, next_cursor: str = None, limit: int = 1000):
        """Fetch a single page - thread-safe function"""
        params = {'limit': limit}
        if next_cursor:
            params['next'] = next_cursor

        try:
            url = f"{self.base_url}/products"
            data = self.make_request(url, params)
            items = data.get('items', [])

            # Filter items
            filtered_items = []
            for item in items:
                if self.is_high_value_electronics(item):
                    discount = self.calculate_discount(item)
                    if discount >= self.min_discount:
                        price = item.get('price_number', 0)
                        if price and float(price) >= self.min_price:
                            # ✅ FIX: Check stock before adding
                            stock = sum(sku.get('stock', 0) for sku in item.get('skus', []))
                            if stock > 0:  # Only add if in stock
                                filtered_items.append(item)

            return {
                'page': page_num,
                'items': filtered_items,
                'next_cursor': data.get('next'),
                'success': True
            }
        except Exception as e:
            return {
                'page': page_num,
                'items': [],
                'next_cursor': None,
                'success': False,
                'error': str(e)
            }

    def get_all_products_parallel(self, limit: int = 1000, max_pages: int = 100, max_workers: int = 5) -> List[Dict]:
        """Fetch products using parallel processing"""
        products = []
        print_lock = threading.Lock()

        print(f"📦 Fetching products from Jaymart (FAST PARALLEL MODE)...")
        print(f"   Filters: High-value electronics only (no accessories)")
        print(f"   Minimum discount: {self.min_discount}%")
        print(f"   Minimum price: ฿{self.min_price:,}")
        print(f"   Max pages: {max_pages}")
        print(f"   Workers: {max_workers} concurrent requests\n")

        # First, get initial batches to discover pagination cursors
        # We'll do this sequentially for the first few pages to get cursors
        cursors = {1: None}  # page_num: cursor
        page = 1

        # Get first page to start
        first_result = self.fetch_page(1, None, limit)
        if first_result['success']:
            products.extend(first_result['items'])
            with print_lock:
                print(
                    f"   Page {1:3d}/{max_pages} - Found: {len(first_result['items']):3d} deals | Total: {len(products):4d} deals")

            if first_result['next_cursor']:
                cursors[2] = first_result['next_cursor']
                page = 2
            else:
                print(f"\n   ✅ Reached end of catalog at page 1")
                return products

        # Now fetch remaining pages in parallel batches
        while page <= max_pages and page in cursors:
            # Prepare batch
            batch_size = min(max_workers, max_pages - page + 1)

            # Fetch current batch in parallel
            batch_results = {}
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {}
                for i in range(batch_size):
                    p = page + i
                    if p in cursors:
                        future = executor.submit(self.fetch_page, p, cursors[p], limit)
                        futures[future] = p

                for future in as_completed(futures):
                    page_num = futures[future]
                    try:
                        result = future.result()
                        batch_results[page_num] = result
                    except Exception as e:
                        with print_lock:
                            print(f"      ❌ Error on page {page_num}: {str(e)[:50]}")
                        batch_results[page_num] = {
                            'page': page_num,
                            'items': [],
                            'next_cursor': None,
                            'success': False
                        }

            # Process results in order and update cursors
            has_more = False
            for p in sorted(batch_results.keys()):
                result = batch_results[p]

                if result['success']:
                    products.extend(result['items'])

                    with print_lock:
                        print(
                            f"   Page {p:3d}/{max_pages} - Found: {len(result['items']):3d} deals | Total: {len(products):4d} deals")

                    # Store next cursor
                    if result['next_cursor']:
                        cursors[p + 1] = result['next_cursor']
                        has_more = True

            if not has_more:
                with print_lock:
                    print(f"\n   ✅ Reached end of catalog at page {page}")
                break

            # Move to next batch
            page += batch_size

            # Small delay between batches
            time.sleep(0.3)

        if page > max_pages:
            print(f"\n   ⏹️  Stopped at page limit ({max_pages} pages)")

        print(f"\n✅ Fetched {len(products):,} high-value electronics with discounts\n")
        return products

    def calculate_discount(self, product: Dict) -> float:
        """Calculate discount percentage from product data"""
        # Method 1: Check product-level discount field
        if product.get('discount'):
            discount_str = product['discount'].replace('%', '').replace('-', '').strip()
            try:
                return float(discount_str)
            except ValueError:
                pass

        # Method 2: Calculate from price and price_promotion
        price = product.get('price_number')
        price_promo = product.get('price_promotion_number')

        if price and price_promo:
            try:
                original = float(price)
                promo = float(price_promo)
                if original > promo and original > 0:
                    return round(((original - promo) / original) * 100, 2)
            except (ValueError, TypeError, ZeroDivisionError):
                pass

        # Method 3: Check SKU-level discounts
        skus = product.get('skus', [])
        max_discount = 0

        for sku in skus:
            if sku.get('discount'):
                discount_str = sku['discount'].replace('%', '').replace('-', '').strip()
                try:
                    sku_discount = float(discount_str)
                    max_discount = max(max_discount, sku_discount)
                except ValueError:
                    pass

            sku_price = sku.get('price_number')
            sku_promo = sku.get('price_promotion_number')
            if sku_price and sku_promo:
                try:
                    original = float(sku_price)
                    promo = float(sku_promo)
                    if original > promo and original > 0:
                        calc_discount = round(((original - promo) / original) * 100, 2)
                        max_discount = max(max_discount, calc_discount)
                except (ValueError, TypeError, ZeroDivisionError):
                    pass

        return max_discount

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
        else:
            return "📌 Small (5-9%)"

    def extract_product_info(self, product: Dict) -> Dict:
        """Extract relevant product information"""
        discount = self.calculate_discount(product)

        # Get brand info
        brand = product.get('brand', {})
        brand_name = brand.get('title', 'Unknown')

        # Get category info
        categories = product.get('categories', {})
        category_title = categories.get('title', 'Unknown')

        # Get pricing info
        price = product.get('price_number', 0)
        price_promo = product.get('price_promotion_number', 0)

        # Calculate savings
        try:
            savings = float(price) - float(price_promo) if price_promo else 0
        except (ValueError, TypeError):
            savings = 0

        # ✅ FIX: Get stock info (already checked during filtering)
        total_stock = sum(sku.get('stock', 0) for sku in product.get('skus', []))
        in_stock = total_stock > 0

        # Build product URL
        seo_url = product.get('seo_url', '')
        product_url = f"https://jaymartstore.com/product/{seo_url}" if seo_url else f"https://jaymartstore.com/product/{product.get('product_id', '')}"

        return {
            'site': 'JaymartStore.com',
            'title': product.get('title', 'N/A'),
            'brand': brand_name,
            'category': category_title,
            'original_price': float(price) if price else 0,
            'sale_price': float(price_promo) if price_promo else float(price),
            'discount_percent': discount,
            'discount_tier': self.categorize_discount(discount),
            'savings': savings,
            'currency': product.get('currency', 'THB'),
            'stock': total_stock,
            'in_stock': in_stock,  # ✅ FIX: Added
            'product_id': product.get('product_id', ''),
            'url': product_url,
            'thumbnail': product.get('thumbnail_url', ''),
            'rating': float(product.get('rating', 0)),
            'num_reviews': product.get('rating_total_reviewers', 0),
            'scraped_at': datetime.now().isoformat()
        }

    def scrape(self):
        """Main scraping function"""
        print(f"\n{'=' * 70}")
        print("🛒 JAYMART HIGH-VALUE ELECTRONICS SCRAPER (FAST PARALLEL)")
        print(f"{'=' * 70}")
        print(f"   Mode: Direct scraping with parallel processing")
        print(f"   Target: HIGH-VALUE ELECTRONICS ONLY")
        print(f"   Excluded: Accessories, cables, cases, etc.")
        print(f"   Minimum discount: {self.min_discount}%")
        print(f"   Minimum price: ฿{self.min_price:,}")
        print(f"   Page limit: 100 pages")
        print(f"{'=' * 70}\n")

        # Scrape all products using parallel processing
        all_products = self.get_all_products_parallel(limit=1000, max_pages=100, max_workers=5)

        # Process products (already filtered during scraping)
        print(f"🔍 Processing {len(all_products):,} high-value electronics...\n")

        processed_products = []
        for product in all_products:
            product_info = self.extract_product_info(product)
            processed_products.append(product_info)

        # Sort by discount percentage (highest first)
        processed_products.sort(key=lambda x: x['discount_percent'], reverse=True)
        self.products = processed_products

        print(f"✅ Found {len(processed_products):,} high-value electronics with {self.min_discount}%+ discount\n")

        return processed_products

    def save_to_json(self, filename: str = None):
        """Save results to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"jaymart_electronics_{timestamp}.json"

        output_dir = "outputs"
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, filename)

        output_data = {
            'scrape_info': {
                'scraped_at': datetime.now().isoformat(),
                'total_products_found': len(self.products),
                'min_discount': self.min_discount,
                'min_price': self.min_price,
                'filter': 'high_value_electronics_only',
                'excluded': 'accessories_cables_cases'
            },
            'products': self.products
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        print(f"💾 JSON saved to: {output_path}")
        return output_path


def main():
    """Main execution function - runs automatically"""
    try:
        start_time = time.time()

        # Create scraper and run immediately
        scraper = JaymartElectronicsScraper()
        products = scraper.scrape()

        elapsed = time.time() - start_time

        # Save results
        if products:
            scraper.save_to_json()

            print(f"\n{'=' * 70}")
            print("✅ SCRAPING COMPLETE!")
            print(f"{'=' * 70}")
            print(f"   High-value electronics found: {len(products):,}")
            print(f"   ⏱️  Time elapsed: {elapsed:.1f} seconds")
            print(f"   📊 Speed: {len(products) / elapsed:.1f} deals/second")
            print(f"{'=' * 70}\n")
        else:
            print(f"\n⚠ No high-value electronics found with {scraper.min_discount}%+ discount.\n")

    except KeyboardInterrupt:
        print("\n\n⚠ Scraping interrupted by user.\n")
    except Exception as e:
        print(f"\n❌ Error during scraping: {e}\n")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

from typing import List, Dict
from datetime import datetime


def scrape_jaymart() -> List[Dict]:
    """
    Entry point for master scraper - FAST PARALLEL VERSION
    Returns list of deals from JaymartStore.com
    """
    scraper = JaymartElectronicsScraper()
    scraper.scrape()

    # Standardize deal format
    deals = []
    for deal in scraper.products:
        standardized = {
            'site': 'JaymartStore.com',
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
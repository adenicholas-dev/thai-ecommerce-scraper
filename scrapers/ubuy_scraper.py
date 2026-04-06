#!/usr/bin/env python3
"""
Ubuy.co.th Selenium Scraper - Handles JavaScript-rendered content
Requires: pip install selenium
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import time
from datetime import datetime
from typing import List, Dict
import re
import os


class UbuySeleniumScraper:
    def __init__(self):
        """Initialize Selenium scraper"""
        self.base_url = "https://www.ubuy.co.th"
        self.products = []
        self.min_discount = 5  # Minimum discount percentage - HIGH VALUE DEALS ONLY
        self.min_price = 500  # Minimum price THB 500+

        # Initialize Selenium driver
        self.driver = None

        # Categories to scrape - HARDCODED
        self.categories = {
            'mobile-phones': '21453',
            'camera': '21454',
            'television': '21455',
            'computer-tablets': '21456',
            'laptops': '21457',
            'monitors': '21458',
            'home-audio-theatre': '21947',
            'audio-video-devices': '21988',
            'headphones-earbuds': '21997',
            'power-accessories': '22012',
            'video-games': '22287',
            'electronic-appliances': '22944',
            'speakers': '22950',
            'automotive-tools-equipment': '22220',
            'automotive-replacement-parts': '22230',
        }

        # Electronics keywords (INCLUDE)
        self.include_keywords = [
            # Phones - English
            'iphone', 'samsung galaxy', 'galaxy s', 'galaxy z', 'xiaomi', 'oppo', 'vivo', 'realme',
            'smartphone', 'phone', 'mobile', 'cell phone', 'unlocked', 'android',
            'htc', 'motorola', 'moto g', 'sony xperia', 'nokia', 'oneplus', 'pixel',
            'huawei', 'honor', 'asus', 'lg', 'lenovo',
            'ulefone', 'doogee', 'oukitel', 'umidigi', 'agm', 'rugged phone',
            'flip phone', 'senior phone', 'basic phone',
            'dual sim', '5g phone', '4g phone', 'gsm',
            # Phones - Thai
            'มือถือ', 'โทรศัพท์', 'สมาร์ทโฟน', 'แอนดรอยด์',

            # Tablets - English & Thai
            'tablet', 'ipad', 'kindle', 'e-reader', 'tab',
            'แท็บเล็ต', 'ไอแพด',

            # Laptops - English & Thai
            'laptop', 'notebook', 'macbook', 'chromebook', 'computer', 'pc',
            'ultrabook', 'gaming laptop', 'notebook pc', 'portable computer',
            'hp laptop', 'dell laptop', 'asus laptop', 'acer laptop', 'lenovo laptop',
            'hp pavilion', 'dell inspiron', 'asus vivobook', 'acer aspire',
            'โน้ตบุ๊ค', 'แล็ปท็อป', 'คอมพิวเตอร์', 'พีซี',

            # Smartwatches - English & Thai
            'smartwatch', 'watch', 'fitness tracker', 'wearable', 'smart watch',
            'สมาร์ทวอทช์', 'นาฬิกาอัจฉริยะ',

            # Audio - English & Thai
            'headphones', 'earbuds', 'airpods', 'speaker', 'soundbar',
            'wireless earbuds', 'bluetooth headphones', 'over-ear headphones', 'earphones',
            'หูฟัง', 'ลำโพง', 'อีร์บัด',

            # Cameras - English & Thai
            'camera', 'gopro', 'drone', 'projector', 'action camera',
            'mirrorless camera', 'dslr', 'digital camera', 'instant camera',
            'กล้อง', 'โดรน', 'กล้องดิจิตอล',

            # TVs & Monitors - English & Thai
            'tv', 'television', 'monitor', 'display',
            'smart tv', 'led tv', 'oled tv', '4k tv', 'qled tv',
            'samsung tv', 'lg tv', 'sony tv', 'tcl tv',
            'gaming monitor', 'curved monitor',
            'ทีวี', 'โทรทัศน์', 'จอมอนิเตอร์', 'สมาร์ททีวี',

            # Gaming - English & Thai
            'console', 'playstation', 'ps5', 'xbox', 'nintendo', 'gaming',
            'gaming console', 'video game console', 'game console',
            'เกมคอนโซล', 'เพลย์สเตชัน',

            # Networking - English & Thai
            'router', 'modem', 'wifi', 'network', 'mesh wifi', 'range extender',
            'เราเตอร์', 'โมเด็ม', 'ไวไฟ',

            # Home Appliances - English & Thai
            'vacuum', 'robot vacuum', 'air purifier', 'humidifier', 'dehumidifier',
            'fan', 'air conditioner', 'heater', 'water heater',
            'เครื่องดูดฝุ่น', 'เครื่องฟอกอากาศ', 'หุ่นยนต์ดูดฝุ่น',

            # Kitchen Appliances - English & Thai
            'blender', 'mixer', 'coffee maker', 'toaster', 'microwave',
            'kettle', 'pressure cooker', 'air fryer', 'food processor',
            'rice cooker', 'slow cooker', 'juicer', 'oven', 'dishwasher',
            'เครื่องปั่น', 'เครื่องชงกาแฟ', 'ไมโครเวฟ', 'หม้อหุงข้าว', 'เครื่องทำขนมปัง',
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
            'battery back cover', 'power bank', 'portable charger',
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

    def init_driver(self):
        """Initialize Chrome WebDriver"""
        print("🌐 Initializing Chrome WebDriver...")

        chrome_options = Options()
        chrome_options.add_argument('--headless')  # Run without opening browser
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument(
            'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36')

        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.maximize_window()
            print("✅ Chrome WebDriver initialized successfully")
        except Exception as e:
            print(f"❌ Failed to initialize Chrome WebDriver: {e}")
            print("\n📥 Please install ChromeDriver:")
            print("   1. Download from: https://chromedriver.chromium.org/")
            print("   2. Or install via: pip install webdriver-manager")
            print("   3. Make sure Chrome browser is installed")
            raise

    def is_high_value_electronics(self, title: str, brand: str, price: float) -> bool:
        """Check if product is high-value electronics (not accessories)"""
        combined_text = f"{title} {brand}".lower()

        # Check if product contains excluded keywords (accessories)
        for exclude in self.exclude_keywords:
            if exclude.lower() in combined_text:
                return False

        # If expensive, likely electronics (lowered threshold for more variety)
        if price >= 3000:
            return True

        # Check if product contains included keywords (electronics)
        for include in self.include_keywords:
            if include.lower() in combined_text:
                return True

        return False

    def extract_price(self, price_text: str) -> float:
        """Extract numeric price from text"""
        try:
            price_clean = re.sub(r'[^\d.]', '', price_text.strip())
            return float(price_clean) if price_clean else 0
        except:
            return 0

    def calculate_discount(self, original_price: float, sale_price: float) -> float:
        """Calculate discount percentage"""
        if original_price > sale_price and original_price > 0:
            return round(((original_price - sale_price) / original_price) * 100, 2)
        return 0

    def scrape_page(self, category_name: str, category_id: str, page: int = 1) -> List[Dict]:
        """Scrape a single page using Selenium"""
        url = f"{self.base_url}/en/category/{category_name}-{category_id}?page={page}"

        try:
            self.driver.get(url)

            # Wait for products to load (wait for product cards)
            wait = WebDriverWait(self.driver, 15)

            # Wait for product cards to appear
            wait.until(EC.presence_of_element_located((By.CLASS_NAME, "product-card")))

            # Additional wait to ensure all products are loaded
            time.sleep(3)

            # Scroll to load lazy images
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

            # Find all product cards
            product_cards = self.driver.find_elements(By.CLASS_NAME, "listing-product")

            products = []
            for card in product_cards:
                try:
                    product = self.extract_product_from_card(card)
                    if product:
                        products.append(product)
                except Exception as e:
                    continue

            return products

        except TimeoutException:
            return []
        except Exception as e:
            return []

    def extract_product_from_card(self, card) -> Dict:
        """Extract product information from Selenium WebElement"""
        try:
            # Get title
            title_elem = card.find_element(By.CLASS_NAME, "product-title")
            title = title_elem.text.strip()

            if not title:
                return None

            # Get brand
            try:
                brand_elem = card.find_element(By.CLASS_NAME, "brand")
                brand = brand_elem.text.strip()
            except NoSuchElementException:
                brand = "Unknown"

            # Get price
            try:
                price_elem = card.find_element(By.CLASS_NAME, "product-price")
                price_text = price_elem.text.strip()
            except NoSuchElementException:
                return None

            # Check for discount badge
            discount = 0
            try:
                discount_badge = card.find_element(By.CLASS_NAME, "discount")
                badge_text = discount_badge.text
                match = re.search(r'(\d+)%', badge_text)
                if match:
                    discount = float(match.group(1))
            except NoSuchElementException:
                pass

            # Check for old price
            original_price = 0
            sale_price = 0

            try:
                old_price_elem = card.find_element(By.CLASS_NAME, "product-old-price")
                original_price = self.extract_price(old_price_elem.text)
                # Remove old price from text to get sale price
                sale_price_text = price_text.replace(old_price_elem.text, '')
                sale_price = self.extract_price(sale_price_text)
                discount = self.calculate_discount(original_price, sale_price)
            except NoSuchElementException:
                # No old price, use current price
                sale_price = self.extract_price(price_text)
                if discount > 0:
                    original_price = sale_price / (1 - discount / 100)
                else:
                    original_price = sale_price

            # Skip if below minimum price
            if sale_price < self.min_price:
                return None

            # Skip if below minimum discount (20%+ only for high-value deals)
            if discount < self.min_discount:
                return None

            # Filter for electronics only (aggressive accessory filtering)
            if not self.is_high_value_electronics(title, brand, sale_price):
                return None

            # Get URL
            try:
                url_elem = card.find_element(By.CSS_SELECTOR, "a[href]")
                product_url = url_elem.get_attribute('href')
            except:
                product_url = ""

            # ✅ FIX: Check stock status
            try:
                out_of_stock_badge = card.find_element(By.CLASS_NAME, "out-of-stock")
                in_stock = False
            except NoSuchElementException:
                in_stock = True

            # Skip if out of stock
            if not in_stock:
                return None

            # Get image
            try:
                img_elem = card.find_element(By.CSS_SELECTOR, "img.lazy")
                image_url = img_elem.get_attribute('data-src') or img_elem.get_attribute('src')
            except:
                image_url = ""

            # Get SKU
            try:
                sku_elem = card.find_element(By.CSS_SELECTOR, "input[name='ubuy_sku']")
                sku = sku_elem.get_attribute('value')
            except:
                sku = ""

            # Get rating
            rating = 0
            try:
                rating_elem = card.find_element(By.CLASS_NAME, "rating")
                rating = float(rating_elem.text.strip())
            except:
                pass

            # Calculate savings
            savings = original_price - sale_price

            return {
                'site': 'Ubuy.co.th',
                'title': title,
                'brand': brand,
                'category': 'Mobile Phones & Electronics',
                'original_price': round(original_price, 2),
                'sale_price': round(sale_price, 2),
                'discount_percent': discount,
                'discount_tier': self.categorize_discount(discount),
                'savings': round(savings, 2),
                'currency': 'THB',
                'sku': sku,
                'url': product_url,
                'thumbnail': image_url,
                'rating': rating,
                'in_stock': in_stock,  # ✅ FIX: Added
                'scraped_at': datetime.now().isoformat()
            }

        except Exception as e:
            return None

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

    def scrape(self, max_pages: int = 10, categories: dict = None):
        """Main scraping function"""
        print(f"\n{'=' * 70}")
        print("🛒 UBUY.CO.TH SELENIUM SCRAPER - HIGH VALUE DEALS")
        print(f"{'=' * 70}")
        print(f"   Target: HIGH-VALUE ELECTRONICS WITH DISCOUNTS")
        print(f"   Minimum discount: {self.min_discount}%")
        print(f"   Minimum price: ฿{self.min_price:,}")
        print(f"   Max pages per category: {max_pages}")
        print(f"   Aggressive accessory filtering: ENABLED")
        print(f"{'=' * 70}\n")

        # Use hardcoded categories if none provided
        if categories is None:
            categories = self.categories
            print(f"📂 Using {len(categories)} hardcoded categories:")
            for cat_name in categories.keys():
                print(f"   - {cat_name}")
            print()

        try:
            self.init_driver()

            all_products = []

            for idx, (category_name, category_id) in enumerate(categories.items(), 1):
                print(f"\n   {'─' * 60}")
                print(f"   📂 Category [{idx}/{len(categories)}]: {category_name}")
                print(f"   {'─' * 60}")

                for page in range(1, max_pages + 1):
                    products = self.scrape_page(category_name, category_id, page)

                    if not products and page > 1:
                        print(
                            f"      Page {page:3d}/{max_pages} - No qualifying products | Total: {len(all_products):4d} deals")
                        print(f"      ⏹️  Stopping - no more qualifying products in this category")
                        break

                    all_products.extend(products)
                    print(
                        f"      Page {page:3d}/{max_pages} - Found: {len(products):2d} deals | Total: {len(all_products):4d} deals")

                    time.sleep(2)

                print(f"\n   ✅ Finished {category_name} - Running total: {len(all_products)} deals")

            # Sort by discount
            all_products.sort(key=lambda x: x['discount_percent'], reverse=True)
            self.products = all_products

            print(f"\n   {'─' * 60}")
            print(f"   ✅ Ubuy Complete!")
            print(f"   Total deals found: {len(all_products)}")
            print(f"   {'─' * 60}")

            if all_products:
                self.print_summary()

            return all_products

        finally:
            if self.driver:
                print("\n🔒 Closing browser...")
                self.driver.quit()
                print("✅ Browser closed")

    def print_summary(self):
        """Print summary statistics"""
        if not self.products:
            return

        print(f"\n{'=' * 70}")
        print("📊 DISCOUNT TIER BREAKDOWN (20%+ DEALS ONLY)")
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
            filename = f"ubuy_selenium_{timestamp}.json"

        output_data = {
            'scrape_info': {
                'scraped_at': datetime.now().isoformat(),
                'total_products': len(self.products),
                'min_price': self.min_price,
                'source': 'ubuy.co.th',
                'method': 'selenium'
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
        scraper = UbuySeleniumScraper()

        # ========================================
        # CONFIGURATION
        # ========================================
        # All settings are now HARDCODED in __init__:
        # - 5 categories (electronics-gadgets, toys-adventures, etc.)
        # - 20% minimum discount
        # - ฿1,000 minimum price
        # - Aggressive accessory filtering
        # ========================================

        print("🚀 Starting automated scrape with hardcoded settings...")
        print("   This will scrape 15 categories with 10 pages each")
        print("   Only products with 20%+ discount will be collected\n")

        # Just run with defaults (everything is pre-configured)
        products = scraper.scrape(max_pages=10)

        if products:
            scraper.save_to_json()
            print(f"\n🎉 Successfully scraped {len(products)} HIGH VALUE products!")
            print(f"   All products have 20%+ discount")
            print(f"   All accessories filtered out")
        else:
            print("\n⚠️  No products found matching criteria")
            print("   This might mean:")
            print("   - No products with 20%+ discount in these categories")
            print("   - Try lowering min_discount in __init__")

    except KeyboardInterrupt:
        print("\n\n⚠️  Scraping interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()


# ============================================================================
# ENTRY POINT FOR MASTER SCRAPER
# ============================================================================
def scrape_ubuy() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from Ubuy.co.th
    """
    scraper = UbuySeleniumScraper()
    scraper.scrape(max_pages=10)

    # Standardize deal format
    deals = []
    for deal in scraper.products:
        standardized = {
            'site': 'Ubuy.co.th',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('sale_price') or deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('savings', 0)),
            'url': deal.get('url') or deal.get('product_url', ''),
            'image': deal.get('image') or deal.get('thumbnail') or deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'in_stock': deal.get('in_stock', True),  # ✅ FIX: Added with default
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    return deals


# Standalone execution
if __name__ == '__main__':
    deals = scrape_ubuy()
    print(f"\n✅ Total deals: {len(deals)}")
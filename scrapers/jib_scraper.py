#!/usr/bin/env python3
"""
JIB.co.th Product Scraper - Fixed for Actual Price Format
Handles JIB's format: Original Price (larger) → Current Price (prominent)
WITH PROGRESS TRACKING
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import json
import time
import re
from datetime import datetime
from typing import List, Dict, Optional

# ============================================================================
# CONFIGURATION
# ============================================================================

REQUEST_DELAY = 3  # seconds between pages
PAGE_LOAD_TIMEOUT = 15  # seconds to wait for page elements
SCROLL_PAUSE = 2  # seconds to wait after scrolling
MIN_DISCOUNT_PERCENT = 20
MIN_PRICE_THRESHOLD = 5000
MAX_PAGES_PER_CATEGORY = None  # None = unlimited, or set a number like 3 for testing
PRODUCTS_PER_PAGE = 100  # JIB shows 100 products per page

# Categories to scrape
CATEGORIES = {
    "Apple Products": "https://www.jib.co.th/web/product/product_list/1/1418",
    "Notebooks": "https://www.jib.co.th/web/product/product_list/1/24",
    "Desktops": "https://www.jib.co.th/web/product/product_list/1/1250",
    "Smartphones": "https://www.jib.co.th/web/product/product_list/1/1",
    "Printers": "https://www.jib.co.th/web/product/product_list/1/59",
    "TV": "https://www.jib.co.th/web/product/product_list/1/1416",
    "Home Appliances": "https://www.jib.co.th/web/product/product_list/1/1379",
}

OUTPUT_FILE = "jib_deals.json"
PROGRESS_FILE = "jib_progress.json"

# Accessory keywords to filter out
ACCESSORY_KEYWORDS = [
    'cable', 'สาย', 'adapter', 'charger', 'case', 'เคส', 'cover',
    'screen protector', 'ฟิล์ม', 'stand', 'keyboard', 'mouse', 'battery',
    'usb', 'hdmi', 'earphone', 'หูฟัง', 'speaker', 'ลำโพง', 'ink', 'หมึก',
]


# ============================================================================
# SELENIUM SETUP
# ============================================================================

def setup_driver():
    """Setup Chrome driver"""
    print("Setting up Chrome driver...")

    chrome_options = Options()
    # Uncomment to run headless (no browser window)
    chrome_options.add_argument('--headless=new')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')

    # Suppress logging
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
    chrome_options.add_experimental_option('useAutomationExtension', False)

    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.set_page_load_timeout(30)
        print("✓ Chrome driver ready\n")
        return driver
    except Exception as e:
        print(f"✗ Error setting up driver: {e}")
        print("\nMake sure Chrome browser is installed!")
        return None


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def parse_thai_price(price_str: str) -> Optional[float]:
    """Parse Thai price string to float"""
    if not price_str:
        return None
    # Remove all non-digit characters except dots
    clean = re.sub(r'[^\d.]', '', price_str)
    try:
        return float(clean)
    except (ValueError, TypeError):
        return None


def calculate_discount(original: float, current: float) -> float:
    """Calculate discount percentage"""
    if not original or not current or original <= 0:
        return 0.0
    return round(((original - current) / original) * 100, 2)


def is_accessory(name: str) -> bool:
    """Check if product is an accessory"""
    if not name:
        return True
    name_lower = name.lower()
    return any(keyword.lower() in name_lower for keyword in ACCESSORY_KEYWORDS)


def is_high_value(product: Dict) -> bool:
    """Check if product meets criteria"""
    price = product.get('current_price')
    if not price or price < MIN_PRICE_THRESHOLD:
        return False
    return not is_accessory(product.get('name', ''))


# ============================================================================
# SCRAPING FUNCTIONS
# ============================================================================

def scroll_page(driver):
    """Scroll to load lazy-loaded content"""
    try:
        # Scroll to bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(SCROLL_PAUSE)
        # Scroll back to top
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)
    except Exception as e:
        print(f"  ⚠ Scroll error: {e}")


def get_pagination_info(driver) -> dict:
    """Get pagination information from the current page"""
    try:
        pagination_links = driver.find_elements(By.XPATH, "//a[contains(@href, '/product_list/')]")

        max_offset = 0
        offsets = set()

        for link in pagination_links:
            href = link.get_attribute('href')
            if not href:
                continue

            match = re.search(r'/product_list/\d+/\d+/(\d+)', href)
            if match:
                offset = int(match.group(1))
                offsets.add(offset)
                max_offset = max(max_offset, offset)

        if max_offset > 0:
            total_pages = (max_offset // PRODUCTS_PER_PAGE) + 1
        else:
            total_pages = 1

        return {
            'max_offset': max_offset,
            'total_pages': total_pages,
            'offsets': sorted(offsets)
        }

    except Exception as e:
        print(f"  ⚠ Pagination detection error: {e}")
        return {'max_offset': 0, 'total_pages': 1, 'offsets': []}


def extract_products_from_page(driver, category_name: str) -> List[Dict]:
    """Extract products from loaded page"""
    products = []

    # Scroll to trigger lazy loading
    scroll_page(driver)
    time.sleep(3)

    # Try to find product containers using multiple strategies
    product_containers = []

    # Strategy 1: Look for elements with discount percentage text (e.g., "-9%")
    try:
        discount_elements = driver.find_elements(By.XPATH, "//*[contains(text(), '-') and contains(text(), '%')]")

        for disc_elem in discount_elements:
            try:
                # Find parent container with product link
                container = disc_elem.find_element(By.XPATH,
                                                   "./ancestor::*[.//a[contains(@href, 'product') or contains(@href, 'readProduct')]][1]")
                if container not in product_containers:
                    product_containers.append(container)
            except:
                continue
    except Exception as e:
        pass

    # Strategy 2: Look for product cards/items
    if not product_containers:
        selectors = [
            "//div[contains(@class, 'product-item')]",
            "//div[contains(@class, 'item')]//a[contains(@href, 'product')]/..",
            "//div[contains(@class, 'col')]//a[contains(@href, 'product')]/..",
            "//a[contains(@href, 'readProduct')]/..",
        ]

        for selector in selectors:
            try:
                containers = driver.find_elements(By.XPATH, selector)
                if containers:
                    product_containers = containers
                    break
            except:
                continue

    if not product_containers:
        return products

    for idx, container in enumerate(product_containers, 1):
        try:
            product = extract_product_data(container, category_name)
            if product:
                products.append(product)
        except Exception as e:
            continue

    return products


def extract_product_data(element, category_name: str) -> Optional[Dict]:
    """
    Extract data from a single product element
    Handles JIB format: Original Price (first/larger) → Current Price (prominent)
    """
    try:
        # Find product link
        link = None
        try:
            link = element.find_element(By.XPATH, ".//a[contains(@href, 'product') or contains(@href, 'readProduct')]")
        except:
            if element.tag_name == 'a':
                link = element

        if not link:
            return None

        # Get product URL
        url = link.get_attribute('href')
        if not url:
            return None

        # Get product name
        name = link.get_attribute('title')
        if not name:
            try:
                img = link.find_element(By.TAG_NAME, 'img')
                name = img.get_attribute('alt') or img.get_attribute('title')
            except:
                pass

        if not name or len(name) < 3:
            return None

        # Get image URL
        image_url = ""
        try:
            img = element.find_element(By.TAG_NAME, 'img')
            image_url = img.get_attribute('src') or img.get_attribute('data-src') or ""
        except:
            pass

        # ✅ FIX: Check for out of stock indicators
        try:
            stock_indicators = element.find_elements(By.XPATH,
                                                     ".//*[contains(text(), 'out of stock') or contains(text(), 'สินค้าหมด') or contains(text(), 'หมดแล้ว')]")
            in_stock = len(stock_indicators) == 0
        except:
            in_stock = True

        # Skip if out of stock
        if not in_stock:
            return None

        # CRITICAL: Extract prices and discount percentage
        original_price = None
        current_price = None
        discount_percent = None

        # Method 1: Look for explicit discount percentage text (e.g., "-9%")
        try:
            discount_text_elements = element.find_elements(By.XPATH,
                                                           ".//*[contains(text(), '-') and contains(text(), '%')]")
            for elem in discount_text_elements:
                text = elem.text.strip()
                # Extract percentage like "-9%" or "9%"
                match = re.search(r'-?(\d+(?:\.\d+)?)\s*%', text)
                if match:
                    discount_percent = float(match.group(1))
                    break
        except:
            pass

        # Method 2: Extract all prices from the element
        # Get all text and find price-like numbers
        all_text = element.text

        # Find all price patterns (Thai format with commas and optional decimals)
        price_patterns = re.findall(r'([\d,]+(?:\.\d{1,2})?)\s*(?:.-|บาท|฿)?', all_text)

        all_prices = []
        for pattern in price_patterns:
            price = parse_thai_price(pattern)
            if price and price > 100:  # Reasonable minimum price
                all_prices.append(price)

        # Remove duplicates and sort
        all_prices = sorted(list(set(all_prices)), reverse=True)

        # Logic for JIB format:
        # - If discount percentage exists, we have a discount
        # - Original price is typically the HIGHER/FIRST price
        # - Current price is the LOWER/LAST price

        if discount_percent and discount_percent > 0:
            if len(all_prices) >= 2:
                # Assume first (highest) is original, second (or lowest) is current
                original_price = all_prices[0]
                current_price = all_prices[-1]  # Last/lowest

                # Verify the discount makes sense
                calculated_discount = calculate_discount(original_price, current_price)

                # Allow some tolerance (±3%) for rounding differences
                if abs(calculated_discount - discount_percent) <= 3:
                    pass
                else:
                    # Try different combinations
                    for i, orig in enumerate(all_prices[:-1]):
                        for curr in all_prices[i + 1:]:
                            calc_disc = calculate_discount(orig, curr)
                            if abs(calc_disc - discount_percent) <= 3:
                                original_price = orig
                                current_price = curr
                                break
            elif len(all_prices) == 1:
                # Only one price found, but we have discount percentage
                # Current price is what we found, calculate original
                current_price = all_prices[0]
                original_price = current_price / (1 - discount_percent / 100)

        elif len(all_prices) >= 2:
            # No discount percentage tag, but multiple prices
            # Assume discount if prices are significantly different
            original_price = all_prices[0]
            current_price = all_prices[-1]
            discount_percent = calculate_discount(original_price, current_price)

            if discount_percent < 5:  # Too small, probably not a real discount
                return None

        # Validate we have both prices
        if not (original_price and current_price):
            return None

        if current_price >= original_price:
            return None  # No actual discount

        # Calculate final discount if not already set
        if not discount_percent:
            discount_percent = calculate_discount(original_price, current_price)

        # Check minimum discount threshold
        if discount_percent < MIN_DISCOUNT_PERCENT:
            return None

        product = {
            'name': name.strip(),
            'url': url,
            'image': image_url,
            'current_price': current_price,
            'original_price': original_price,
            'discount_percent': discount_percent,
            'category': category_name,
            'in_stock': in_stock,  # ✅ FIX: Added
            'scraped_at': datetime.now().isoformat(),
        }

        return product

    except Exception as e:
        # Silently skip errors for individual products
        return None


def scrape_category(driver, category_name: str, category_url: str, category_idx: int, total_categories: int) -> List[
    Dict]:
    """Scrape all pages of a category"""
    print(f"\n{'═' * 70}")
    print(f"📦 CATEGORY [{category_idx}/{total_categories}]: {category_name.upper()}")
    print(f"{'═' * 70}\n")

    all_products = []

    # First, load the first page to detect total pages
    print(f"   Loading first page to detect pagination...")
    driver.get(category_url)
    time.sleep(5)

    pagination_info = get_pagination_info(driver)
    total_pages = pagination_info['total_pages']
    max_offset = pagination_info['max_offset']

    print(f"   📄 Total pages: {total_pages}")

    # Limit pages if specified
    if MAX_PAGES_PER_CATEGORY:
        total_pages = min(total_pages, MAX_PAGES_PER_CATEGORY)
        print(f"   ⚠️  Limiting to {MAX_PAGES_PER_CATEGORY} pages\n")

    # Now scrape all pages
    for page_num in range(1, total_pages + 1):
        # Construct URL with pagination
        if page_num > 1:
            offset = (page_num - 1) * PRODUCTS_PER_PAGE
            page_url = f"{category_url}/{offset}"
        else:
            page_url = category_url

        try:
            # Load page (skip if we're already on page 1)
            if page_num > 1:
                driver.get(page_url)
                time.sleep(5)

            # Extract products
            products = extract_products_from_page(driver, category_name)

            # Filter products
            discounted = [p for p in products if p['discount_percent'] >= MIN_DISCOUNT_PERCENT]
            high_value = [p for p in discounted if is_high_value(p)]

            all_products.extend(high_value)

            # Show progress - matching HomePro/Central/Jaymart format
            print(
                f"      Page {page_num:3d}/{total_pages:3d} - Found: {len(high_value):3d} deals | Total: {len(all_products):4d} deals")

            time.sleep(REQUEST_DELAY)

        except Exception as e:
            print(f"      ❌ Error on page {page_num}: {e}")

    print(f"\n   ✅ Category complete: {len(all_products)} deals")
    return all_products


# ============================================================================
# MAIN
# ============================================================================

def save_progress(products: List[Dict], is_final: bool = False):
    """Save results to JSON"""
    output = {
        'scrape_info': {
            'scraped_at': datetime.now().isoformat(),
            'total_products': len(products),
            'min_discount': MIN_DISCOUNT_PERCENT,
            'min_price': MIN_PRICE_THRESHOLD,
            'is_complete': is_final,
        },
        'products': products,
    }

    filename = OUTPUT_FILE if is_final else PROGRESS_FILE
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    status = "FINAL" if is_final else "PROGRESS"
    print(f"\n   💾 {status} saved to {filename}")


def main():
    print(f"\n{'=' * 70}")
    print("🛒 JIB.CO.TH SCRAPER - HIGH VALUE DEALS")
    print(f"{'=' * 70}")
    print(f"   Min discount: {MIN_DISCOUNT_PERCENT}%")
    print(f"   Min price: ฿{MIN_PRICE_THRESHOLD:,}")
    print(f"   Products per page: {PRODUCTS_PER_PAGE}")
    print(f"   Categories: {len(CATEGORIES)}")
    if MAX_PAGES_PER_CATEGORY:
        print(f"   Page limit: {MAX_PAGES_PER_CATEGORY} pages per category")
    else:
        print(f"   Page limit: Unlimited (all pages)")
    print(f"{'=' * 70}\n")

    # Setup driver
    driver = setup_driver()
    if not driver:
        return

    all_products = []

    try:
        total_cats = len(CATEGORIES)
        for idx, (category_name, category_url) in enumerate(CATEGORIES.items(), 1):
            products = scrape_category(driver, category_name, category_url, idx, total_cats)
            all_products.extend(products)

            # Show running total
            print(f"\n   📊 Running total: {len(all_products):,} deals\n")

            # Save progress after each category
            save_progress(all_products, is_final=False)
            time.sleep(2)

    except KeyboardInterrupt:
        print("\n\n⚠️  Scraping interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        driver.quit()
        print("\n✓ Browser closed")

    # Save final results
    save_progress(all_products, is_final=True)

    print(f"\n{'=' * 70}")
    print("✅ SCRAPING COMPLETE")
    print(f"{'=' * 70}")
    print(f"   Total deals found: {len(all_products):,}")
    print(f"   Saved to: {OUTPUT_FILE}")
    print(f"{'=' * 70}\n")

    # Show top deals
    if all_products:
        sorted_products = sorted(all_products, key=lambda x: x['discount_percent'], reverse=True)[:10]
        print("\n🏆 TOP 10 DEALS:")
        print("=" * 70)
        for i, p in enumerate(sorted_products, 1):
            print(f"\n{i}. {p['name'][:60]}")
            print(f"   {p['discount_percent']:.1f}% off | {p['category']}")
            print(f"   ฿{p['current_price']:,.0f} (was ฿{p['original_price']:,.0f})")
            print(f"   {p['url']}")


if __name__ == "__main__":
    main()

from typing import List, Dict
from datetime import datetime


def scrape_jib() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from JIB.co.th
    """
    driver = setup_driver()
    if not driver:
        return []

    all_products = []

    try:
        total_cats = len(CATEGORIES)
        for idx, (category_name, category_url) in enumerate(CATEGORIES.items(), 1):
            products = scrape_category(driver, category_name, category_url, idx, total_cats)
            all_products.extend(products)
            time.sleep(2)
    finally:
        driver.quit()

    # Standardize deal format
    deals = []
    for deal in all_products:
        standardized = {
            'site': 'JIB.co.th',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('sale_price') or deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('original_price', 0)) - float(deal.get('sale_price', 0)),
            'url': deal.get('url') or deal.get('product_url', ''),
            'image': deal.get('image') or deal.get('thumbnail') or deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'in_stock': deal.get('in_stock', True),  # ✅ FIX: Added with default
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    return deals
#!/usr/bin/env python3
"""
BNN.in.th High-Value Deals Scraper (Scrapefly Version)
Scrapes products with 30%+ discount from high-value electronics using Scrapefly API
✅ UPDATED: Changed to in_stock=true and 30% minimum discount
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, quote

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Scrapefly API Configuration
import os
SCRAPEFLY_API_KEY = os.getenv("SCRAPFLY_API_KEY", "your-scrapfly-api-key")
SCRAPEFLY_ENDPOINT = "https://api.scrapfly.io/scrape"

# BNN Categories to scrape
# Choose your strategy:
# Strategy 1: Scrape "All Products" only (gets everything, no duplicates)
# Strategy 2: Scrape by specific categories (may have duplicates across categories)

SCRAPE_MODE = "all_products"  # Options: "all_products" or "by_category"

CATEGORIES = {
    "All Products": "https://www.bnn.in.th/en/p?in_stock=true&sort_by=relevance&page={page}",
    # Uncomment below if you want to use "by_category" mode
    # "Smartphone & Accessories": "https://www.bnn.in.th/en/p/smartphone-and-accessories?in_stock=true&sort_by=relevance&page={page}",
    # "Notebook": "https://www.bnn.in.th/en/p/notebook?in_stock=true&sort_by=relevance&page={page}",
    # "Gaming Gear": "https://www.bnn.in.th/en/p/gaming-gear?in_stock=true&sort_by=relevance&page={page}",
    # "Smart Gadgets": "https://www.bnn.in.th/en/p/sport-health-and-gadgets?in_stock=true&sort_by=relevance&page={page}"
}

# Scraping Configuration
MIN_DISCOUNT_PERCENT = 30  # ✅ CHANGED: Minimum 30% discount (was 50%)
MAX_PAGES_TO_SCRAPE = None  # None = scrape ALL pages, or set a number like 50, 100, 350
REQUEST_DELAY = 2  # Delay between requests in seconds
SAVE_PROGRESS_EVERY = 10  # Save progress every N pages (in case of interruption)

# Product Type Filtering - Focus on high-value electronics
EXCLUDE_ACCESSORIES = True  # Set to False to include accessories

# Keywords that indicate accessories (will be excluded if EXCLUDE_ACCESSORIES = True)
ACCESSORY_KEYWORDS = [
    # English keywords
    'case', 'cases', 'cover', 'covers', 'shell', 'bumper', 'holder', 'mount', 'stand',
    'screen protector', 'protector', 'tempered glass', 'glass film', 'film',
    'charger', 'charging', 'cable', 'cables', 'adapter', 'cord', 'wire', 'usb',
    'bag', 'pouch', 'sleeve', 'skin', 'sticker', 'strap', 'band',
    'stylus', 'pen', 'pencil', 'grip', 'ring', 'popsocket',
    'cleaner', 'cloth', 'cleaning kit', 'tool', 'organizer',
    'power bank', 'powerbank', 'portable charger',
    'memory card', 'sd card', 'micro sd', 'flash drive',
    'earphone tips', 'ear tips', 'earbud tips', 'foam tips',
    'watch band', 'watch strap', 'smartwatch band',
    'vegan leather', 'leather case', 'silicone case', 'clear case',
    'flip case', 'flipsuit', 'wallet case', 'folio',
    'lens protector', 'camera lens', 'lens film',
    'full cover', 'full frame', 'edge to edge',
    'anti-reflecting', 'anti-glare', 'privacy screen',
    'nfc plate', 'magnetic plate', 'metal plate',
    'replacement part', 'spare part', 'back cover',
    'sim tray', 'ejector', 'tray holder',
    'keyring', 'keychain', 'portable',
    'mini cable', 'sync cable', 'data cable',
    'doorbell', 'door bell',

    # Mouse and keyboard accessories
    'mouse', 'mice', 'mouse pad', 'mousepad', 'gaming mouse',
    'keyboard', 'keycap', 'key cap', 'gaming keyboard',
    'wireless mouse', 'wired mouse', 'optical mouse',
    'wireless keyboard', 'mechanical keyboard', 'membrane keyboard',

    # Audio accessories
    'headphone stand', 'headset stand', 'aux cable', 'audio cable',
    'earphone case', 'headphone case', 'earbud case',
    'microphone', 'mic', 'wireless microphone',

    # Gaming accessories
    'controller', 'game controller', 'joystick', 'gamepad',
    'controller grip', 'charging dock', 'game case',

    # Laptop accessories
    'laptop bag', 'laptop case', 'laptop sleeve', 'laptop stand',
    'notebook bag', 'notebook case', 'notebook sleeve',
    'cooling pad', 'laptop cooler',

    # Storage accessories
    'external hard drive', 'usb drive', 'thumb drive',
    'storage box', 'carrying case',

    # Thai keywords
    'เคส',  # case
    'ฟิล์ม',  # film
    'ฟิล์มกันรอย',  # screen protector film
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
    'เมาส์ไร้สาย',  # wireless mouse
    'เมาส์เกมมิ่ง',  # gaming mouse
    'คีย์บอร์ด',  # keyboard
    'คีย์บอร์ดเกมมิ่ง',  # gaming keyboard
    'แผ่นรองเมาส์',  # mouse pad
    'หูฟัง',  # headphone/earphone
    'หูฟังไร้สาย',  # wireless headphone
    'หูฟังมีสาย',  # wired headphone
    'หูฟังเกมมิ่ง',  # gaming headset
    'ลำโพง',  # speaker
    'ลำโพงบลูทูธ',  # bluetooth speaker
    'ลำโพงไร้สาย',  # wireless speaker
    'ไมโครโฟน',  # microphone
    'กริ่งไร้สาย',  # wireless doorbell
    'ที่วาง',  # stand/holder
    'แท่น',  # dock/stand
]

# Keywords that indicate high-value electronics (priority items)
HIGH_VALUE_KEYWORDS = [
    'iphone', 'samsung', 'galaxy', 'smartphone', 'phone', 'mobile',
    'notebook', 'laptop', 'macbook', 'dell', 'asus', 'acer', 'lenovo', 'hp',
    'tablet', 'ipad',
    'playstation', 'ps5', 'ps4', 'xbox', 'nintendo', 'switch', 'console',
    'pc', 'desktop', 'computer', 'gaming pc',
    'monitor', 'display', 'screen', 'lg', 'samsung monitor',
    'router', 'modem', 'nas', 'storage', 'ssd', 'hard drive',
    'camera', 'gopro', 'drone', 'gimbal',
    'smartwatch', 'watch', 'fitness tracker', 'smart band',
    'smart tv', 'television', 'projector',
    'air purifier', 'robot vacuum', 'smart home', 'air conditioner',
    'refrigerator', 'washing machine', 'microwave', 'oven'
]


def fetch_page(url: str, retries: int = 3) -> Optional[str]:
    """
    Fetch page HTML using Scrapefly API

    Args:
        url: URL to fetch
        retries: Number of retry attempts

    Returns:
        HTML content or None if failed
    """
    for attempt in range(retries):
        try:
            logger.info(f"Fetching via Scrapefly (attempt {attempt + 1}/{retries}): {url}")

            params = {
                "key": SCRAPEFLY_API_KEY,
                "url": url,
                "asp": "true",  # Enable Anti-Scraping Protection
                "render_js": "false",  # Set to true if site needs JavaScript rendering
                "country": "th"  # Use Thailand proxy for better performance
            }

            response = requests.get(
                SCRAPEFLY_ENDPOINT,
                params=params,
                timeout=60
            )

            # Check for Scrapefly-specific errors
            if response.status_code == 422:
                logger.error(f"✗ Scrapefly API error: Invalid parameters")
                return None
            elif response.status_code == 401:
                logger.error(f"✗ Scrapefly API error: Invalid API key")
                return None
            elif response.status_code == 429:
                logger.error(f"✗ Scrapefly API error: Rate limit exceeded")
                return None

            response.raise_for_status()

            # Scrapefly returns JSON with the scraped content
            result = response.json()

            # Check if scrape was successful
            if result.get('result', {}).get('status_code') == 200:
                html = result['result']['content']
                logger.info(f"✓ Successfully fetched page")
                return html
            else:
                status = result.get('result', {}).get('status_code', 'unknown')
                logger.error(f"✗ Target site returned status: {status}")
                if attempt < retries - 1:
                    time.sleep(3 * (attempt + 1))
                    continue
                return None

        except requests.exceptions.Timeout:
            logger.warning(f"⏱ Timeout on attempt {attempt + 1}/{retries}")
            if attempt < retries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            else:
                logger.error(f"✗ All {retries} attempts timed out")
                return None

        except requests.exceptions.RequestException as e:
            logger.error(f"✗ Request error: {e}")
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            return None

        except (KeyError, json.JSONDecodeError) as e:
            logger.error(f"✗ Error parsing Scrapefly response: {e}")
            if attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            return None

    return None


def parse_price(price_text: str) -> Optional[float]:
    """
    Parse Thai Baht price string to float

    Args:
        price_text: Price string like "฿38,500" or "฿21,500 - ฿25,500"

    Returns:
        Price as float or None
    """
    if not price_text:
        return None

    try:
        # Remove ฿ symbol and whitespace
        price_text = price_text.strip().replace('฿', '').replace(',', '')

        # Handle price ranges (take the minimum price)
        if '-' in price_text:
            price_text = price_text.split('-')[0].strip()

        return float(price_text)
    except (ValueError, AttributeError):
        return None


def is_accessory(product_name: str, brand: str) -> bool:
    """
    Check if a product is an accessory based on keywords

    Args:
        product_name: Name of the product
        brand: Brand of the product

    Returns:
        True if product is an accessory, False otherwise
    """
    if not EXCLUDE_ACCESSORIES:
        return False

    # Combine name and brand for checking
    full_text = f"{product_name} {brand}".lower()

    # Check if any accessory keyword is in the product text
    for keyword in ACCESSORY_KEYWORDS:
        if keyword.lower() in full_text:
            return True

    return False


def is_high_value_product(product_name: str, brand: str, price: float) -> bool:
    """
    Check if product matches high-value electronics criteria

    Args:
        product_name: Name of the product
        brand: Brand of the product
        price: Current price of product

    Returns:
        True if product is high-value electronics
    """
    # Combine name and brand for checking
    full_text = f"{product_name} {brand}".lower()

    # Check if any high-value keyword is present
    has_high_value_keyword = any(
        keyword.lower() in full_text
        for keyword in HIGH_VALUE_KEYWORDS
    )

    # Optional: Add minimum price threshold for extra filtering
    # Uncomment the line below if you want to exclude very cheap items
    # MIN_PRICE_THRESHOLD = 1000  # Minimum 1000 baht
    # if price and price < MIN_PRICE_THRESHOLD:
    #     return False

    return has_high_value_keyword


def get_total_pages(html: str) -> int:
    """
    Extract total number of pages from pagination

    Args:
        html: Page HTML content

    Returns:
        Total number of pages
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Find pagination container
    pagination = soup.find('div', class_='product-groups-pagination')
    if pagination:
        total_page_attr = pagination.get('total-page')
        if total_page_attr:
            try:
                return int(total_page_attr)
            except ValueError:
                pass

    return 1


def extract_products(html: str, category: str) -> List[Dict]:
    """
    Extract product data from BNN product listing page

    Args:
        html: Page HTML content
        category: Category name

    Returns:
        List of product dictionaries
    """
    soup = BeautifulSoup(html, 'html.parser')
    products = []

    # Find all product items
    product_items = soup.find_all('a', class_='product-link')

    logger.info(f"Found {len(product_items)} products on page")

    for item in product_items:
        try:
            # Extract product URL
            product_url = item.get('href', '')
            if product_url and not product_url.startswith('http'):
                product_url = urljoin('https://www.bnn.in.th', product_url)

            # Extract brand
            brand_elem = item.find('div', class_='product-label-brand')
            brand = brand_elem.get_text(strip=True) if brand_elem else "N/A"

            # Extract product name
            name_elem = item.find('div', class_='product-name')
            name = name_elem.get_text(strip=True) if name_elem else "N/A"

            # Extract price
            price_elem = item.find('div', class_='product-price')
            price_text = price_elem.get_text(strip=True) if price_elem else ""
            current_price = parse_price(price_text)

            # Extract save price
            save_elem = item.find('div', class_='save-up-to')
            save_price = 0
            if save_elem:
                save_strong = save_elem.find('strong')
                if save_strong:
                    save_text = save_strong.get_text(strip=True)
                    save_price = parse_price(save_text) or 0

            # Extract image URL
            img_elem = item.find('div', class_='image')
            image_url = ''
            if img_elem:
                img = img_elem.find('img')
                if img:
                    image_url = img.get('src', '') or img.get('data-src', '')

            # ✅ Check stock availability (keeping this for data purposes even though URL filters)
            availability_elem = item.find('div', class_='availability')
            in_stock = True
            if availability_elem:
                availability_text = availability_elem.get_text(strip=True).lower()
                if 'out of stock' in availability_text or 'สินค้าหมด' in availability_text:
                    in_stock = False

            # Calculate discount percentage
            if current_price and save_price > 0:
                original_price = current_price + save_price
                discount_percent = (save_price / original_price) * 100
            else:
                discount_percent = 0

            # Filter 1: Only products with 30%+ discount (changed from 50%)
            if discount_percent < MIN_DISCOUNT_PERCENT:
                continue

            # Filter 2: Exclude accessories if enabled
            if is_accessory(name, brand):
                logger.debug(f"⊗ Skipped accessory: {name}")
                continue

            # Filter 3: Only include high-value electronics
            if not is_high_value_product(name, brand, current_price):
                logger.debug(f"⊗ Skipped (not high-value electronics): {name}")
                continue

            product = {
                'name': name,
                'brand': brand,
                'current_price': current_price,
                'original_price': current_price + save_price if current_price else None,
                'save_price': save_price,
                'discount_percent': round(discount_percent, 2),
                'image_url': image_url,
                'in_stock': in_stock,
                'product_url': product_url,
                'category': category
            }

            products.append(product)
            logger.info(f"✓ Found deal: {name} - {discount_percent:.1f}% off (฿{current_price:,.0f})")

        except Exception as e:
            logger.error(f"Error parsing product: {e}")
            continue

    return products


def scrape_category(category_name: str, base_url: str) -> List[Dict]:
    """
    Scrape all pages of a category

    Args:
        category_name: Name of the category
        base_url: Base URL template for the category

    Returns:
        List of all products from the category
    """
    logger.info(f"{'=' * 60}")
    logger.info(f"Scraping category: {category_name}")
    logger.info(f"{'=' * 60}")

    all_products = []

    # Fetch first page to get total pages
    first_page_url = base_url.format(page=1)
    html = fetch_page(first_page_url)

    if not html:
        logger.error(f"Failed to fetch first page for {category_name}")
        return all_products

    # Extract products from first page
    products = extract_products(html, category_name)
    all_products.extend(products)

    # Get total pages
    total_pages = get_total_pages(html)
    logger.info(f"Total pages available: {total_pages}")

    # Determine how many pages to scrape
    if MAX_PAGES_TO_SCRAPE is None:
        pages_to_scrape = total_pages
        logger.info(f"Will scrape ALL {pages_to_scrape} pages")
    else:
        pages_to_scrape = min(total_pages, MAX_PAGES_TO_SCRAPE)
        logger.info(f"Will scrape {pages_to_scrape} pages (limited by MAX_PAGES_TO_SCRAPE)")

    # Scrape remaining pages
    for page_num in range(2, pages_to_scrape + 1):
        time.sleep(REQUEST_DELAY)  # Rate limiting

        page_url = base_url.format(page=page_num)
        html = fetch_page(page_url)

        if html:
            products = extract_products(html, category_name)
            all_products.extend(products)
            logger.info(
                f"Page {page_num}/{pages_to_scrape}: Found {len(products)} deals (Total so far: {len(all_products)})")

            # Save progress periodically
            if page_num % SAVE_PROGRESS_EVERY == 0:
                save_progress(all_products, f"progress_page_{page_num}.json")
        else:
            logger.warning(f"Failed to fetch page {page_num}")

    logger.info(f"Category '{category_name}' complete: {len(all_products)} deals found")
    return all_products


def categorize_by_discount(products: List[Dict]) -> Dict:
    """
    Categorize products by discount tiers

    Args:
        products: List of product dictionaries

    Returns:
        Dictionary with discount tier categories
    """
    tiers = {
        '30-40%': [],
        '40-50%': [],
        '50-60%': [],
        '60-70%': [],
        '70-80%': [],
        '80%+': []
    }

    for product in products:
        discount = product['discount_percent']

        if 30 <= discount < 40:
            tiers['30-40%'].append(product)
        elif 40 <= discount < 50:
            tiers['40-50%'].append(product)
        elif 50 <= discount < 60:
            tiers['50-60%'].append(product)
        elif 60 <= discount < 70:
            tiers['60-70%'].append(product)
        elif 70 <= discount < 80:
            tiers['70-80%'].append(product)
        elif discount >= 80:
            tiers['80%+'].append(product)

    return tiers


def save_progress(products: List[Dict], filename: str):
    """
    Save progress to a temporary file

    Args:
        products: List of products scraped so far
        filename: Name of progress file
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({
                'products_count': len(products),
                'products': products,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
            }, f, ensure_ascii=False, indent=2)
        logger.info(f"💾 Progress saved to {filename}")
    except Exception as e:
        logger.error(f"Failed to save progress: {e}")


def test_scrapefly_connection() -> bool:
    """
    Test Scrapefly API connection

    Returns:
        True if connection successful
    """
    logger.info("Testing Scrapefly API connection...")

    try:
        params = {
            "key": SCRAPEFLY_API_KEY,
            "url": "https://httpbin.org/html",
            "asp": "true"
        }

        response = requests.get(SCRAPEFLY_ENDPOINT, params=params, timeout=30)

        if response.status_code == 401:
            logger.error("✗ Invalid Scrapefly API key")
            return False
        elif response.status_code == 429:
            logger.error("✗ Scrapefly rate limit exceeded")
            return False

        response.raise_for_status()
        logger.info("✓ Scrapefly connection successful!")
        return True

    except Exception as e:
        logger.error(f"✗ Scrapefly connection failed: {e}")
        return False


def main():
    """Main scraping function"""
    logger.info("=" * 60)
    logger.info("BNN.in.th High-Value Deals Scraper (Scrapefly)")
    logger.info("=" * 60)
    logger.info(f"Scrape mode: {SCRAPE_MODE}")
    logger.info(f"Minimum discount: {MIN_DISCOUNT_PERCENT}%")
    logger.info(f"Product filtering: High-value electronics only")
    logger.info(f"Exclude accessories: {EXCLUDE_ACCESSORIES}")
    logger.info(f"Stock filter: in_stock=true (URL parameter)")
    logger.info(f"Categories to scrape: {len(CATEGORIES)}")
    if MAX_PAGES_TO_SCRAPE is None:
        logger.info(f"Pages to scrape: ALL available pages")
    else:
        logger.info(f"Max pages to scrape: {MAX_PAGES_TO_SCRAPE}")
    logger.info("=" * 60)

    # Test Scrapefly connection
    if not test_scrapefly_connection():
        logger.error("Scrapefly connection failed. Please check your API key.")
        return

    # Estimate time for scraping
    estimated_pages = 324  # Based on your observation
    estimated_time_minutes = (estimated_pages * REQUEST_DELAY) / 60
    logger.info(f"\n⏱ Estimated time for ~{estimated_pages} pages: {estimated_time_minutes:.1f} minutes")
    logger.info(f"💡 Progress will be saved every {SAVE_PROGRESS_EVERY} pages")
    logger.info("=" * 60 + "\n")

    all_products = []

    # Scrape each category
    for category_name, base_url in CATEGORIES.items():
        products = scrape_category(category_name, base_url)
        all_products.extend(products)
        time.sleep(REQUEST_DELAY)  # Delay between categories

    # Remove duplicates based on product URL
    unique_products = {}
    for product in all_products:
        url = product['product_url']
        if url not in unique_products:
            unique_products[url] = product

    all_products = list(unique_products.values())

    # Sort by discount percentage (highest first)
    all_products.sort(key=lambda x: x['discount_percent'], reverse=True)

    # Categorize by discount tiers
    discount_tiers = categorize_by_discount(all_products)

    # Prepare output
    output = {
        'scrape_info': {
            'total_products': len(all_products),
            'categories_scraped': list(CATEGORIES.keys()),
            'min_discount_percent': MIN_DISCOUNT_PERCENT,
            'scraping_service': 'Scrapefly',
            'stock_filter': 'in_stock=true (URL parameter)',
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        },
        'discount_tiers': {
            tier: len(products) for tier, products in discount_tiers.items()
        },
        'products': all_products,
        'products_by_tier': discount_tiers
    }

    # Save to JSON file
    output_file = 'bnn_high_value_deals.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # Print summary
    logger.info("\n" + "=" * 60)
    logger.info("SCRAPING COMPLETE!")
    logger.info("=" * 60)
    logger.info(f"Total products found: {len(all_products)}")
    logger.info(f"Output saved to: {output_file}")
    logger.info("\nDiscount Tier Breakdown:")
    for tier, products in discount_tiers.items():
        logger.info(f"  {tier}: {len(products)} products")

    if all_products:
        logger.info("\nTop 5 Deals:")
        for i, product in enumerate(all_products[:5], 1):
            logger.info(f"  {i}. {product['name']}")
            logger.info(f"     {product['discount_percent']}% off - Save ฿{product['save_price']:,.0f}")
            logger.info(f"     {product['product_url']}")


if __name__ == "__main__":
    main()

from typing import List, Dict
from datetime import datetime


def scrape_bnn() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from BNN.in.th
    """
    all_products = []

    for category_name, base_url in CATEGORIES.items():
        products = scrape_category(category_name, base_url)
        all_products.extend(products)
        time.sleep(REQUEST_DELAY)

    # Remove duplicates based on product URL
    unique_products = {}
    for product in all_products:
        url = product['product_url']
        if url not in unique_products:
            unique_products[url] = product

    all_products = list(unique_products.values())
    all_products.sort(key=lambda x: x['discount_percent'], reverse=True)

    # Standardize deal format
    deals = []
    for deal in all_products:
        standardized = {
            'site': 'BNN.in.th',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('sale_price') or deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('save_price', 0)),
            'url': deal.get('url') or deal.get('product_url', ''),
            'image': deal.get('image') or deal.get('thumbnail') or deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'in_stock': deal.get('in_stock', True),
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    return deals
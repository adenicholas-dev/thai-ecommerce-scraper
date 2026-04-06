#!/usr/bin/env python3
"""
ToyCentral-TH.com Discounted Toys Scraper (Enhanced API Version)
Scrapes all toys with ANY discount (1% to 100%) from all categories and subcategories
Uses the actual API endpoint that the website uses
WITH PROGRESS TRACKING
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import logging
from typing import List, Dict, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ToyCentral API Configuration
API_BASE_URL = "https://tc-th-api.handelnine.tech/api/custom/products"

# Base category URLs (we'll extract taxon IDs and subcategories from these)
BASE_CATEGORIES = {
    "Toy Figures and Dolls": "https://toyscentral-th.com/toy-figures-and-dolls",
    "Novelty": "https://toyscentral-th.com/novelty",
    "Games": "https://toyscentral-th.com/games",
    "Learning": "https://toyscentral-th.com/learning",
    "Outdoor": "https://toyscentral-th.com/outdoor",
    "Baby and Toddler": "https://toyscentral-th.com/baby-and-toddler",
    "Toys and Games": "https://toyscentral-th.com/toys-and-games"
}

# Scraping Configuration
MIN_DISCOUNT_PERCENT = 1  # Minimum 1% discount (any discount)
REQUEST_DELAY = 2  # Delay between requests in seconds
PRODUCTS_PER_PAGE = 48  # Number of products per API page
INCLUDE_SUBCATEGORIES = True  # Set to False to only scrape main categories


def extract_category_info(url: str) -> Optional[Tuple[str, str, List[Tuple[str, str]]]]:
    """
    Extract category taxon ID and subcategories from category page

    Args:
        url: Category page URL

    Returns:
        Tuple of (category_name, taxon_id, [(subcat_name, subcat_id), ...]) or None
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find __NEXT_DATA__ script tag
        script_tag = soup.find('script', {'id': '__NEXT_DATA__'})

        if not script_tag:
            return None

        json_data = json.loads(script_tag.string)

        # Extract category info from the page props
        page_props = json_data.get('props', {}).get('pageProps', {})

        # Get current category
        current_category = page_props.get('currentCategory', {})

        if not current_category:
            return None

        category_name = current_category.get('name', 'Unknown')
        taxon_id = current_category.get('id')

        if not taxon_id:
            return None

        # Extract subcategories
        subcategories = []
        dropdown_items = current_category.get('dropDownItems', [])

        for item in dropdown_items:
            subcat_name = item.get('name')
            subcat_id = item.get('id')
            if subcat_name and subcat_id:
                subcategories.append((subcat_name, subcat_id))

        return (category_name, taxon_id, subcategories)

    except Exception as e:
        return None


def fetch_products_from_api(taxon_id: str, page: int = 1) -> Optional[Dict]:
    """
    Fetch products from the ToyCentral API

    Args:
        taxon_id: Category taxon ID
        page: Page number

    Returns:
        API response data or None
    """
    try:
        params = {
            'include': 'variants,images,default_variant,product_properties',
            'filter[taxons]': taxon_id,
            'page': str(page),
            'per_page': str(PRODUCTS_PER_PAGE),
            'sort': '-updated_at'
        }

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/vnd.api+json'
        }

        response = requests.get(API_BASE_URL, params=params, headers=headers, timeout=30)
        response.raise_for_status()

        data = response.json()

        return data

    except Exception as e:
        return None


def extract_product_from_api_data(product_data: Dict, included_data: List[Dict], category: str) -> Optional[Dict]:
    """
    Extract product information from API response

    Args:
        product_data: Product data from API
        included_data: Included relationships data
        category: Category name

    Returns:
        Product dictionary or None
    """
    try:
        # Extract basic attributes
        attrs = product_data.get('attributes', {})
        product_id = product_data.get('id', 'N/A')
        name = attrs.get('name', 'N/A')
        description = attrs.get('description', '')
        slug = attrs.get('slug', '')
        available_on = attrs.get('available_on', '')

        # Get default variant data
        relationships = product_data.get('relationships', {})
        default_variant_ref = relationships.get('default_variant', {}).get('data', {})
        default_variant_id = default_variant_ref.get('id')

        # Find the default variant in included data
        default_variant = None
        for item in included_data:
            if item.get('type') == 'variant' and item.get('id') == default_variant_id:
                default_variant = item
                break

        if not default_variant:
            return None

        variant_attrs = default_variant.get('attributes', {})

        # Extract prices
        price = variant_attrs.get('price', '0')
        compare_at_price = variant_attrs.get('compare_at_price')
        currency = variant_attrs.get('currency', 'THB')
        sku = variant_attrs.get('sku', 'N/A')
        is_in_stock = variant_attrs.get('in_stock', False)

        # Convert prices to float
        try:
            current_price = float(price)
            original_price = float(compare_at_price) if compare_at_price else None
        except (ValueError, TypeError):
            return None

        # Calculate discount
        if original_price and original_price > current_price:
            discount_amount = original_price - current_price
            discount_percent = (discount_amount / original_price) * 100
        else:
            # No discount, filter out
            return None

        # Filter by minimum discount
        if discount_percent < MIN_DISCOUNT_PERCENT:
            return None

        # Extract brand from product properties
        brand = 'N/A'
        product_properties_ref = relationships.get('product_properties', {}).get('data', [])
        for prop_ref in product_properties_ref:
            prop_id = prop_ref.get('id')
            for item in included_data:
                if item.get('type') == 'product_property' and item.get('id') == prop_id:
                    prop_attrs = item.get('attributes', {})
                    if prop_attrs.get('property_name') == 'brand':
                        brand = prop_attrs.get('value', 'N/A')
                        break

        # Extract images
        images = []
        images_ref = relationships.get('images', {}).get('data', [])
        for img_ref in images_ref:
            img_id = img_ref.get('id')
            for item in included_data:
                if item.get('type') == 'image' and item.get('id') == img_id:
                    img_attrs = item.get('attributes', {})
                    img_url = img_attrs.get('original_url') or img_attrs.get('product_url')
                    if img_url:
                        images.append(img_url)
                        break

        # Product URL
        product_url = f"https://toyscentral-th.com/{slug}"

        # Create product dictionary
        product = {
            'site': 'ToyCentral-TH.com',  # ✅ FIX: Added
            'id': product_id,
            'name': name,
            'brand': brand,
            'sku': sku,
            'current_price': current_price,
            'original_price': original_price,
            'discount_amount': round(discount_amount, 2),
            'discount_percent': round(discount_percent, 2),
            'currency': currency,
            'is_in_stock': is_in_stock,
            'images': images,
            'image_url': images[0] if images else '',
            'product_url': product_url,
            'category': category,
            'available_on': available_on,
            'description': description[:200] + '...' if len(description) > 200 else description
        }

        return product

    except Exception as e:
        return None


def scrape_taxon(taxon_id: str, category_name: str) -> List[Dict]:
    """
    Scrape all discounted products from a specific taxon (category or subcategory)

    Args:
        taxon_id: Taxon ID to scrape
        category_name: Display name for this taxon

    Returns:
        List of discounted products
    """
    all_products = []
    page = 1

    while True:
        api_data = fetch_products_from_api(taxon_id, page)

        if not api_data:
            break

        products_data = api_data.get('data', [])
        included_data = api_data.get('included', [])

        if not products_data:
            break

        # Get total count
        meta = api_data.get('meta', {})
        total_count = meta.get('total_count', 0)

        # Extract products
        page_discounted = 0
        for product_data in products_data:
            product = extract_product_from_api_data(product_data, included_data, category_name)
            if product:
                all_products.append(product)
                page_discounted += 1

        # Show progress - matching other scrapers format
        print(f"      Page {page:3d} - Found: {page_discounted:3d} deals | Total: {len(all_products):4d} deals")

        # Check if there are more pages
        if len(products_data) < PRODUCTS_PER_PAGE:
            break

        page += 1
        time.sleep(0.5)  # Small delay between pages

    return all_products


def scrape_category(category_name: str, url: str, idx: int, total: int) -> List[Dict]:
    """
    Scrape all discounted products from a category and its subcategories

    Args:
        category_name: Category name
        url: Category URL
        idx: Category index
        total: Total categories

    Returns:
        List of discounted products
    """
    print(f"\n{'═' * 70}")
    print(f"📦 CATEGORY [{idx}/{total}]: {category_name.upper()}")
    print(f"{'═' * 70}\n")

    # Extract category info
    print(f"   Fetching category info...")
    category_info = extract_category_info(url)

    if not category_info:
        print(f"   ❌ Failed to get category info")
        return []

    cat_name, taxon_id, subcategories = category_info
    print(f"   ✓ Found category: '{cat_name}' (ID: {taxon_id})")
    if subcategories:
        print(f"   ✓ {len(subcategories)} subcategories found\n")

    all_products = []

    # Scrape main category
    print(f"   📂 Scraping main category '{cat_name}'...")
    products = scrape_taxon(taxon_id, cat_name)
    all_products.extend(products)
    print(f"\n   ✓ Main category complete: {len(products)} deals")

    # Scrape subcategories if enabled
    if INCLUDE_SUBCATEGORIES and subcategories:
        print(f"\n   📂 Scraping {len(subcategories)} subcategories...")

        for sub_idx, (subcat_name, subcat_id) in enumerate(subcategories, 1):
            print(f"\n      Subcategory [{sub_idx}/{len(subcategories)}]: {subcat_name}")
            subcat_products = scrape_taxon(subcat_id, f"{cat_name} > {subcat_name}")
            all_products.extend(subcat_products)
            print(f"      ✓ {len(subcat_products)} deals")
            time.sleep(1)  # Delay between subcategories

    print(f"\n   ✅ Category complete: {len(all_products)} deals")
    return all_products


def categorize_by_discount(products: List[Dict]) -> Dict:
    """
    Categorize products by discount tiers

    Args:
        products: List of products

    Returns:
        Dictionary with discount tier categories
    """
    tiers = {
        '1-25%': [],
        '25-50%': [],
        '50-75%': [],
        '75%+': []
    }

    for product in products:
        discount = product['discount_percent']

        if 1 <= discount < 25:
            tiers['1-25%'].append(product)
        elif 25 <= discount < 50:
            tiers['25-50%'].append(product)
        elif 50 <= discount < 75:
            tiers['50-75%'].append(product)
        elif discount >= 75:
            tiers['75%+'].append(product)

    return tiers


def main():
    """Main scraping function"""
    print(f"\n{'=' * 70}")
    print("🛒 TOYSCENTRAL-TH.COM SCRAPER - DISCOUNTED TOYS")
    print(f"{'=' * 70}")
    print(f"   Minimum discount: {MIN_DISCOUNT_PERCENT}%")
    print(f"   Product filtering: ANY discounted toy (1% to 100%)")
    print(f"   Main categories: {len(BASE_CATEGORIES)}")
    print(f"   Include subcategories: {INCLUDE_SUBCATEGORIES}")
    print(f"{'=' * 70}\n")

    all_products = []

    # Scrape each category
    total_cats = len(BASE_CATEGORIES)
    for idx, (category_name, url) in enumerate(BASE_CATEGORIES.items(), 1):
        products = scrape_category(category_name, url, idx, total_cats)
        all_products.extend(products)

        # Show running total
        print(f"\n   📊 Running total: {len(all_products):,} deals\n")

        time.sleep(REQUEST_DELAY)  # Delay between categories

    # Remove duplicates based on product ID
    unique_products = {}
    for product in all_products:
        product_id = product['id']
        if product_id not in unique_products:
            unique_products[product_id] = product
        else:
            # Keep the one with higher discount
            if product['discount_percent'] > unique_products[product_id]['discount_percent']:
                unique_products[product_id] = product

    all_products = list(unique_products.values())

    # Sort by discount percentage (highest first)
    all_products.sort(key=lambda x: x['discount_percent'], reverse=True)

    # Categorize by discount tiers
    discount_tiers = categorize_by_discount(all_products)

    # Prepare output
    output = {
        'scrape_info': {
            'total_products': len(all_products),
            'categories_scraped': list(BASE_CATEGORIES.keys()),
            'min_discount_percent': MIN_DISCOUNT_PERCENT,
            'include_subcategories': INCLUDE_SUBCATEGORIES,
            'scraping_method': 'Direct API',
            'website': 'ToyCentral-TH.com',
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
        },
        'discount_tiers': {
            tier: len(products) for tier, products in discount_tiers.items()
        },
        'products': all_products,
        'products_by_tier': discount_tiers
    }

    # Save to JSON file
    output_file = 'toyscentral_discounted_toys.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # Print summary
    print(f"\n{'=' * 70}")
    print("✅ SCRAPING COMPLETE")
    print(f"{'=' * 70}")
    print(f"   Total discounted products found: {len(all_products):,}")
    print(f"   Output saved to: {output_file}")
    print(f"\n   Discount Tier Breakdown:")
    for tier, products in discount_tiers.items():
        print(f"      {tier}: {len(products)} products")
    print(f"{'=' * 70}\n")

    if all_products:
        print("\n🏆 TOP 10 DEALS:")
        print("=" * 70)
        for i, product in enumerate(all_products[:10], 1):
            print(f"\n{i}. {product['name']}")
            print(f"   Category: {product['category']}")
            print(f"   Brand: {product['brand']}")
            print(f"   {product['discount_percent']:.1f}% off - Save ฿{product['discount_amount']:,.2f}")
            print(f"   ฿{product['original_price']:,.2f} → ฿{product['current_price']:,.2f}")
            print(f"   In Stock: {'Yes' if product['is_in_stock'] else 'No'}")
            print(f"   {product['product_url']}")
    else:
        print("\n⚠️  No discounted products found.")


if __name__ == "__main__":
    main()

from typing import List, Dict
from datetime import datetime


def scrape_toyscentral() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from ToyCentral-TH.com
    """
    all_products = []
    total_cats = len(BASE_CATEGORIES)

    for idx, (category_name, url) in enumerate(BASE_CATEGORIES.items(), 1):
        products = scrape_category(category_name, url, idx, total_cats)
        all_products.extend(products)
        time.sleep(REQUEST_DELAY)

    # Remove duplicates
    unique_products = {}
    for product in all_products:
        product_id = product['id']
        if product_id not in unique_products:
            unique_products[product_id] = product

    all_products = list(unique_products.values())
    all_products.sort(key=lambda x: x['discount_percent'], reverse=True)

    # Standardize deal format
    deals = []
    for deal in all_products:
        standardized = {
            'site': 'ToyCentral-TH.com',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('sale_price') or deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('discount_amount', 0)),
            'url': deal.get('url') or deal.get('product_url', ''),
            'image': deal.get('image') or deal.get('thumbnail') or deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    return deals
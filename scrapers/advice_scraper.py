#!/usr/bin/env python3
"""
Advice.co.th API Scraper - ADAPTED FOR MASTER SCRAPER WITH PROGRESS
====================================================================
"""

import requests
import json
import time
from datetime import datetime
from typing import List, Dict, Optional
import re

# ============================================================================
# 🔑 SCRAPFLY API KEY
# ============================================================================
import os
SCRAPFLY_API_KEY = os.getenv("SCRAPFLY_API_KEY", "your-scrapfly-api-key")


# ============================================================================


class AdviceAPIScraper:
    def __init__(self):
        """Initialize API scraper"""
        self.base_url = "https://prodbackadvice.advice.in.th/api/v1.0.0/product/get"
        self.products = []
        self.min_discount = 1  # Lower threshold to catch more deals
        self.min_price = 500  # ✅ FIXED

        self.bearer_token = None
        self.scrapfly_api_key = SCRAPFLY_API_KEY

        self.base_headers = {
            'accept': 'application/json',
            'content-type': 'application/json',
            'origin': 'https://www.advice.co.th',
            'referer': 'https://www.advice.co.th/',
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        }

        self.categories = {
            'notebooks': 'notebooks',
            'apple-product': 'apple-product',
            'smartphone-tablet': 'smartphone-tablet',
            'desktop-pc-server': 'desktop-pc-server',
            'comset': 'comset',
            'monitor-จอคอม': 'monitor-จอคอม',
            'other-gaming-accessoies': 'other-gaming-accessoies',
            'ups': 'ups',
            'printer-scanner-fax': 'printer-scanner-fax',
            'consumer-electronics': 'consumer-electronics',
            'projector-presentation-tools': 'projector-presentation-tools',
        }

        self.include_keywords = [
            'iphone', 'samsung', 'galaxy', 'xiaomi', 'oppo', 'vivo', 'realme',
            'smartphone', 'phone', 'mobile',
            'motorola', 'nokia', 'oneplus', 'pixel', 'huawei', 'honor',
            'tablet', 'ipad',
            'laptop', 'notebook', 'macbook', 'chromebook',
            'smartwatch', 'watch',
            'headphones', 'earbuds', 'airpods',
            'camera', 'gopro', 'drone',
            'tv', 'television', 'monitor',
            'console', 'playstation', 'xbox', 'nintendo',
            'router', 'projector',
        ]

        self.exclude_keywords = [
            'case', 'cover', 'shell', 'bumper',
            'cable', 'charger', 'adapter',
            'screen protector', 'tempered glass',
            'stylus', 'pen',
            'strap', 'band',
            'power bank',
            'memory card', 'sd card',
            'mount', 'stand', 'holder',
        ]

    def get_token_with_scrapfly(self) -> Optional[str]:
        """Get user_token from advice.co.th using Scrapfly"""
        print("\n🔄 Fetching token via Scrapfly...")

        try:
            response = requests.get(
                'https://api.scrapfly.io/scrape',
                params={
                    'key': self.scrapfly_api_key,
                    'url': 'https://www.advice.co.th',
                    'asp': 'true',
                    'render_js': 'true',
                    'rendering_wait': '3000',
                    'country': 'th',
                    'format': 'json',
                },
                timeout=60
            )

            if response.status_code == 200:
                data = response.json()
                result = data.get('result', {})
                cookies = result.get('cookies', [])

                for cookie in cookies:
                    if cookie.get('name') == 'user_token':
                        token = cookie.get('value')
                        print(f"   ✅ Token obtained!")
                        return token

        except Exception as e:
            print(f"   ❌ Error: {e}")

        print("\n❌ Failed to get token")
        return None

    def ensure_valid_token(self) -> bool:
        """Ensure we have a valid bearer token"""
        if not self.bearer_token:
            self.bearer_token = self.get_token_with_scrapfly()
            if not self.bearer_token:
                return False
            self.base_headers['authorization'] = f'Bearer {self.bearer_token}'
        return True

    def refresh_token(self):
        """Force refresh the token"""
        print("\n🔄 Token expired, fetching new token...")
        self.bearer_token = None
        return self.ensure_valid_token()

    def is_high_value_electronics(self, title: str, brand: str, price: float) -> bool:
        """Check if product is high-value electronics"""
        combined_text = f"{title} {brand}".lower()

        # First check excludes
        for exclude in self.exclude_keywords:
            if exclude.lower() in combined_text:
                return False

        # Then check includes
        for include in self.include_keywords:
            if include.lower() in combined_text:
                return True

        # High price items probably worth including
        if price >= 5000:
            return True

        return False

    def extract_price(self, price_value) -> float:
        """Extract numeric price"""
        try:
            if isinstance(price_value, (int, float)):
                return float(price_value)
            if isinstance(price_value, str):
                price_clean = re.sub(r'[^\d.]', '', price_value.strip())
                return float(price_clean) if price_clean else 0
            return 0
        except:
            return 0

    def calculate_discount(self, original_price: float, sale_price: float) -> float:
        """Calculate discount percentage"""
        if original_price > sale_price and original_price > 0:
            return round(((original_price - sale_price) / original_price) * 100, 2)
        return 0

    def categorize_discount(self, discount: float) -> str:
        """Categorize discount tier"""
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
        elif discount >= 5:
            return "📌 Decent (5-9%)"
        elif discount > 0:
            return "💵 Small (1-4%)"
        else:
            return "💵 No Discount"

    def extract_products_from_response(self, data: dict) -> List[Dict]:
        """Extract products from the nested API response structure"""
        all_products = []

        try:
            products_dict = data.get('data', {}).get('product', {})

            if not isinstance(products_dict, dict):
                return all_products

            for category_key, category_data in products_dict.items():
                if not isinstance(category_data, dict):
                    continue

                nested_products = category_data.get('product', [])

                if isinstance(nested_products, list):
                    for product_data in nested_products:
                        if isinstance(product_data, dict) and 'product' in product_data:
                            all_products.append(product_data)

                elif isinstance(nested_products, dict):
                    for product_id, product_data in nested_products.items():
                        if isinstance(product_data, dict) and 'product' in product_data:
                            all_products.append(product_data)

        except Exception as e:
            print(f"   ❌ Error extracting products: {e}")

        return all_products

    def scrape_category(self, category_name: str, category_slug: str, idx: int, total: int) -> List[Dict]:
        """Scrape category with progress tracking"""
        print(f"\n   {'─' * 70}")
        print(f"   📂 Category [{idx}/{total}]: {category_name.upper()}")
        print(f"   {'─' * 70}")

        all_products_raw = []
        skip = 0
        take = 100
        max_iterations = 50

        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            payload = {
                "category": category_slug,
                "category_sub": "",
                "product": "",
                "keyword": "",
                "take": take,
                "skip": skip,
                "refSearch": "",
                "page": "product",
                "arr_filter_brand": [],
                "arr_filter_cate": [],
                "addView": False
            }

            try:
                response = requests.post(
                    self.base_url,
                    headers=self.base_headers,
                    json=payload,
                    timeout=30
                )

                if response.status_code == 200:
                    data = response.json()
                    batch_products = self.extract_products_from_response(data)

                    if not batch_products:
                        break

                    all_products_raw.extend(batch_products)
                    print(f"      Batch {iteration:3d} - +{len(batch_products):3d} products | "
                          f"Total scraped: {len(all_products_raw):,}", end='\r')

                    if len(batch_products) < take:
                        break

                    skip += take
                    time.sleep(0.2)

                elif response.status_code == 401:
                    if self.refresh_token():
                        continue
                    else:
                        break
                else:
                    print(f"\n      ❌ API error: HTTP {response.status_code}")
                    break

            except Exception as e:
                print(f"\n      ❌ Error: {e}")
                break

        print(f"\n      ✅ Scraped {len(all_products_raw):,} products")

        # Process and filter
        valid_products = []
        stats = {'price': 0, 'discount': 0, 'keywords': 0, 'out_of_stock': 0}

        for item in all_products_raw:
            result = self.extract_product_details(item, category_name)

            if isinstance(result, str) and result in stats:
                stats[result] += 1
            elif isinstance(result, dict):
                valid_products.append(result)

        print(f"      💎 Found {len(valid_products):,} deals")
        print(
            f"      Filtered: price={stats['price']:,}, discount={stats['discount']:,}, keywords={stats['keywords']:,}, out_of_stock={stats['out_of_stock']:,}")

        return valid_products

    def extract_product_details(self, item: Dict, category_name: str):
        """Extract product details"""
        try:
            title = item.get('product', '').strip()
            brand = item.get('brand', '').strip()

            if not title:
                return None

            original_price = self.extract_price(item.get('price_srp', 0))
            sale_price = self.extract_price(item.get('price_sale', 0))

            if sale_price == 0:
                sale_price = original_price

            if original_price == 0 or original_price < sale_price:
                original_price = sale_price

            if sale_price < self.min_price:
                return "price"

            # ✅ FIX: Check stock from API
            stock_qty = item.get('qty', 0)
            in_stock = stock_qty > 0 if stock_qty else True

            # Skip if out of stock
            if not in_stock:
                return "out_of_stock"

            discount = self.calculate_discount(original_price, sale_price)

            if discount < self.min_discount:
                return "discount"

            if not self.is_high_value_electronics(title, brand, sale_price):
                return "keywords"

            sku = item.get('code', '')
            product_url = item.get('product_url', '').strip()

            if product_url:
                if product_url.startswith('/'):
                    product_url = product_url[1:]
                url = f"https://www.advice.co.th/{product_url}"
            else:
                url = ""

            image_url = item.get('pic_url', '')
            savings = original_price - sale_price

            return {
                'site': 'Advice.co.th',
                'title': title,
                'brand': brand,
                'category': category_name,
                'original_price': round(original_price, 2),
                'sale_price': round(sale_price, 2),
                'discount_percent': discount,
                'discount_tier': self.categorize_discount(discount),
                'savings': round(savings, 2),
                'currency': 'THB',
                'sku': sku,
                'url': url,
                'thumbnail': image_url,
                'rating': 0,
                'in_stock': in_stock,  # ✅ FIX: Added
                'scraped_at': datetime.now().isoformat()
            }

        except Exception as e:
            return None

    def scrape(self):
        """Main scraping function with progress tracking"""
        print(f"\n{'=' * 70}")
        print("🛒 ADVICE.CO.TH DEAL FINDER")
        print(f"{'=' * 70}")
        print(f"   Min discount: {self.min_discount}% | Min price: ฿{self.min_price:,}")
        print(f"   Categories: {len(self.categories)}")
        print(f"{'=' * 70}")

        if not self.ensure_valid_token():
            return []

        all_products = []
        total_cats = len(self.categories)

        for idx, (category_name, category_slug) in enumerate(self.categories.items(), 1):
            products = self.scrape_category(category_name, category_slug, idx, total_cats)
            all_products.extend(products)
            print(f"\n   📊 Running total: {len(all_products):,} deals")

        all_products.sort(key=lambda x: x['discount_percent'], reverse=True)
        self.products = all_products

        print(f"\n{'=' * 70}")
        print(f"✅ SCRAPING COMPLETE")
        print(f"{'=' * 70}")
        print(f"   Total deals found: {len(all_products):,}")
        print(f"{'=' * 70}\n")

        if all_products:
            self.print_summary()

        return all_products

    def print_summary(self):
        """Print summary"""
        if not self.products:
            return

        print(f"\n{'=' * 70}")
        print("📊 DISCOUNT BREAKDOWN")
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
            "📌 Decent (5-9%)",
            "💵 Small (1-4%)",
        ]

        for tier in tier_order:
            count = tiers.get(tier, 0)
            if count > 0:
                pct = (count / len(self.products) * 100)
                print(f"   {tier:30s}: {count:5,d} ({pct:5.1f}%)")

        print(f"\n{'=' * 70}")
        print("🏆 TOP 30 DEALS")
        print(f"{'=' * 70}\n")

        for i, product in enumerate(self.products[:30], 1):
            title = product['title'][:60]
            print(f"{i:2d}. [{product['discount_percent']:.0f}% OFF] {title}")
            print(
                f"    ฿{product['original_price']:>8,.0f} → ฿{product['sale_price']:>8,.0f} (Save ฿{product['savings']:,.0f})")
            if product.get('url'):
                print(f"    🔗 {product['url']}")
            print()

    def save_to_json(self, filename: str = None):
        """Save to JSON"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"advice_deals_{timestamp}.json"

        output_data = {
            'scrape_info': {
                'scraped_at': datetime.now().isoformat(),
                'total_deals': len(self.products),
                'min_discount': self.min_discount,
                'min_price': self.min_price,
                'source': 'advice.co.th',
                'method': 'api_scraper'
            },
            'products': self.products
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        print(f"💾 Saved: {filename}")
        return filename


def main():
    """Main execution"""
    try:
        scraper = AdviceAPIScraper()
        products = scraper.scrape()

        if products:
            scraper.save_to_json()
            print(f"\n🎉 Success! {len(products):,} deals found")
        else:
            print("\n⚠️  No deals found matching criteria")

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()


# ============================================================================
# ENTRY POINT FOR MASTER SCRAPER
# ============================================================================
def scrape_advice() -> List[Dict]:
    """
    Entry point for master scraper
    Returns list of deals from Advice.co.th
    """
    print("🛍️  Scraping Advice.co.th...")

    scraper = AdviceAPIScraper()
    scraper.scrape()

    # Standardize deal format
    deals = []
    for deal in scraper.products:
        standardized = {
            'site': 'Advice.co.th',
            'name': deal.get('name') or deal.get('title', ''),
            'brand': deal.get('brand', ''),
            'original_price': float(deal.get('original_price', 0)),
            'sale_price': float(deal.get('sale_price') or deal.get('current_price', 0)),
            'discount_percent': float(deal.get('discount_percent', 0)),
            'savings': float(deal.get('savings', 0)),
            'url': deal.get('url') or deal.get('product_url', ''),
            'image': deal.get('image') or deal.get('thumbnail') or deal.get('image_url', ''),
            'category': deal.get('category', ''),
            'scraped_at': deal.get('scraped_at', datetime.now().isoformat())
        }
        deals.append(standardized)

    print(f"   ✅ Found {len(deals)} deals")
    return deals
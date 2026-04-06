#!/usr/bin/env python3
"""
Data Cleaner - Remove Trash Products & Fix Data Issues (FIXED VERSION)
=======================================================================
FIXES:
1. Uses correct min_price from GLOBAL_FILTERS (was hardcoded to 2000)
2. More lenient name validation (less aggressive filtering)
3. Better handling of title vs name field
"""

from typing import List, Dict
import re
from config import GLOBAL_FILTERS


class DataCleaner:
    """Clean and validate scraped deal data"""

    def __init__(self):
        """Initialize data cleaner with statistics tracking"""
        self.stats = {
            'total_input': 0,
            'total_output': 0,
            'removed_out_of_stock': 0,
            'removed_missing_site': 0,
            'removed_malformed_name': 0,
            'removed_price_as_name': 0,  # ✅ FIX: Added
            'removed_invalid_discount': 0,
            'removed_below_min_price': 0,
            'removed_above_max_discount': 0,
            'removed_excluded_category': 0,
            'removed_excluded_keyword': 0,
            'removed_missing_url': 0,
            'removed_duplicate': 0,
        }

        # Track seen products to remove duplicates
        self.seen_products = set()

    def clean_deals(self, deals: List[Dict]) -> List[Dict]:
        """
        Clean and filter deals

        Args:
            deals: List of raw deal dictionaries

        Returns:
            List of cleaned deal dictionaries
        """
        self.stats['total_input'] = len(deals)
        print(f"\n🧹 Starting data cleaning...")
        print(f"   Input deals: {len(deals):,}")

        cleaned = []

        for deal in deals:
            # Apply all filters
            if self._should_keep_deal(deal):
                cleaned_deal = self._clean_deal_data(deal)
                cleaned.append(cleaned_deal)

        self.stats['total_output'] = len(cleaned)

        print(f"   Output deals: {len(cleaned):,}")
        print(
            f"   Removed: {self.stats['total_input'] - self.stats['total_output']:,} ({((self.stats['total_input'] - self.stats['total_output']) / self.stats['total_input'] * 100):.1f}%)")

        return cleaned

    def _should_keep_deal(self, deal: Dict) -> bool:
        """
        Check if a deal should be kept based on all filters

        Args:
            deal: Deal dictionary

        Returns:
            True if deal should be kept
        """
        # 1. Check for missing/invalid site
        if not deal.get('site') or deal.get('site', '').strip() == '':
            self.stats['removed_missing_site'] += 1
            return False

        # 2. Check for missing/malformed name (MORE LENIENT NOW)
        # Try 'name' first, then 'title' as fallback
        name = deal.get('name', '').strip()
        if not name:
            name = deal.get('title', '').strip()

        # Only reject if name is truly empty or obviously malformed
        if not name or len(name) < 3:
            self.stats['removed_malformed_name'] += 1
            return False

        # 3. Check for missing URL (CRITICAL - Ross complained about this)
        url = deal.get('url', '').strip()
        if not url or url == 'N/A' or not url.startswith('http'):
            self.stats['removed_missing_url'] += 1
            return False

        # 4. Check stock status
        if deal.get('in_stock') == False or deal.get('stock_status') == 'out_of_stock':
            self.stats['removed_out_of_stock'] += 1
            return False

        # ✅ FIX: Name-based stock detection (backup check)
        name_lower = deal.get('name', '').lower()
        stock_keywords = ['out of stock', 'สินค้าหมด', 'sold out', 'หมดแล้ว', 'out-of-stock']
        if any(keyword in name_lower for keyword in stock_keywords):
            self.stats['removed_out_of_stock'] += 1
            return False

        # 5. ✅ FIX: Use correct min_price from GLOBAL_FILTERS (not hardcoded 2000!)
        sale_price = deal.get('sale_price', 0)
        min_price = GLOBAL_FILTERS.get('min_price', 500)  # Default to 500 if not set

        if sale_price < min_price:
            self.stats['removed_below_min_price'] += 1
            return False

        # ✅ FIX: Reject if name looks like price text
        if ('฿' in name or
            name.startswith('$') or
            'save' in name.lower()[:15] or
            re.match(r'^[\d,]+', name)):  # Starts with numbers
            self.stats['removed_price_as_name'] += 1
            return False

        # 6. Check discount percentage range
        discount = deal.get('discount_percent', 0)
        min_discount = GLOBAL_FILTERS.get('min_discount_percent', 20)
        max_discount = GLOBAL_FILTERS.get('max_discount_percent', 90)

        if discount < min_discount:
            self.stats['removed_invalid_discount'] += 1
            return False

        # Remove fake 100% discounts (balloons from 299 to 1 THB)
        if discount > max_discount:
            self.stats['removed_above_max_discount'] += 1
            return False

        # 7. Check excluded categories
        category = deal.get('category', '').lower()
        excluded_categories = GLOBAL_FILTERS.get('exclude_categories', [])

        for excluded in excluded_categories:
            if excluded.lower() in category:
                self.stats['removed_excluded_category'] += 1
                return False

        # 8. Check excluded keywords (MOST IMPORTANT FILTER)
        excluded_keywords = GLOBAL_FILTERS.get('exclude_keywords', [])
        name_lower = name.lower()

        for keyword in excluded_keywords:
            if keyword.lower() in name_lower:
                self.stats['removed_excluded_keyword'] += 1
                return False

        # 9. Check for duplicates (same product from same site)
        product_key = f"{deal.get('site')}:{deal.get('sku', name)}"
        if product_key in self.seen_products:
            self.stats['removed_duplicate'] += 1
            return False

        self.seen_products.add(product_key)

        return True

    def _clean_deal_data(self, deal: Dict) -> Dict:
        """
        Clean individual deal data

        Args:
            deal: Raw deal dictionary

        Returns:
            Cleaned deal dictionary
        """
        cleaned = deal.copy()

        # Clean name (handle both 'name' and 'title' fields)
        if 'name' in cleaned:
            cleaned['name'] = self._clean_text(cleaned['name'])
        elif 'title' in cleaned:
            # Convert 'title' to 'name' for consistency
            cleaned['name'] = self._clean_text(cleaned['title'])
            if 'title' in cleaned:
                del cleaned['title']

        # Clean brand
        if 'brand' in cleaned:
            brand = cleaned['brand']
            if brand in ['N/A', '', None]:
                cleaned['brand'] = 'Unknown'
            else:
                cleaned['brand'] = self._clean_text(brand)

        # Ensure numeric fields are proper numbers
        for field in ['original_price', 'sale_price', 'discount_percent', 'savings']:
            if field in cleaned:
                try:
                    cleaned[field] = float(cleaned[field]) if cleaned[field] else 0
                except:
                    cleaned[field] = 0

        # Round discount to 1 decimal place
        if 'discount_percent' in cleaned:
            cleaned['discount_percent'] = round(cleaned['discount_percent'], 1)

        return cleaned

    def _clean_text(self, text: str) -> str:
        """Clean text field"""
        if not text or text in ['N/A', 'Unknown']:
            return text

        # Remove extra whitespace
        text = ' '.join(text.split())

        # Remove multiple spaces
        text = re.sub(r'\s+', ' ', text)

        return text.strip()

    def get_cleaning_summary(self) -> Dict:
        """Get cleaning statistics summary"""
        return {
            'total_input': self.stats['total_input'],
            'total_output': self.stats['total_output'],
            'total_removed': self.stats['total_input'] - self.stats['total_output'],
            'removal_rate': round(
                (self.stats['total_input'] - self.stats['total_output']) / self.stats['total_input'] * 100, 1) if
            self.stats['total_input'] > 0 else 0,
            'details': {
                'out_of_stock': self.stats['removed_out_of_stock'],
                'missing_site': self.stats['removed_missing_site'],
                'malformed_name': self.stats['removed_malformed_name'],
                'price_as_name': self.stats['removed_price_as_name'],
                'invalid_discount': self.stats['removed_invalid_discount'],
                'below_min_price': self.stats['removed_below_min_price'],
                'above_max_discount': self.stats['removed_above_max_discount'],
                'excluded_category': self.stats['removed_excluded_category'],
                'excluded_keyword': self.stats['removed_excluded_keyword'],
                'missing_url': self.stats['removed_missing_url'],
                'duplicate': self.stats['removed_duplicate'],
            }
        }

    def print_cleaning_summary(self):
        """Print detailed cleaning summary"""
        min_price = GLOBAL_FILTERS.get('min_price', 500)
        max_discount = GLOBAL_FILTERS.get('max_discount_percent', 90)

        print(f"\n{'=' * 80}")
        print(f"🧹 DATA CLEANING SUMMARY")
        print(f"{'=' * 80}")
        print(f"Input Deals:        {self.stats['total_input']:,}")
        print(f"Output Deals:       {self.stats['total_output']:,}")
        print(f"Removed:            {self.stats['total_input'] - self.stats['total_output']:,}")
        print(
            f"Removal Rate:       {((self.stats['total_input'] - self.stats['total_output']) / self.stats['total_input'] * 100):.1f}%" if
            self.stats['total_input'] > 0 else "0%")
        print(f"\nREMOVED BREAKDOWN:")
        print(f"  Below Min Price (฿{min_price}): {self.stats['removed_below_min_price']:,}")
        print(f"  Price Text as Name: {self.stats['removed_price_as_name']:,}")  # ✅ FIX: Added
        print(f"  Excluded Keywords (accessories): {self.stats['removed_excluded_keyword']:,}")
        print(f"  Fake Discounts (>{max_discount}%): {self.stats['removed_above_max_discount']:,}")
        print(f"  Excluded Categories: {self.stats['removed_excluded_category']:,}")
        print(f"  Missing URLs: {self.stats['removed_missing_url']:,}")
        print(f"  Duplicates: {self.stats['removed_duplicate']:,}")
        print(f"  Low Discount: {self.stats['removed_invalid_discount']:,}")
        print(f"  Out of Stock: {self.stats['removed_out_of_stock']:,}")
        print(f"  Malformed Names: {self.stats['removed_malformed_name']:,}")
        print(f"  Missing Site: {self.stats['removed_missing_site']:,}")
        print(f"{'=' * 80}\n")


if __name__ == "__main__":
    # Test the cleaner
    print("Data Cleaner Module - Ready for use")
    print(f"Min Price Filter: ฿{GLOBAL_FILTERS.get('min_price', 500)}")
    print(f"Max Discount Filter: {GLOBAL_FILTERS.get('max_discount_percent', 90)}%")
    print(f"Excluded Keywords: {len(GLOBAL_FILTERS.get('exclude_keywords', []))} keywords")
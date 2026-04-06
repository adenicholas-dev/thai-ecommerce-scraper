#!/usr/bin/env python3
"""
Base Scraper Class
==================
Common functionality for all e-commerce scrapers
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from datetime import datetime
from pathlib import Path
import json
import logging


class BaseScraper(ABC):
    """Base class for all scrapers"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.deals = []
        self.stats = {
            'total_products_checked': 0,
            'total_deals_found': 0,
            'products_with_discount': 0,
            'products_no_discount': 0,
            'filtered_by_keywords': 0,
            'filtered_by_price': 0,
            'filtered_by_discount': 0,
            'errors': 0,
            'start_time': None,
            'end_time': None,
        }
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Setup logger for the scraper"""
        logger = logging.getLogger(self.get_name())
        logger.setLevel(logging.INFO if self.config.get('debug', False) else logging.WARNING)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                f'%(asctime)s - {self.get_name()} - %(levelname)s - %(message)s',
                datefmt='%H:%M:%S'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    @abstractmethod
    def get_name(self) -> str:
        """Return scraper name"""
        pass
    
    @abstractmethod
    def scrape(self) -> List[Dict]:
        """Main scraping logic - must be implemented by child classes"""
        pass
    
    def is_excluded_product(self, name: str) -> bool:
        """Check if product should be excluded based on keywords"""
        name_lower = name.lower()
        exclude_keywords = self.config.get('exclude_keywords', [])
        
        for keyword in exclude_keywords:
            if keyword.lower() in name_lower:
                self.stats['filtered_by_keywords'] += 1
                return True
        return False
    
    def meets_criteria(self, product: Dict) -> bool:
        """Check if product meets filtering criteria"""
        min_price = self.config.get('min_price', 0)
        min_discount = self.config.get('min_discount_percent', 0)
        
        # Check price
        if product.get('sale_price', 0) < min_price:
            self.stats['filtered_by_price'] += 1
            return False
        
        # Check discount
        if product.get('discount_percent', 0) < min_discount:
            self.stats['filtered_by_discount'] += 1
            return False
        
        return True
    
    def standardize_deal(self, deal: Dict) -> Dict:
        """Standardize deal format across all scrapers"""
        return {
            'site': self.get_name(),
            'name': deal.get('name', ''),
            'brand': deal.get('brand', ''),
            'original_price': round(deal.get('original_price', 0), 2),
            'sale_price': round(deal.get('sale_price', 0), 2),
            'discount_percent': round(deal.get('discount_percent', 0), 1),
            'savings': round(deal.get('savings', 0), 2),
            'url': deal.get('url', ''),
            'image': deal.get('image', ''),
            'category': deal.get('category', ''),
            'scraped_at': datetime.now().isoformat()
        }
    
    def run(self) -> Dict:
        """Run the scraper and return results"""
        self.logger.info(f"Starting {self.get_name()} scraper...")
        self.stats['start_time'] = datetime.now()
        
        try:
            raw_deals = self.scrape()
            self.deals = [self.standardize_deal(deal) for deal in raw_deals]
            self.stats['total_deals_found'] = len(self.deals)
            self.logger.info(f"✅ Found {len(self.deals)} deals")
            
        except Exception as e:
            self.logger.error(f"❌ Scraper failed: {e}")
            self.stats['errors'] += 1
            
        finally:
            self.stats['end_time'] = datetime.now()
            duration = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
            self.stats['duration_seconds'] = round(duration, 2)
        
        return {
            'site': self.get_name(),
            'deals': self.deals,
            'stats': self.stats,
            'success': len(self.deals) > 0
        }
    
    def get_stats_summary(self) -> str:
        """Get formatted stats summary"""
        return f"""
{self.get_name()} Stats:
  Products checked: {self.stats['total_products_checked']}
  Deals found: {self.stats['total_deals_found']}
  Duration: {self.stats.get('duration_seconds', 0)}s
  Errors: {self.stats['errors']}
"""

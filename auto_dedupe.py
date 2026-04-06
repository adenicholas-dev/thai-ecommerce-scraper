#!/usr/bin/env python3
"""
AUTO DEDUPE ADD-ON FOR MASTER SCRAPER
======================================
Add this file to your project, then add 2 lines to master_scraper.py

STEP 1: Save this file as: auto_dedupe.py

STEP 2: In your master_scraper.py, add these 2 lines:

   At the top (with other imports):
   >>> from auto_dedupe import AutoDedupe

   In the run_all() method, RIGHT BEFORE saving final results:
   >>> self.all_deals = AutoDedupe().filter_new_deals(self.all_deals)

That's it! Your master scraper will now automatically remove duplicate deals.
"""

import json
import os
import hashlib
from typing import List, Dict
from datetime import datetime


class AutoDedupe:
    """Automatic deduplication - removes deals seen in previous runs"""
    
    def __init__(self, history_file: str = 'deal_history.json'):
        self.history_file = history_file
    
    def create_fingerprint(self, deal: Dict) -> str:
        """Create unique ID for deal"""
        url = deal.get('url', '').strip().lower()
        
        if url:
            return hashlib.md5(url.encode('utf-8')).hexdigest()
        else:
            site = deal.get('site', '').strip().lower()
            name = deal.get('name', '').strip().lower()
            brand = deal.get('brand', '').strip().lower()
            identifier = f"{site}|{name}|{brand}"
            return hashlib.md5(identifier.encode('utf-8')).hexdigest()
    
    def load_history(self) -> set:
        """Load fingerprints from previous run"""
        if not os.path.exists(self.history_file):
            return set()
        
        try:
            with open(self.history_file, 'r') as f:
                data = json.load(f)
            return set(data.get('fingerprints', []))
        except:
            return set()
    
    def save_history(self, deals: List[Dict]):
        """Save current deals as history"""
        fingerprints = [self.create_fingerprint(d) for d in deals]
        
        with open(self.history_file, 'w') as f:
            json.dump({
                'updated_at': datetime.now().isoformat(),
                'count': len(fingerprints),
                'fingerprints': fingerprints
            }, f)
    
    def filter_new_deals(self, all_deals: List[Dict]) -> List[Dict]:
        """
        Main method - removes duplicate deals
        
        Args:
            all_deals: All deals from today's scrape
            
        Returns:
            Only NEW deals (not seen before)
        """
        print(f"\n{'=' * 80}")
        print("🦄 AUTO DEDUPLICATION")
        print(f"{'=' * 80}")
        
        # Load history
        known_fingerprints = self.load_history()
        
        if len(known_fingerprints) == 0:
            print(f"📝 First run - no history found")
            print(f"   All {len(all_deals)} deals will be marked as NEW")
        else:
            print(f"📚 Loaded history: {len(known_fingerprints)} deals from previous run")
        
        # Find new deals
        new_deals = []
        for deal in all_deals:
            fingerprint = self.create_fingerprint(deal)
            if fingerprint not in known_fingerprints:
                new_deals.append(deal)
        
        # Stats
        total = len(all_deals)
        new_count = len(new_deals)
        repeat_count = total - new_count
        
        print(f"\n📊 RESULTS:")
        print(f"   Total deals today:  {total}")
        print(f"   🦄 NEW deals:        {new_count} ({new_count/total*100:.1f}%)")
        print(f"   🔁 Repeats filtered: {repeat_count} ({repeat_count/total*100:.1f}%)")
        
        # Save history for next run
        self.save_history(all_deals)
        print(f"\n💾 History updated with {total} deals for next comparison")
        
        print(f"{'=' * 80}")
        
        # Return only new deals
        return new_deals


# ============================================================================
# HOW TO INTEGRATE WITH MASTER SCRAPER
# ============================================================================
"""
INTEGRATION INSTRUCTIONS:

1. Save this file as: auto_dedupe.py (in same folder as master_scraper.py)

2. Open master_scraper.py

3. Add import at top:
   from auto_dedupe import AutoDedupe

4. In the run_all() method, find this section:
   
   # Clean the data before finalizing
   print(f"\n{'=' * 80}")
   print("🧹 CLEANING DATA")
   print(f"{'=' * 80}")
   print(f"Raw deals collected: {len(self.all_deals)}")
   
   cleaned_deals = self.data_cleaner.clean_deals(self.all_deals)
   
   print(f"Cleaned deals: {len(cleaned_deals)}")
   self.data_cleaner.print_cleaning_summary()
   
   # Replace raw deals with cleaned deals
   self.all_deals = cleaned_deals

5. RIGHT AFTER that section, add these 2 lines:

   # AUTO DEDUPLICATION - Remove deals seen in previous runs
   self.all_deals = AutoDedupe().filter_new_deals(self.all_deals)

6. Done! Your emails will now only contain NEW deals.

EXAMPLE:
--------
Day 1: Scrapes 1,500 deals → All 1,500 are new → Email has 1,500 deals
Day 2: Scrapes 1,400 deals → Only 600 are new  → Email has 600 deals (not 1,400!)
Day 3: Scrapes 1,600 deals → Only 800 are new  → Email has 800 deals

CLIENT ONLY SEES NEW DEALS EVERY DAY!
"""

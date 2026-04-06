#!/usr/bin/env python3
"""
Master Scraper - Unified Entry Point (WITH DATA CLEANING + AUTO DEDUPLICATION)
===============================================================================
✅ Automatic data cleaning
✅ Automatic deduplication (only shows NEW deals each day)
✅ CSV export
"""

import sys
import time
import json
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict
import traceback

# Import configuration
from config import (
    SCRAPERS_CONFIG,
    OUTPUT_CONFIG,
    EXECUTION_CONFIG,
    EMAIL_CONFIG,
    ALERT_THRESHOLDS
)

# Import email notifier
from email_notifier import EmailNotifier

# Import data cleaner
from data_cleaner import DataCleaner

# ✅ ADDED: Import auto deduplication
from auto_dedupe import AutoDedupe


class MasterScraper:
    """Orchestrates all individual scrapers with automatic data cleaning and deduplication"""

    def __init__(self):
        """Initialize master scraper"""
        self.all_deals = []
        self.scraper_results = {}
        self.stats = {
            'start_time': None,
            'end_time': None,
            'duration': None,
            'sites_attempted': 0,
            'sites_successful': 0,
            'sites_failed': 0,
            'total_deals': 0,
            'high_discount_deals': 0,
            'errors': []
        }

        # Setup output directory
        self.output_dir = OUTPUT_CONFIG['base_dir']
        self.output_dir.mkdir(exist_ok=True)

        # Initialize email notifier
        self.email_notifier = EmailNotifier(EMAIL_CONFIG)

        # Initialize data cleaner
        self.data_cleaner = DataCleaner()

        print(f"\n{'=' * 80}")
        print("🚀 MASTER SCRAPER - UNIFIED E-COMMERCE DEAL FINDER")
        print(f"{'=' * 80}")
        print(f"Output Directory: {self.output_dir}")
        print(f"Data Cleaning: ✅ Enabled")
        print(f"Auto Deduplication: ✅ Enabled (only NEW deals)")
        print(f"Email Notifications: {'✅ Enabled' if EMAIL_CONFIG.get('enabled') else '❌ Disabled'}")
        if EMAIL_CONFIG.get('enabled'):
            print(f"Alert Threshold: {EMAIL_CONFIG.get('min_discount_for_alert', 50)}%+ discount")
            print(f"Recipients: {len(EMAIL_CONFIG.get('recipients', []))} email(s)")
        print(f"{'=' * 80}\n")

    def run_scraper(self, scraper_name: str, config: Dict) -> Dict:
        """
        Run a single scraper

        Args:
            scraper_name: Name of the scraper
            config: Scraper configuration

        Returns:
            Dict with results
        """
        if not config.get('enabled', True):
            print(f"⏭️  Skipping {scraper_name} (disabled)")
            return {'success': False, 'deals': [], 'error': 'Disabled'}

        print(f"\n{'─' * 80}")
        print(f"🏪 SCRAPING: {config['name']}")
        print(f"{'─' * 80}")

        start_time = time.time()

        try:
            # Import and run the appropriate scraper based on type
            scraper_type = config.get('type')

            if scraper_type == 'requests':
                deals = self._run_requests_scraper(scraper_name, config)
            elif scraper_type == 'scrapfly' or scraper_type == 'scrapfly_api':
                deals = self._run_scrapfly_scraper(scraper_name, config)
            elif scraper_type == 'scrapfly_async':
                deals = self._run_async_scraper(scraper_name, config)
            elif scraper_type == 'selenium':
                deals = self._run_selenium_scraper(scraper_name, config)
            elif scraper_type == 'direct_api' or scraper_type == 'direct_api_scrapfly':
                deals = self._run_api_scraper(scraper_name, config)
            else:
                print(f"❌ Unknown scraper type: {scraper_type}")
                return {'success': False, 'deals': [], 'error': f'Unknown type: {scraper_type}'}

            duration = time.time() - start_time

            print(f"\n✅ {config['name']} completed in {duration:.1f}s")
            print(f"   Deals found: {len(deals)}")

            # Save individual file if enabled
            if OUTPUT_CONFIG.get('create_individual_files', True):
                self._save_individual_results(scraper_name, deals, config)

            return {
                'success': True,
                'deals': deals,
                'duration': duration,
                'error': None
            }

        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)

            print(f"\n❌ {config['name']} failed after {duration:.1f}s")
            print(f"   Error: {error_msg}")

            if EXECUTION_CONFIG.get('verbose', False):
                print(f"\n{traceback.format_exc()}")

            return {
                'success': False,
                'deals': [],
                'duration': duration,
                'error': error_msg
            }

    def _run_requests_scraper(self, name: str, config: Dict) -> List[Dict]:
        """Run a requests-based scraper"""
        print(f"   Type: HTTP Requests")

        # Import the appropriate scraper class
        if name == 'numchai':
            from scrapers.numchai_scraper import NumchaiScraper
            scraper = NumchaiScraper()
            scraper.run()
            return scraper.all_deals
        elif name == 'homepro':
            from scrapers.homepro_scraper import HomeProScraper
            scraper = HomeProScraper()
            scraper.scrape()
            return scraper.products
        else:
            print(f"   ⚠️  Scraper '{name}' not implemented yet")
            return []

    def _run_scrapfly_scraper(self, name: str, config: Dict) -> List[Dict]:
        """Run a ScrapeFly-based scraper"""
        print(f"   Type: ScrapeFly API")

        if name == 'powerbuy':
            from scrapers.powerbuy_scraper import scrape_powerbuy
            return scrape_powerbuy()
        elif name == 'bnn':
            from scrapers.bnn_scraper import scrape_bnn
            return scrape_bnn()
        elif name == 'central':
            from scrapers.central_scraper import CentralScraper
            scraper = CentralScraper()
            scraper.run()
            return scraper.all_deals
        else:
            print(f"   ⚠️  Scraper '{name}' not implemented yet")
            return []

    def _run_async_scraper(self, name: str, config: Dict) -> List[Dict]:
        """Run an async scraper"""
        print(f"   Type: Async ScrapeFly")

        if name == 'bigc':
            import asyncio
            from scrapers.bigc_scraper import scrape_bigc_async
            # scrape_bigc_async is an async function, so we need to await it
            return asyncio.run(scrape_bigc_async())
        else:
            print(f"   ⚠️  Scraper '{name}' not implemented yet")
            return []

    def _run_selenium_scraper(self, name: str, config: Dict) -> List[Dict]:
        """Run a Selenium-based scraper"""
        print(f"   Type: Selenium")

        if name == 'jib':
            from scrapers.jib_scraper import scrape_jib
            return scrape_jib()
        elif name == 'ubuy':
            from scrapers.ubuy_scraper import UbuySeleniumScraper
            scraper = UbuySeleniumScraper()
            products = scraper.scrape(max_pages=config.get('max_pages_per_category', 10))
            return products
        else:
            print(f"   ⚠️  Scraper '{name}' not implemented yet")
            return []

    def _run_api_scraper(self, name: str, config: Dict) -> List[Dict]:
        """Run a direct API scraper"""
        print(f"   Type: Direct API")

        if name == 'jaymart':
            from scrapers.jaymart_scraper import JaymartElectronicsScraper
            scraper = JaymartElectronicsScraper()
            scraper.scrape()
            return scraper.products
        elif name == 'toyscentral':
            from scrapers.toy_r_us_scraper import scrape_toyscentral
            return scrape_toyscentral()
        elif name == 'advice':
            from scrapers.advice_scraper import AdviceAPIScraper
            scraper = AdviceAPIScraper()
            scraper.scrape()
            return scraper.products
        else:
            print(f"   ⚠️  Scraper '{name}' not implemented yet")
            return []

    def _save_individual_results(self, scraper_name: str, deals: List[Dict], config: Dict):
        """Save individual scraper results"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = self.output_dir / f"{scraper_name}_{timestamp}.json"

        output = {
            'scraper': scraper_name,
            'site': config.get('name', scraper_name),
            'scraped_at': datetime.now().isoformat(),
            'total_deals': len(deals),
            'deals': deals
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        print(f"   💾 Saved: {filename}")

    def run_all(self):
        """Run all enabled scrapers"""
        self.stats['start_time'] = datetime.now()

        print(f"\n🎯 Starting scraping run...")
        print(f"   Time: {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Enabled scrapers: {sum(1 for c in SCRAPERS_CONFIG.values() if c.get('enabled', True))}")

        # Run each scraper
        for scraper_name, config in SCRAPERS_CONFIG.items():
            self.stats['sites_attempted'] += 1

            result = self.run_scraper(scraper_name, config)

            if result['success']:
                self.stats['sites_successful'] += 1
                self.all_deals.extend(result['deals'])
                self.scraper_results[scraper_name] = result
            else:
                self.stats['sites_failed'] += 1
                self.stats['errors'].append({
                    'scraper': scraper_name,
                    'error': result['error']
                })

                if not EXECUTION_CONFIG.get('continue_on_error', True):
                    print(f"\n❌ Stopping due to error in {scraper_name}")
                    break

            # Save progress if enabled
            if EXECUTION_CONFIG.get('save_progress', True):
                self._save_combined_results(progress=True)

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

        # ✅ ADDED: AUTO DEDUPLICATION - Remove deals seen in previous runs
        self.all_deals = AutoDedupe().filter_new_deals(self.all_deals)

        # Finalize stats
        self.stats['end_time'] = datetime.now()
        self.stats['duration'] = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        self.stats['total_deals'] = len(self.all_deals)

        # Count high discount deals
        min_alert_discount = EMAIL_CONFIG.get('min_discount_for_alert', 50)
        self.stats['high_discount_deals'] = sum(
            1 for d in self.all_deals
            if d.get('discount_percent', 0) >= min_alert_discount
        )

        # Save final results (both JSON and CSV)
        final_json, final_csv = self._save_combined_results(progress=False)

        # Print summary
        self._print_summary()

        # Send email notifications
        if EMAIL_CONFIG.get('enabled'):
            # Send high-discount deal alert
            if self.stats['high_discount_deals'] > 0:
                self.email_notifier.send_deal_alert(self.all_deals, self.stats)

            # Send completion report with full files attached
            self.email_notifier.send_completion_report(
                summary=self.stats,
                json_file=str(final_json) if final_json else None,
                csv_file=str(final_csv) if final_csv else None
            )

        return self.all_deals

    def _save_combined_results(self, progress: bool = False):
        """
        Save combined results from all scrapers (both JSON and CSV)

        Args:
            progress: Whether this is a progress save or final save

        Returns:
            Tuple of (json_path, csv_path) or (json_path, None) for progress saves
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        suffix = '_progress' if progress else '_final'

        # Sort deals by discount
        sorted_deals = sorted(
            self.all_deals,
            key=lambda x: x.get('discount_percent', 0),
            reverse=True
        )

        # Create discount tiers
        tiers = {
            '70%+': [d for d in sorted_deals if d.get('discount_percent', 0) >= 70],
            '50-69%': [d for d in sorted_deals if 50 <= d.get('discount_percent', 0) < 70],
            '30-49%': [d for d in sorted_deals if 30 <= d.get('discount_percent', 0) < 50],
            '20-29%': [d for d in sorted_deals if 20 <= d.get('discount_percent', 0) < 30],
            '10-19%': [d for d in sorted_deals if 10 <= d.get('discount_percent', 0) < 20],
            '0-9%': [d for d in sorted_deals if d.get('discount_percent', 0) < 10],
        }

        # Convert stats to JSON-serializable format
        stats_serializable = {
            'start_time': self.stats['start_time'].isoformat() if self.stats['start_time'] else None,
            'end_time': self.stats['end_time'].isoformat() if self.stats['end_time'] else None,
            'duration': self.stats['duration'],
            'sites_attempted': self.stats['sites_attempted'],
            'sites_successful': self.stats['sites_successful'],
            'sites_failed': self.stats['sites_failed'],
            'total_deals': self.stats['total_deals'],
            'high_discount_deals': self.stats['high_discount_deals'],
            'errors': self.stats['errors']
        }

        # Add cleaning stats if available
        if hasattr(self, 'data_cleaner'):
            stats_serializable['data_cleaning'] = self.data_cleaner.get_cleaning_summary()

        # === SAVE JSON ===
        json_filename = self.output_dir / f"all_deals{suffix}_{timestamp}.json"

        json_output = {
            'metadata': {
                'scraped_at': datetime.now().isoformat(),
                'is_final': not progress,
                'stats': stats_serializable,
                'discount_breakdown': {tier: len(deals) for tier, deals in tiers.items()},
            },
            'top_deals': sorted_deals[:50],
            'by_discount_tier': tiers,
            'all_deals': sorted_deals,
            'by_scraper': self.scraper_results
        }

        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(json_output, f, indent=2, ensure_ascii=False)

        # === SAVE CSV (only for final results) ===
        csv_filename = None
        if not progress and len(sorted_deals) > 0:
            csv_filename = self.output_dir / f"all_deals{suffix}_{timestamp}.csv"
            self._save_csv(sorted_deals, csv_filename)

        # Print confirmation
        if not progress:
            print(f"\n💾 Final results saved:")
            print(f"   JSON: {json_filename}")
            if csv_filename:
                print(f"   CSV:  {csv_filename}")

        return json_filename, csv_filename

    def _save_csv(self, deals: List[Dict], filename: Path):
        """
        Save deals to CSV file

        Args:
            deals: List of deal dictionaries
            filename: Output CSV filename
        """
        if not deals:
            return

        # Define CSV columns in desired order
        columns = [
            'site',
            'name',
            'brand',
            'category',
            'original_price',
            'sale_price',
            'discount_percent',
            'savings',
            'url',
            'image',
            'sku',
            'scraped_at'
        ]

        try:
            with open(filename, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=columns, extrasaction='ignore')
                writer.writeheader()

                for deal in deals:
                    # Create row with only the columns we want
                    row = {col: deal.get(col, '') for col in columns}
                    writer.writerow(row)

            print(f"   ✅ CSV exported: {len(deals):,} deals")

        except Exception as e:
            print(f"   ⚠️  CSV export failed: {e}")

    def _print_summary(self):
        """Print execution summary"""
        print(f"\n{'=' * 80}")
        print(f"📊 SCRAPING SUMMARY")
        print(f"{'=' * 80}")
        print(f"Start Time:    {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"End Time:      {self.stats['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Duration:      {self.stats['duration']:.1f} seconds ({self.stats['duration'] / 60:.1f} minutes)")
        print(f"")
        print(f"Sites Attempted:  {self.stats['sites_attempted']}")
        print(f"Sites Successful: {self.stats['sites_successful']} ✅")
        print(f"Sites Failed:     {self.stats['sites_failed']} ❌")
        print(f"")
        print(f"Total NEW Deals Found: {self.stats['total_deals']:,}")
        print(f"High Discount Deals (50%+): {self.stats['high_discount_deals']:,}")

        if self.stats['errors']:
            print(f"\n⚠️  Errors:")
            for error in self.stats['errors']:
                print(f"   - {error['scraper']}: {error['error']}")

        # Top deals
        if self.all_deals:
            sorted_deals = sorted(self.all_deals, key=lambda x: x.get('discount_percent', 0), reverse=True)

            print(f"\n🏆 TOP 10 NEW DEALS:")
            print(f"{'─' * 80}")
            for i, deal in enumerate(sorted_deals[:10], 1):
                name = deal.get('name', 'Unknown')[:50]
                site = deal.get('site', 'Unknown')
                discount = deal.get('discount_percent', 0)
                price = deal.get('sale_price', 0)

                print(f"{i:2d}. [{discount:.0f}% OFF] {name}")
                print(f"    {site} - ฿{price:,.0f}")

        print(f"{'=' * 80}\n")


def main():
    """Main entry point"""
    print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                        MASTER E-COMMERCE SCRAPER                             ║
║              (WITH DATA CLEANING + AUTO DEDUPLICATION)                       ║
║                                                                              ║
║  Scrapes 11+ Thai e-commerce sites for the best deals                       ║
║  ✅ Automatically cleans and validates data                                  ║
║  ✅ Automatically removes duplicate deals (only shows NEW deals)             ║
║  ✅ Exports to both JSON and CSV formats                                     ║
║  ✅ Sends email alerts for high-discount products                            ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """)

    try:
        scraper = MasterScraper()
        deals = scraper.run_all()

        print(f"\n✅ Scraping completed successfully!")
        print(f"   Found {len(deals):,} NEW deals (duplicates removed)")
        print(f"   Results saved in: {scraper.output_dir}")

        if EMAIL_CONFIG.get('enabled'):
            print(f"   📧 Email notifications sent with NEW deals only")

        return 0

    except KeyboardInterrupt:
        print(f"\n\n⚠️  Scraping interrupted by user")
        return 1

    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        print(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
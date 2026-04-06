#!/usr/bin/env python3
"""
Email Notification System - IMPROVED WITH AUTO PORT FALLBACK
=============================================================
NEW FEATURE: Automatically tries both port 465 (SSL) and 587 (TLS)
If one port is blocked, it falls back to the other automatically.
"""

import smtplib
import socket
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from typing import List, Dict
import json
from pathlib import Path
import time


class EmailNotifier:
    """Handle email notifications with automatic port fallback"""

    def __init__(self, config: Dict):
        """Initialize email notifier"""
        self.config = config
        self.enabled = config.get('enabled', True)

        if not self.enabled:
            print("📧 Email notifications disabled")
            return

        # Validate config
        required = ['smtp_server', 'sender_email', 'sender_password', 'recipients']
        missing = [k for k in required if not config.get(k)]

        if missing:
            print(f"⚠️  Email config missing: {', '.join(missing)}")
            print("   Email notifications will be disabled")
            self.enabled = False

    def _try_send_with_port(self, msg: MIMEMultipart, port: int, connection_type: str, timeout: int = 60) -> bool:
        """
        Try to send email using a specific port

        Args:
            msg: Email message to send
            port: SMTP port (465 or 587)
            connection_type: "SSL" or "TLS"
            timeout: Connection timeout in seconds

        Returns:
            True if successful, False otherwise
        """
        try:
            socket.setdefaulttimeout(timeout)

            if port == 465:  # SSL
                server = smtplib.SMTP_SSL(self.config['smtp_server'], port, timeout=timeout)
            else:  # TLS (587)
                server = smtplib.SMTP(self.config['smtp_server'], port, timeout=timeout)
                server.starttls()

            server.set_debuglevel(0)
            server.login(self.config['sender_email'], self.config['sender_password'])
            server.send_message(msg)
            server.quit()

            return True

        except socket.timeout:
            return False
        except ConnectionRefusedError:
            return False
        except smtplib.SMTPAuthenticationError as e:
            # Authentication errors should be reported immediately (not retried)
            print(f"   ❌ Authentication failed: {e}")
            print(f"\n   TROUBLESHOOTING:")
            print(f"   1. Check your email and password are correct")
            print(f"   2. For Gmail, use an 'App Password' (not your regular password)")
            print(f"   3. Enable 2-factor authentication and generate app password at:")
            print(f"      https://myaccount.google.com/apppasswords")
            raise  # Re-raise to stop trying other ports
        except Exception:
            return False

    def _send_with_retry(self, msg: MIMEMultipart, max_retries: int = 3) -> bool:
        """
        Send email with automatic port fallback
        Tries both 465 (SSL) and 587 (TLS) automatically
        """
        # Get preferred port from config (default to 465)
        preferred_port = self.config.get('smtp_port', 465)

        # Define port configurations: [port, connection_type]
        if preferred_port == 465:
            ports_to_try = [
                (465, "SSL"),
                (587, "TLS")  # Fallback
            ]
        else:
            ports_to_try = [
                (587, "TLS"),
                (465, "SSL")  # Fallback
            ]

        print(f"   🔄 Auto Port Fallback: Will try {ports_to_try[0][0]} first, then {ports_to_try[1][0]} if needed")

        # Try each port configuration
        for port, conn_type in ports_to_try:
            print(f"\n   📡 Trying port {port} ({conn_type})...")

            for attempt in range(max_retries):
                try:
                    print(f"   Attempt {attempt + 1}/{max_retries} on port {port}...")
                    print(f"   Connecting to {self.config['smtp_server']}:{port}...")

                    if self._try_send_with_port(msg, port, conn_type):
                        print(f"   ✅ SUCCESS via port {port} ({conn_type})!")

                        # Update config with working port for next time
                        if self.config.get('smtp_port') != port:
                            print(f"   💡 TIP: Update your config.py to use port {port} for faster future sends")

                        return True
                    else:
                        print(f"   ⚠️  Port {port} attempt {attempt + 1} failed")

                        if attempt < max_retries - 1:
                            wait_time = 5 * (attempt + 1)
                            print(f"   Waiting {wait_time} seconds...")
                            time.sleep(wait_time)

                except smtplib.SMTPAuthenticationError:
                    # Authentication errors won't be fixed by retrying or changing ports
                    return False

                except Exception as e:
                    print(f"   ⚠️  Error on port {port}: {type(e).__name__}")
                    if attempt < max_retries - 1:
                        time.sleep(5)

            print(f"   ❌ Port {port} failed after {max_retries} attempts")

        # All ports exhausted
        print(f"\n   ❌ FAILED: Both port 465 and 587 are blocked or unreachable")
        print(f"\n   💡 TROUBLESHOOTING:")
        print(f"   1. Check your firewall settings")
        print(f"   2. Try from a different network (mobile hotspot)")
        print(f"   3. Check if your ISP blocks SMTP ports")
        print(f"   4. Disable antivirus email scanning temporarily")

        return False

    def send_deal_alert(self, deals: List[Dict], stats: Dict, csv_file: str = None) -> bool:
        """Send deal alert with top 50 products and CSV attachment"""
        if not self.enabled:
            print("📧 Email notifications disabled, skipping deal alert")
            return False

        print(f"\n📧 Preparing deal alert with top 50 products...")

        # Sort deals by discount
        print(f"   🔄 Sorting {len(deals):,} deals by discount...")
        sorted_deals = sorted(deals, key=lambda x: x.get('discount_percent', 0), reverse=True)
        print(
            f"   ✅ Top deal: {sorted_deals[0].get('discount_percent', 0):.0f}% off" if sorted_deals else "   ⚠️  No deals to sort")

        # Check if CSV exists
        if not csv_file or not Path(csv_file).exists():
            print(f"   ⚠️  CSV file not found: {csv_file}")
            csv_file = None

        try:
            msg = MIMEMultipart()
            msg[
                'Subject'] = f"🔥 {len(sorted_deals):,} Deals Found - Top 50 High-Value Electronics - {datetime.now().strftime('%Y-%m-%d')}"
            msg['From'] = self.config['sender_email']
            msg['To'] = ', '.join(self.config['recipients'])

            # Get stats
            duration_seconds = stats.get('duration', 0)
            duration_minutes = duration_seconds / 60 if duration_seconds else 0
            min_price = stats.get('filters', {}).get('min_price', 500)
            high_discount = len([d for d in sorted_deals if d.get('discount_percent', 0) >= 50])

            # Email body
            body = f"""Thai Deals Scraper - Deal Alert
================================

📊 Scraping Summary:
- Sites Scraped: {stats.get('sites_successful', 0)} of {stats.get('sites_attempted', 0)}
- Total Deals Found: {len(sorted_deals):,}
- High Discount Deals (50%+): {high_discount:,}
- Time Taken: {duration_minutes:.1f} minutes

🧹 Quality Filters Applied:
- Minimum Price: ฿{min_price:,}+
- Discount Range: 20-90%
- Excluded: Accessories, cables, cases, chargers, consumables
- All products have direct URLs


🔥 TOP 50 HIGH-VALUE DEALS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""

            # Add top 50 deals
            top_deals = sorted_deals[:50] if len(sorted_deals) >= 50 else sorted_deals

            for i, deal in enumerate(top_deals, 1):
                name = deal.get('name', 'Unknown Product')[:80]
                site = deal.get('site', 'Unknown Site')
                discount = deal.get('discount_percent', 0)
                sale_price = deal.get('sale_price', 0)
                original_price = deal.get('original_price', 0)
                savings = deal.get('savings', 0)
                url = deal.get('url', '')
                brand = deal.get('brand', 'Unknown')

                body += f"{i:2d}. [{discount:.0f}% OFF] {name}\n"
                body += f"    {site} | {brand}\n"
                body += f"    ฿{sale_price:,.0f} (was ฿{original_price:,.0f}) - Save ฿{savings:,.0f}\n"

                if url and url.startswith('http'):
                    body += f"    🔗 {url}\n"
                else:
                    body += f"    ⚠️  URL not available\n"

                body += f"\n"

            body += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""

            # Add attachment info
            if csv_file and Path(csv_file).exists():
                file_size_mb = Path(csv_file).stat().st_size / (1024 * 1024)
                body += f"""📎 Attached Files:
  ✅ {Path(csv_file).name} ({file_size_mb:.1f} MB)
     - All {len(sorted_deals):,} deals sorted by discount
     - Ready to import to Excel/Google Sheets
     - All products have direct clickable URLs

"""

            body += f"""✅ High-quality electronics and appliances only
✅ Accessories and trash products filtered out
✅ Direct product links included
✅ Ready to use

Best regards,
Thai Deals Scraper
{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

            msg.attach(MIMEText(body, 'plain'))

            # Attach CSV if available
            if csv_file and Path(csv_file).exists():
                try:
                    file_size = Path(csv_file).stat().st_size / (1024 * 1024)
                    print(f"   📎 Attaching CSV: {Path(csv_file).name} ({file_size:.2f} MB)")

                    with open(csv_file, 'rb') as f:
                        part = MIMEBase('text', 'csv')
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header('Content-Disposition', f'attachment; filename="{Path(csv_file).name}"')
                        msg.attach(part)
                except Exception as e:
                    print(f"   ⚠️  Could not attach CSV: {e}")

            # Send with automatic port fallback
            if self._send_with_retry(msg):
                print(f"✅ Deal alert sent to {len(self.config['recipients'])} recipient(s)")
                return True
            else:
                print(f"❌ Failed to send deal alert")
                self._save_backup_files(None, csv_file)
                return False

        except Exception as e:
            print(f"❌ Failed to prepare deal alert: {e}")
            import traceback
            traceback.print_exc()
            self._save_backup_files(None, csv_file)
            return False

    def send_completion_report(self, summary: Dict, json_file: str = None, csv_file: str = None) -> bool:
        """Send completion report - CSV only by default, JSON optional"""
        if not self.enabled:
            print("📧 Email notifications disabled, skipping completion report")
            return False

        print(f"\n📧 Preparing completion report...")

        # Check config for JSON attachment preference
        send_json = self.config.get('send_json_attachment', False)

        if send_json:
            print(f"   📎 JSON attachment ENABLED (send_json_attachment: True)")
        else:
            print(f"   📎 JSON attachment DISABLED (send_json_attachment: False)")
            print(f"   → Only CSV will be attached")
            json_file = None

        # Check if CSV exists
        if not csv_file or not Path(csv_file).exists():
            print(f"   ❌ CSV file is required but not found: {csv_file}")
            return False

        try:
            msg = MIMEMultipart()
            msg[
                'Subject'] = f"✅ Scraping Completed - {summary.get('total_deals', 0)} Deals - {datetime.now().strftime('%Y-%m-%d')}"
            msg['From'] = self.config['sender_email']
            msg['To'] = ', '.join(self.config['recipients'])

            # Get min_price dynamically from summary
            min_price = summary.get('filters', {}).get('min_price', 500)
            duration_seconds = summary.get('duration', 0)
            duration_minutes = duration_seconds / 60 if duration_seconds else 0

            body = f"""
Scraping Completed Successfully!
================================

📊 Summary:
- Sites Scraped: {summary.get('sites_successful', 0)} of {summary.get('sites_attempted', 0)}
- Quality Deals Found: {summary.get('total_deals', 0):,}
- High Discount Deals (50%+): {summary.get('high_discount_deals', 0):,}
- Time Taken: {duration_minutes:.1f} minutes

🧹 Data Quality Filters Applied:
- Minimum Price: ฿{min_price:,}+
- Discount Range: 20-90%
- Excluded Categories: Sports, Stationery, Home-lifestyle, Toys
- Excluded Items: Accessories, cables, cases, chargers
- All products have direct clickable URLs
- Duplicates removed

📎 Attached Files:
"""

            # CSV file info
            if csv_file and Path(csv_file).exists():
                file_size_mb = Path(csv_file).stat().st_size / (1024 * 1024)
                body += f"  ✅ {Path(csv_file).name} ({file_size_mb:.1f} MB)\n"
                body += f"     - Sorted by discount % (highest first)\n"
                body += f"     - Ready to import to Excel/Google Sheets\n"
                body += f"     - All products have direct URLs\n"

            # JSON file info (only if enabled)
            if json_file and Path(json_file).exists() and send_json:
                file_size_mb = Path(json_file).stat().st_size / (1024 * 1024)
                body += f"\n  📄 {Path(json_file).name} ({file_size_mb:.1f} MB) - Technical data\n"

            body += f"""

✅ High-quality electronics and appliances
✅ Accessories and trash filtered out
✅ Direct product links included
✅ Ready to use

Best regards,
Thai Deals Scraper
"""

            msg.attach(MIMEText(body, 'plain'))

            # Only attach JSON if config says to
            if json_file and Path(json_file).exists() and send_json:
                try:
                    file_size = Path(json_file).stat().st_size / (1024 * 1024)
                    print(f"   📎 Attaching JSON: {Path(json_file).name} ({file_size:.2f} MB)")

                    with open(json_file, 'rb') as f:
                        part = MIMEBase('application', 'json')
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header('Content-Disposition', f'attachment; filename="{Path(json_file).name}"')
                        msg.attach(part)
                except Exception as e:
                    print(f"   ⚠️  Could not attach JSON: {e}")
            elif not send_json:
                print(f"   ℹ️  Skipping JSON attachment (disabled in config)")

            # Always attach CSV
            if csv_file and Path(csv_file).exists():
                try:
                    file_size = Path(csv_file).stat().st_size / (1024 * 1024)
                    print(f"   📎 Attaching CSV: {Path(csv_file).name} ({file_size:.2f} MB)")

                    with open(csv_file, 'rb') as f:
                        part = MIMEBase('text', 'csv')
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header('Content-Disposition', f'attachment; filename="{Path(csv_file).name}"')
                        msg.attach(part)
                except Exception as e:
                    print(f"   ⚠️  Could not attach CSV: {e}")
                    return False

            # Send with automatic port fallback
            if self._send_with_retry(msg):
                print(f"✅ Completion report sent to {len(self.config['recipients'])} recipient(s)")
                if send_json:
                    print(f"   → CSV + JSON attached")
                else:
                    print(f"   → CSV only attached (JSON disabled)")
                return True
            else:
                print(f"❌ Failed to send completion report")
                self._save_backup_files(json_file if send_json else None, csv_file)
                return False

        except Exception as e:
            print(f"❌ Failed to prepare completion report: {e}")
            import traceback
            traceback.print_exc()
            self._save_backup_files(json_file if send_json else None, csv_file)
            return False

    def _save_backup_files(self, json_file: str = None, csv_file: str = None):
        """Save file locations for manual sending if email fails"""
        print(f"\n{'=' * 80}")
        print(f"⚠️  EMAIL SENDING FAILED - FILES SAVED LOCALLY")
        print(f"{'=' * 80}")
        print(f"\n📁 Your files are ready here:")
        if json_file:
            print(f"   JSON: {json_file}")
        if csv_file:
            print(f"   CSV:  {csv_file}")
        print(f"\n💡 WHAT TO DO NOW:")
        print(f"   1. Manually send these files to your client")
        print(f"   2. Or fix email configuration and run email test:")
        print(f"      python email_notifier.py")
        print(f"{'=' * 80}\n")


def test_email_config(config: Dict) -> bool:
    """Test email configuration with automatic port fallback"""
    print("\n" + "=" * 80)
    print("EMAIL CONFIGURATION TESTER - WITH AUTO PORT FALLBACK".center(80))
    print("=" * 80)

    print("\n📧 Testing email configuration...")
    print(f"   SMTP Server: {config.get('smtp_server')}")
    print(f"   Sender: {config.get('sender_email')}")
    print(f"   Recipients: {config.get('recipients')}")
    print(f"\n   🔄 Will automatically try both port 465 (SSL) and 587 (TLS)")

    notifier = EmailNotifier(config)

    if not notifier.enabled:
        return False

    msg = MIMEText(
        "This is a test email with automatic port fallback. If you received this, your email system is working!")
    msg['Subject'] = "🧪 Test Email - Auto Port Fallback Success"
    msg['From'] = config['sender_email']
    msg['To'] = ', '.join(config['recipients'])

    if notifier._send_with_retry(msg):
        print(f"\n{'=' * 80}")
        print(f"✅ TEST EMAIL SENT SUCCESSFULLY!".center(80))
        print(f"{'=' * 80}")
        print(f"\nCheck your inbox at:")
        for recipient in config['recipients']:
            print(f"   📬 {recipient}")
        print(f"\n{'=' * 80}\n")
        return True
    else:
        print(f"\n{'=' * 80}")
        print(f"❌ TEST EMAIL FAILED".center(80))
        print(f"{'=' * 80}\n")
        return False


if __name__ == "__main__":
    try:
        from config import EMAIL_CONFIG

        test_email_config(EMAIL_CONFIG)
    except ImportError as e:
        print(f"❌ Could not load config.py: {e}")
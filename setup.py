#!/usr/bin/env python3
"""
Setup and Test Script
======================
Checks dependencies and configuration before running
"""

import sys
import importlib


def check_dependencies():
    """Check if all required packages are installed"""
    print("🔍 Checking dependencies...")
    
    required = {
        'requests': 'requests',
        'bs4': 'beautifulsoup4',
        'selenium': 'selenium',
        'aiohttp': 'aiohttp',
    }
    
    missing = []
    
    for module, package in required.items():
        try:
            importlib.import_module(module)
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package} - NOT INSTALLED")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️  Missing packages: {', '.join(missing)}")
        print(f"\nInstall with:")
        print(f"   pip install {' '.join(missing)}")
        return False
    
    print(f"\n✅ All dependencies installed!")
    return True


def check_config():
    """Check if configuration is properly set"""
    print("\n🔍 Checking configuration...")
    
    try:
        from config import EMAIL_CONFIG, SCRAPERS_CONFIG
        
        # Check email config
        if EMAIL_CONFIG.get('enabled'):
            if EMAIL_CONFIG.get('sender_email') == 'your-email@gmail.com':
                print("   ⚠️  Email not configured - please update config.py")
                print("      Set sender_email and sender_password")
                return False
            else:
                print(f"   ✅ Email configured: {EMAIL_CONFIG['sender_email']}")
                print(f"   ✅ Recipients: {len(EMAIL_CONFIG.get('recipients', []))}")
        else:
            print("   ℹ️  Email notifications disabled")
        
        # Count enabled scrapers
        enabled = sum(1 for c in SCRAPERS_CONFIG.values() if c.get('enabled', True))
        print(f"   ✅ Enabled scrapers: {enabled}/{len(SCRAPERS_CONFIG)}")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Error loading config: {e}")
        return False


def test_email():
    """Test email configuration"""
    print("\n📧 Testing email configuration...")
    
    try:
        from config import EMAIL_CONFIG
        from email_notifier import test_email_config
        
        if not EMAIL_CONFIG.get('enabled'):
            print("   ℹ️  Email disabled, skipping test")
            return True
        
        if EMAIL_CONFIG.get('sender_email') == 'your-email@gmail.com':
            print("   ⚠️  Please configure email in config.py first")
            return False
        
        response = input("\n   Send test email? (y/n): ")
        if response.lower() == 'y':
            return test_email_config(EMAIL_CONFIG)
        else:
            print("   Skipped email test")
            return True
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False


def create_scrapers_directory():
    """Create scrapers directory if it doesn't exist"""
    print("\n📁 Checking scrapers directory...")
    
    from pathlib import Path
    
    scrapers_dir = Path('scrapers')
    
    if not scrapers_dir.exists():
        print("   Creating scrapers/ directory...")
        scrapers_dir.mkdir(exist_ok=True)
        
        # Create __init__.py
        init_file = scrapers_dir / '__init__.py'
        init_file.write_text('"""Individual scraper modules"""\n')
        
        print("   ✅ Created scrapers/ directory")
        print("\n   ⚠️  Note: You need to add individual scraper files:")
        print("      - numchai_scraper.py")
        print("      - powerbuy_scraper.py")
        print("      - etc.")
    else:
        # Count scraper files
        scraper_files = list(scrapers_dir.glob('*_scraper.py'))
        print(f"   ✅ Scrapers directory exists ({len(scraper_files)} scrapers found)")
    
    return True


def main():
    """Main setup check"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║                  SETUP & CONFIGURATION CHECK                 ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    checks = [
        ("Dependencies", check_dependencies),
        ("Configuration", check_config),
        ("Scrapers Directory", create_scrapers_directory),
        ("Email", test_email),
    ]
    
    results = []
    
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except KeyboardInterrupt:
            print("\n\n⚠️  Cancelled by user")
            return 1
        except Exception as e:
            print(f"\n❌ Error in {name}: {e}")
            results.append((name, False))
    
    # Summary
    print(f"\n{'=' * 60}")
    print("📊 SETUP SUMMARY")
    print(f"{'=' * 60}")
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {name:20s}: {status}")
    
    all_passed = all(r for _, r in results)
    
    if all_passed:
        print(f"\n✅ All checks passed! You're ready to run:")
        print(f"   python master_scraper.py")
    else:
        print(f"\n⚠️  Some checks failed. Please fix the issues above.")
        print(f"\nCommon fixes:")
        print(f"   1. Install dependencies: pip install -r requirements.txt")
        print(f"   2. Update config.py with your email settings")
        print(f"   3. Make sure scrapers/ directory has scraper files")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
import os
"""
Master Configuration for All Scrapers - FIXED VERSION
======================================================
✅ FIXES APPLIED (Feb 11, 2026):
1. Added 30+ new keywords for Ross's complaints (sinks, hobs, fans, etc.)
2. Raised max_discount from 90% to 100% per Ross's request
3. All existing settings preserved

EXPECTED IMPACT:
- Removes ~93 unwanted items (sinks, hobs, cooktops)
- Adds ~200-400 more legitimate deals (50-90% discounts)
- Total output: ~2,200-2,300 deals (vs current 1,957)
"""

from pathlib import Path

# ============================================================================
# API KEYS & CREDENTIALS
# ============================================================================
SCRAPFLY_API_KEY = os.getenv("SCRAPFLY_API_KEY", "your-scrapfly-api-key")

# Email Configuration
EMAIL_CONFIG = {
    'enabled': True,
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,  # ✅ CHANGE: From 465 to 587
    'sender_email': 'Getdeals199@gmail.com',
    'sender_password': os.getenv('SMTP_PASSWORD', 'your-gmail-app-password'),
    'recipients': [
        'rossjenkins2009@googlemail.com',
        'Jpacheco.estefania@gmail.com',
    ],
    'min_discount_for_alert': 50,
    'send_alert_email': False,
    'send_json_attachment': False,
}
# ============================================================================
# GLOBAL FILTERING SETTINGS
# ============================================================================
GLOBAL_FILTERS = {
    'min_discount_percent': 20,  # Minimum discount to keep
    'max_discount_percent': 100,  # ✅ FIX #2: Raised from 90 to 100 per Ross's request
    'min_price': 500,  # ✅ FIXED: Minimum price ฿500 to catch error pricing deals
    'max_pages_per_category': 100,  # Limit pages to avoid long runs

    # Strict category filtering
    'exclude_categories': [
        'home-lifestyle',  # Remove home decor, storage boxes, etc.
        'stationery-and-office-supplies',  # Remove pencils, staplers, etc.
        'sports',  # Remove luggage, bags, sports equipment, treadmills
        'fashion',  # Remove clothing
        'beauty',  # Remove cosmetics
        # NOTE: 'toys' NOT in exclude list - ToyCentral stays enabled
    ],

    # ✅ FIX #1: Added 30+ new keywords for Ross's complaints
    'exclude_keywords': [
        # ========== NEW KEYWORDS - Ross's Complaints (93 items) ==========

        # Kitchen Sinks & Basins (21 items from HomePro)
        'sink', 'sinks', 'ซิงค์', 'basin', 'อ่างล้าง', 'ล้างจาน',
        'kitchen sink', 'wash basin', 'ซิงค์ล้างจาน',

        # Cooktops & Hobs (71 items from HomePro)
        'hob', 'hobs', 'cooktop', 'cook top', 'stove top',
        'เตาฝัง', 'เตาฝังเซรามิก', 'ฝังอินดักชั่น',
        'ceramic hob', 'gas hob', 'electric hob', 'induction hob',
        'built-in hob', 'built in cooker',

        # Induction Cookers & Small Electric Cooking (1 item from BigC)
        'induction cooker', 'induction stove', 'เตาแม่เหล็ก', 'เตาไฟฟ้า',
        'electric cooker', 'portable cooker', 'hot plate',

        # Electric Pans & Grills (Small cooking items)
        'electric pan', 'กะทะไฟฟ้า', 'electric grill pan',
        'electric skillet', 'กะทะปิ้งย่าง',

        # Portable/Handheld Fans (NOT ceiling/tower fans)
        'portable fan', 'handheld fan', 'mini fan', 'pocket fan',
        'พัดลมพกพา', 'พัดลมมือถือ', 'พัดลมขนาดเล็ก',
        'desk fan', 'usb fan', 'clip fan', 'battery fan',
        'personal fan', 'hand fan',

        # Personal Care (Hair Clippers, Shavers)
        'hair clipper', 'hair trimmer', 'beard trimmer', 'ปัตตาเลี่ยน',
        'electric shaver', 'shaver', 'razor', 'เครื่องโกนหนวด',
        'body groomer', 'nose trimmer',

        # Electrical Accessories (Plugs, Sockets, Extensions)
        'extension', 'extension cord', 'power strip', 'ปลั๊กพ่วง',
        'adapter plug', 'travel adapter', 'outlet', 'socket outlet',

        # ========== EXISTING KEYWORDS (Keep these) ==========

        # Phone/Tablet Accessories (KEEP excluding these)
        'case', 'cover', 'pouch', 'sleeve', 'shell', 'bumper',
        'screen protector', 'tempered glass', 'film', 'ฟิล์ม',
        'cable', 'charger', 'adapter', 'plug', 'cord', 'wire', 'usb', 'สาย', 'สายชาร์จ',
        'holder', 'mount', 'stand', 'strap', 'band', 'ที่วาง',
        'stylus', 'pen', 'pencil', 'ปากกา',
        'battery', 'batteries', 'power bank', 'powerbank', 'แบตสำรอง',
        'memory card', 'sd card', 'flash drive',
        'remote control', 'accessory', 'accessories',

        # Printer Consumables (Ross wants printers but NOT ink/toner)
        'toner', 'ink cartridge', 'cartridge', 'ตลับหมึก', 'โทนเนอร์',
        'ink tank', 'ribbon',

        # Small Bluetooth Speakers (Ross wants soundbars but NOT small speakers)
        'bluetooth speaker', 'portable speaker', 'mini speaker', 'wireless speaker',
        'car speaker', 'pocket speaker', 'travel speaker',

        # Storage & Organization
        'storage box', 'plastic box', 'drawer', 'organizer', 'กล่อง',
        'basket', 'container', 'bin',

        # Stationery
        'stapler', 'paper', 'notebook', 'folder', 'file', 'แฟ้ม',
        'punch', 'eraser', 'ruler', 'scissors', 'glue',
        'ดินสอ', 'ลวดเย็บ',

        # Party/Decorations
        'balloon', 'ลูกโป่ง', 'party', 'decoration', 'flag', 'ธง',

        # Luggage & Bags (Thai + English)
        'luggage', 'suitcase', 'trolley bag', 'backpack', 'กระเป๋า',
        'กระเป๋าเดินทาง', 'travel bag',

        # Low-value items
        'towel', 'cloth', 'cleaning', 'cleaner', 'wipe',
        'sticker', 'skin', 'decal', 'wrap',

        # Thai keywords
        'เคส', 'ที่ชาร์จ', 'ที่วางโทรศัพท์', 'แท่นชาร์จ',
    ],
}

# ============================================================================
# SCRAPER CONFIGURATIONS
# ============================================================================
SCRAPERS_CONFIG = {
    'numchai': {
        'enabled': True,
        'name': 'Numchai.com',
        'type': 'requests',
        'timeout': 30,
        'delay_between_pages': 2,
        'categories': {
            'home-appliances': 61,
            'electronics': 71,
            'TV-Entertainment': 70,
            'Air-condition': 66,
            'kitchen-appliances': 72,
            'small-appliance': 67,
        },
    },

    'powerbuy': {
        'enabled': True,
        'name': 'PowerBuy.co.th',
        'type': 'scrapfly_api',
        'categories': [
            "phone-and-tablet",
            "tv-and-entertainment",
            "home-appliance",
            "game",
            "computers-and-offices",
            "smart-tech-and-gadgets"
        ],
    },

    'bnn': {
        'enabled': True,
        'name': 'BNN.in.th',
        'type': 'scrapfly',
        'base_url': 'https://www.bnn.in.th/en/p',
        'min_discount_percent': 50,  # BNN specific - very high discounts
    },

    'homepro': {
        'enabled': True,
        'name': 'HomePro.co.th',
        'type': 'requests',
        'timeout': 30,
        'min_discount_percent': 20,
    },

    'jaymart': {
        'enabled': True,
        'name': 'JaymartStore.com',
        'type': 'direct_api',
        'base_url': 'https://jaymart-ecom.pams.ai/api',
        'min_discount_percent': 20,
    },

    'jib': {
        'enabled': True,
        'name': 'JIB.co.th',
        'type': 'selenium',
        'timeout': 30,
        'min_discount_percent': 20,
        # ✅ FIXED: Removed 'min_price': 1000 - now uses global 500
        'categories': {
            "Apple Products": "https://www.jib.co.th/web/product/product_list/1/1418",
            "Notebooks": "https://www.jib.co.th/web/product/product_list/1/24",
            "Desktops": "https://www.jib.co.th/web/product/product_list/1/1250",
            "Smartphones": "https://www.jib.co.th/web/product/product_list/1/1",
        },
    },

    'toyscentral': {
        'enabled': True,
        'name': 'ToyCentral-TH.com',
        'type': 'direct_api',
        'base_url': 'https://tc-th-api.handelnine.tech/api/custom/products',
        'min_discount_percent': 10,  # Lower threshold for toys
    },

    'advice': {
        'enabled': True,
        'name': 'Advice.co.th',
        'type': 'direct_api_scrapfly',
        'base_url': 'https://prodbackadvice.advice.in.th/api/v1.0.0/product/get',
        'min_discount_percent': 20,
        'categories': {
            'notebooks': 'notebooks',
            'apple-product': 'apple-product',
            'smartphone-tablet': 'smartphone-tablet',
            'desktop-pc-server': 'desktop-pc-server',
        },
    },

    'central': {
        'enabled': True,
        'name': 'Central.co.th',
        'type': 'scrapfly',
        'min_discount_percent': 20,
        'categories': {
            'electronics': 'https://www.central.co.th/th/electronic-gadgets',
            'home-appliances': 'https://www.central.co.th/th/home-appliances',
            'kitchen': 'https://www.central.co.th/th/kitchen-dining',
        },
    },

    'bigc': {
        'enabled': True,
        'name': 'BigC.co.th',
        'type': 'scrapfly_async',
        'min_discount_percent': 20,
        'categories': [
            {
                'url': "https://www.bigc.co.th/category/home-appliances-electronic-products",
                'name': 'home-appliances',
                'max_pages': 59
            },
            {
                'url': "https://www.bigc.co.th/category/smartphone",
                'name': 'smartphone',
                'max_pages': 10
            },
        ],
    },

    'ubuy': {
        'enabled': True,
        'name': 'Ubuy.co.th',
        'type': 'selenium',
        'min_discount_percent': 20,
        'max_pages_per_category': 10,
        'categories': {
            'mobile-phones': '21453',
            'camera': '21454',
            'television': '21455',
            'computer-tablets': '21456',
        },
    },
}

# ============================================================================
# OUTPUT SETTINGS
# ============================================================================
OUTPUT_CONFIG = {
    'base_dir': Path('scraper_results'),
    'create_individual_files': True,  # One JSON per site
    'create_combined_file': True,  # All sites in one JSON
    'create_csv_export': True,  # Export to CSV as well
    'create_html_report': False,  # Disabled - not needed
}

# ============================================================================
# EXECUTION SETTINGS
# ============================================================================
EXECUTION_CONFIG = {
    'run_parallel': False,  # Run scrapers in parallel (experimental)
    'max_workers': 3,  # If parallel, how many at once
    'continue_on_error': True,  # Keep going if one scraper fails
    'save_progress': True,  # Save after each scraper completes
    'verbose': True,  # Detailed logging
}

# ============================================================================
# ALERT THRESHOLDS
# ============================================================================
ALERT_THRESHOLDS = {
    'critical_discount': 70,  # Alert for 70%+ discounts
    'high_discount': 50,  # Alert for 50%+ discounts
    'min_products_for_report': 30,  # Only send report if >= 30 deals found
}
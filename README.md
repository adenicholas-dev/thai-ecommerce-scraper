# Scrapers Directory Setup

## 🎯 Quick Setup Instructions

You have TWO options:

### Option 1: Copy-Paste Adapter (EASIEST - 2 minutes)

For each of your 11 scraper files, simply add this code **at the very end**:

```python
# ============================================================================
# ADAPTER FOR MASTER SCRAPER - ADD THIS AT THE END OF YOUR FILE
# ============================================================================
def scrape_SITENAME():  # Replace SITENAME with: numchai, powerbuy, bnn, etc.
    """Entry point for master scraper"""
    scraper = YourScraperClassName()  # Use your actual class name
    scraper.run()  # or scraper.scrape() - whatever method runs it
    
    # Return the deals - adjust the attribute name if needed
    deals = scraper.all_deals  # or scraper.products, scraper.all_products, etc.
    
    # Add 'site' field if missing
    for deal in deals:
        if 'site' not in deal:
            deal['site'] = 'SiteName.com'  # e.g., 'Numchai.com'
    
    return deals

# Keep your existing if __name__ == '__main__': block
```

### Option 2: Use Wrapper Files (NO CHANGES TO YOUR CODE)

1. Put all your original scraper files in `original_scrapers/` folder
2. Create wrapper files in `scrapers/` that import and adapt them

---

## 📝 Specific Adapters for Each Site

Copy the appropriate code below and paste it at the END of each scraper file:

### 1. Numchai (main.py → numchai_scraper.py)

```python
def scrape_numchai():
    scraper = NumchaiScraper()
    scraper.run()
    for deal in scraper.all_deals:
        deal['site'] = 'Numchai.com'
    return scraper.all_deals

if __name__ == '__main__':
    deals = scrape_numchai()
    print(f"Found {len(deals)} deals")
```

### 2. PowerBuy (powerbuy scraper → powerbuy_scraper.py)

Already returns list directly. Just wrap the main code:

```python
def scrape_powerbuy():
    # Your existing main code here
    return all_discounted_products  # Your variable name

if __name__ == '__main__':
    deals = scrape_powerbuy()
    print(f"Found {len(deals)} deals")
```

### 3. BNN (bnn scraper → bnn_scraper.py)

```python
def scrape_bnn():
    # Run your scraper
    all_products = []  # Your scraping code
    for deal in all_products:
        deal['site'] = 'BNN.in.th'
    return all_products

if __name__ == '__main__':
    deals = scrape_bnn()
    print(f"Found {len(deals)} deals")
```

### 4. HomePro (homepro scraper → homepro_scraper.py)

```python
def scrape_homepro():
    scraper = HomeProScraper()
    scraper.scrape()
    for deal in scraper.products:
        deal['site'] = 'HomePro.co.th'
    return scraper.products

if __name__ == '__main__':
    deals = scrape_homepro()
    print(f"Found {len(deals)} deals")
```

### 5. Jaymart (jaymart scraper → jaymart_scraper.py)

```python
def scrape_jaymart():
    scraper = JaymartElectronicsScraper()
    scraper.scrape()
    for deal in scraper.products:
        deal['site'] = 'JaymartStore.com'
    return scraper.products

if __name__ == '__main__':
    deals = scrape_jaymart()
    print(f"Found {len(deals)} deals")
```

### 6. JIB (jib scraper → jib_scraper.py)

```python
def scrape_jib():
    # Your Selenium scraper code
    all_products = []  # Your variable
    for deal in all_products:
        deal['site'] = 'JIB.co.th'
    return all_products

if __name__ == '__main__':
    deals = scrape_jib()
    print(f"Found {len(deals)} deals")
```

### 7. ToyCentral (toyscentral scraper → toyscentral_scraper.py)

```python
def scrape_toyscentral():
    # Your API scraper code
    all_products = []  # Your variable
    for deal in all_products:
        deal['site'] = 'ToyCentral-TH.com'
    return all_products

if __name__ == '__main__':
    deals = scrape_toyscentral()
    print(f"Found {len(deals)} deals")
```

### 8. Advice (advice scraper → advice_scraper.py)

```python
def scrape_advice():
    scraper = AdviceAPIScraper()
    scraper.scrape()
    for deal in scraper.products:
        deal['site'] = 'Advice.co.th'
    return scraper.products

if __name__ == '__main__':
    deals = scrape_advice()
    print(f"Found {len(deals)} deals")
```

### 9. Central (central scraper → central_scraper.py)

```python
def scrape_central():
    scraper = CentralScraper()
    scraper.run()
    for deal in scraper.all_deals:
        deal['site'] = 'Central.co.th'
    return scraper.all_deals

if __name__ == '__main__':
    deals = scrape_central()
    print(f"Found {len(deals)} deals")
```

### 10. BigC (bigc scraper → bigc_scraper.py)

```python
import asyncio

def scrape_bigc():
    scraper = BigCScraperScrapfly(
        scrapfly_api_key='scp-live-12e1076d237b4140905f8fd2a0d62873',
        min_discount_percent=10
    )
    asyncio.run(scraper.scrape_all_categories())
    for deal in scraper.all_products:
        deal['site'] = 'BigC.co.th'
    return scraper.all_products

if __name__ == '__main__':
    deals = scrape_bigc()
    print(f"Found {len(deals)} deals")
```

### 11. Ubuy (ubuy scraper → ubuy_scraper.py)

```python
def scrape_ubuy():
    scraper = UbuySeleniumScraper()
    scraper.scrape(max_pages=10)
    for deal in scraper.products:
        deal['site'] = 'Ubuy.co.th'
    return scraper.products

if __name__ == '__main__':
    deals = scrape_ubuy()
    print(f"Found {len(deals)} deals")
```

---

## ✅ Testing Individual Scrapers

After adding the adapter, test each one:

```bash
cd scrapers/
python numchai_scraper.py
python powerbuy_scraper.py
# etc.
```

If it prints "Found X deals", it's working! ✅

---

## 🚀 Final Step

Once all scrapers are adapted, run the master scraper:

```bash
python master_scraper.py
```

It will automatically import and run all 11 scrapers! 🎉

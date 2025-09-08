import os
import pandas as pd
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

# ===========================
# تنظیمات اولیه
# ===========================

CHROMEDRIVER_PATH = r"D:\GitHub\chromedriver-win64\chromedriver.exe"  # مسیر chromedriver
CSV_FILE = "products_history.csv"
JSON_FILE = "products_history.json"

# ⚠️ تغییر دهید برای سایت جدید
CATEGORY_URL = "https://www.example.com/category/"
NUM_PAGES = 2

# ⚠️ تغییر دهید برای سایت جدید (CSS Selector لینک محصول)
PRODUCT_LINK_SELECTOR = "a.product-link"

# ⚠️ تغییر دهید برای سایت جدید (CSS Selector در صفحه محصول)
PRODUCT_TITLE_SELECTOR = "h1.product-title"
PRODUCT_PRICE_SELECTOR = "span.product-price"
PRODUCT_STOCK_SELECTOR = "span.stock-status"


# ===========================
# تابع راه‌اندازی مرورگر
# ===========================
def init_driver():
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # برای تست اول خاموش بذار
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1920,1080")

    # User-Agent واقعی (می‌توانی تغییر بدهی)
    chrome_options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36"
    )

    service = Service(CHROMEDRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver


# ===========================
# تابع اصلی اسکرپینگ
# ===========================
def scrape_site():
    print("🚀 شروع اسکرپ سایت")
    driver = init_driver()
    product_links = set()
    all_products = []

    # جمع‌آوری لینک محصولات
    for page in range(1, NUM_PAGES + 1):
        url = f"{CATEGORY_URL}?page={page}"
        print(f"🔎 باز کردن صفحه {page}: {url}")
        driver.get(url)

        # صبر برای بارگذاری JS
        time.sleep(5)

        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, PRODUCT_LINK_SELECTOR))
            )
            print(f"✅ صفحه {page} بارگذاری شد")
        except:
            print(f"❌ بارگذاری صفحه {page} موفق نبود")
            continue

        soup = BeautifulSoup(driver.page_source, "html.parser")
        links = soup.select(PRODUCT_LINK_SELECTOR)
        for a in links:
            href = a.get("href")
            if href:
                product_links.add(href if href.startswith("http") else CATEGORY_URL + href)

    print(f"💡 تعداد لینک محصولات جمع‌آوری شد: {len(product_links)}")

    # استخراج اطلاعات محصول‌ها
    for idx, url in enumerate(product_links, start=1):
        print(f"📦 ({idx}/{len(product_links)}) باز کردن محصول: {url}")
        driver.get(url)
        time.sleep(3)
        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, PRODUCT_TITLE_SELECTOR))
            )
            soup = BeautifulSoup(driver.page_source, "html.parser")
            product_info = {
                "title": soup.select_one(PRODUCT_TITLE_SELECTOR).get_text(strip=True)
                if soup.select_one(PRODUCT_TITLE_SELECTOR)
                else "نامشخص",
                "price": soup.select_one(PRODUCT_PRICE_SELECTOR).get_text(strip=True)
                if soup.select_one(PRODUCT_PRICE_SELECTOR)
                else "نامشخص",
                "stock": soup.select_one(PRODUCT_STOCK_SELECTOR).get_text(strip=True)
                if soup.select_one(PRODUCT_STOCK_SELECTOR)
                else "نامشخص",
                "url": url
            }
            all_products.append(product_info)
            print(f"✅ جمع‌آوری شد: {product_info['title']}")
        except Exception as e:
            print(f"❌ خطا در {url}: {e}")

    driver.quit()

    # بارگذاری داده‌های قبلی
    if os.path.exists(CSV_FILE) and os.path.getsize(CSV_FILE) > 0:
        old_df = pd.read_csv(CSV_FILE)
    else:
        old_df = pd.DataFrame()

    # ترکیب و حذف تکراری
    new_df = pd.DataFrame(all_products)
    combined_df = pd.concat([old_df, new_df], ignore_index=True)
    combined_df.drop_duplicates(subset=["url", "price"], keep="last", inplace=True)

    # ذخیره خروجی
    combined_df.to_csv(CSV_FILE, index=False)
    combined_df.to_json(JSON_FILE, orient="records", force_ascii=False, indent=2)
    print(f"✅ همه اطلاعات در {CSV_FILE} و {JSON_FILE} ذخیره شدند")


# ===========================
# اجرای اصلی
# ===========================
if __name__ == "__main__":
    scrape_site()

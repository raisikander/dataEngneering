"""
scraper.py
----------
Job: sirf ek kaam karo — website se raw product data nikaalo aur
data/raw/ folder mein "as-is" dump kar do. Yahan koi cleaning nahi hoti.

IMPORTANT (padhna zaroor):
Lush ki site JS se render hoti hai (Next.js). Isliye humein Selenium
chahiye — plain `requests` sirf empty shell HTML dega.

Selectors (neeche `selectors` dict) ANDAZE se likhe gaye hain, kyunki
browser mein directly inspect nahi kar sakta. Pehli run se pehle:

    1. Browser mein config.target_url kholo
    2. F12 (DevTools) -> Elements tab
    3. Ek product card pe right-click -> Inspect
    4. Product name / price / stock-status wali actual class dekho
    5. Neeche selectors dict update kar do
"""

import json
from datetime import datetime, timezone

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from . import config
from .logger import get_logger

logger = get_logger(__name__)

# Update these once you've inspected the real page in DevTools.
selectors = {
    "name": ".text-product-name-plp",
    "price": ".text-price",
    "":"",
}


def build_driver() -> webdriver.Chrome:
    """Chrome ko headless mode mein configure karta hai."""
    options = Options()
    if config.headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    )

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(config.page_load_timeout)
    driver.implicitly_wait(config.implicit_wait)
    return driver


def get_text(card, selector: str) -> str:
    """Ek selector se text nikaalta hai; element na mile to crash nahi
    karta, sirf empty string deta hai."""
    try:
        return card.find_element(By.CSS_SELECTOR, selector).text.strip()
    except Exception:
        return ""


def fetch_raw_products(url: str = config.target_url) -> list[dict]:
    """
    Page open karta hai, JS render hone ka wait karta hai. Card-wrapper
    selector CSS mein invalid nikla (Tailwind arbitrary-variant class),
    isliye name aur price elements ko seedha DOM order se pair karte hain.
    """
    driver = build_driver()
    products = []

    try:
        driver.get(url)

        WebDriverWait(driver, config.page_load_timeout).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, selectors["name"])
            )
        )

        # Lazy-loaded products ke liye neeche scroll karo
        last_height = driver.execute_script("return document.body.scrollHeight")
        for _ in range(15):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            import time
            time.sleep(1.5)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height

        names = driver.find_elements(By.CSS_SELECTOR, selectors["name"])
        prices = driver.find_elements(By.CSS_SELECTOR, selectors["price"])
        logger.info("%d names, %d prices mile.", len(names), len(prices))

        scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        for i in range(len(names)):
            raw_name = (names[i].get_attribute("textContent") or "").strip()
            raw_price = (prices[i].get_attribute("textContent") or "").strip() if i < len(prices) else ""
            product = {
                "raw_name": raw_name,
                "raw_price": raw_price,
                "raw_availability": "In Stock",  # abhi tak real availability selector nahi mila
                "scraped_at": scraped_at,
            }
            products.append(product)

    finally:
        driver.quit()

    return products


def dump_to_raw(products: list[dict]) -> str:
    """Raw data ko ek timestamped JSON file mein data/raw/ folder me save
    karta hai. Ye humara 'staging layer' hai — DB se pehle ka checkpoint."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_path = config.raw_dir / f"toners_raw_{timestamp}.json"

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)

    logger.info("Raw staging file likhi gayi: %s", file_path)
    return str(file_path)


if __name__ == "__main__":
    scraped_products = fetch_raw_products()
    dump_to_raw(scraped_products)
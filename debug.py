"""
debug_inspect.py
-----------------
Ye ek helper/debug script hai — humari asal pipeline ka hissa nahi hai.
Kaam: page ko Selenium se poora render karo (JS chal jane do), phir:

    1. Poora rendered HTML `data/raw/page_source_debug.html` mein save karo
       (tum ye file browser mein khol ke Ctrl+F se "toner" search kar sakte ho)
    2. Har us element ko print karo jiski class ya data-testid mein
       "product", "tile", "card", ya "item" jaisa word ho — ye candidates
       hain jo product card ho sakte hain

Run karo:
    python debug_inspect.py

Phir output mein dekho kaunsi class repeat ho rahi hai (usually 20-30 baar,
kyunki utne hi products hain page pe) — wahi tumhara asli `product_card`
selector hai. Wahi class `scraper/scraper.py` ke `selectors` dict mein daal do.
"""

import re
import time
from collections import Counter

from selenium.webdriver.common.by import By

from scraper.scraper import build_driver
from scraper import config

KEYWORDS = [
    "product", "tile", "card", "item",
    "price", "stock", "avail", "name", "sku", "grid",
]


def scroll_to_load_everything(driver) -> None:
    """Bohot saari e-commerce sites lazy-load karti hain — jab tum scroll
    karte ho tabhi agle products load hote hain. Ye function page ko
    neeche tak scroll karta hai taake SAARE products render ho jayein,
    na ki sirf pehli screen wale 4."""
    print("Scrolling down to trigger lazy-loading of all products...")
    last_height = driver.execute_script("return document.body.scrollHeight")

    for _ in range(15):  # zyada se zyada 15 baar scroll try karo
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)  # naye products load hone ka time do

        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break  # page aur neeche nahi gaya, matlab sab load ho chuka
        last_height = new_height

    # end mein wapas top pe le aao (sirf clean rakhne ke liye)
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(1)


def main() -> None:
    driver = build_driver()

    try:
        print(f"Opening: {config.target_url}")
        driver.get(config.target_url)

        # JS ko products render karne ka thoda extra time do
        print("Waiting 5 seconds for initial JavaScript render...")
        time.sleep(5)

        scroll_to_load_everything(driver)

        # 1) Poora HTML save karo taake tum khud bhi browse kar sako
        html = driver.page_source
        out_path = config.raw_dir / "page_source_debug.html"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"\nFull rendered HTML saved to: {out_path}")
        print("(Isko apne normal browser mein khol ke Ctrl+F se 'toner' ya")
        print(" product ka naam search karo, phir uske parent tag ki class dekho)\n")

        # 2) Candidate elements dhoondo — jinki class/data-testid mein
        #    product/tile/card/item jaisa word ho
        all_elements = driver.find_elements(By.CSS_SELECTOR, "[class], [data-testid]")
        class_counter = Counter()

        for el in all_elements:
            class_attr = (el.get_attribute("class") or "")
            testid_attr = (el.get_attribute("data-testid") or "")
            combined = f"{class_attr} {testid_attr}".lower()

            if any(keyword in combined for keyword in KEYWORDS):
                # class ko normalize karo (multiple classes ho sakti hain)
                for token in class_attr.split():
                    if any(keyword in token.lower() for keyword in KEYWORDS):
                        class_counter[f"class={token}"] += 1
                if testid_attr and any(k in testid_attr.lower() for k in KEYWORDS):
                    class_counter[f"data-testid={testid_attr}"] += 1

        print("=== Candidate selectors (jitni baar repeat hue) ===")
        print("(jo selector tumhare products ki ginti ke barabar repeat ho raha")
        print(" hai — jaise 24 baar agar page pe 24 products hain — wahi sahi hai)\n")

        for selector, count in class_counter.most_common(20):
            print(f"  {count:>3}x   {selector}")

        if not class_counter:
            print("  Koi candidate nahi mila. Site ne class naming scheme")
            print("  alag rakha hoga — is case mein saved HTML file khol ke")
            print("  manually dekhna padega (step 1 wali file).")

        # 3) Price ki class kabhi "price" word use nahi karti (jaisa humne
        #    dekha) — isliye class ke naam ki bajaye, TEXT content mein
        #    "£" symbol dhoondte hain. Jo class isme sabse zyada baar
        #    repeat ho, wahi price selector hai.
        print("\n=== Price candidates (jinke text mein '£' hai) ===")
        price_pattern = re.compile(r"£\s?\d+")
        price_class_counter = Counter()

        text_elements = driver.find_elements(By.CSS_SELECTOR, "[class]")
        for el in text_elements:
            text = el.text.strip()
            if text and price_pattern.search(text) and len(text) < 15:
                class_attr = el.get_attribute("class") or ""
                # sabse chhota/innermost class token le lo (usually asal element)
                first_class = class_attr.split()[0] if class_attr else "(no class)"
                price_class_counter[first_class] += 1

        for selector, count in price_class_counter.most_common(10):
            print(f"  {count:>3}x   class={selector}")

        if not price_class_counter:
            print("  '£' wala koi element nahi mila. Ho sakta hai price")
            print("  kisi image ke andar ho, ya alag currency format ho.")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
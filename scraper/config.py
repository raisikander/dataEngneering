"""
config.py
---------
Saari settings .env file se load hoti hain — koi bhi cheez (URL, DB
password, waghera) code mein hardcode nahi karte. Isse do fayde:
    1. .env ko git mein commit nahi karte (secrets safe rehte hain)
    2. Laptop badalne pe sirf .env copy karo, code touch nahi karna padta
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# project ka root folder (scraper/ se ek level upar) — .env yahin milegi
project_root = Path(__file__).resolve().parent.parent
load_dotenv(project_root / ".env")

# ---- Target website ----
target_url = os.getenv("TARGET_URL", "https://www.lush.com/uk/en/c/toners")

# ---- Project paths (structure ke hisaab se) ----
data_dir = project_root / "data"
raw_dir = data_dir / "raw"
cleaned_dir = data_dir / "cleaned"

raw_dir.mkdir(parents=True, exist_ok=True)
cleaned_dir.mkdir(parents=True, exist_ok=True)

# ---- Selenium settings ----
headless = os.getenv("HEADLESS", "True").lower() == "true"
page_load_timeout = int(os.getenv("PAGE_LOAD_TIMEOUT", "20"))
implicit_wait = int(os.getenv("IMPLICIT_WAIT", "10"))

# ---- Database settings (SQLite) ----
db_path = data_dir / os.getenv("DB_NAME", "lush_toners.db")

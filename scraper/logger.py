"""
logger.py
---------
print() statements ki jagah proper logging use karte hain, taake:
    1. logs/ folder mein history save rahe (Airflow run ke baad bhi dekh sako)
    2. terminal pe bhi real-time dikhta rahe

Har module apna logger `get_logger(__name__)` se leta hai.
"""

import logging
from pathlib import Path

log_dir = Path(__file__).resolve().parent.parent / "logs"
log_dir.mkdir(parents=True, exist_ok=True)
log_file = log_dir / "pipeline.log"


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger  # pehle se configured hai, dobara handler mat lagao

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger

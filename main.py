"""Checks the store's prices, and emails an alert when watched books get cheaper."""

import logging
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

from alerts import email_html, email_text, find_drops, load_watchlist
from mailer import send_email
from scraper import CATEGORY_URL, scrape
from storage import connect, latest_prices, record_alerts, save_check

HERE = Path(__file__).parent
LOG_FILE = HERE / "tracker.log"
LOCK_FILE = HERE / "tracker.lock"
logger = logging.getLogger(__name__)


def setup_logging() -> None:
    """Shows each step on screen, and keeps it in a log file that rotates."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            RotatingFileHandler(
                LOG_FILE, maxBytes=100_000, backupCount=3, encoding="utf-8"
            ),
        ],
    )


def check_prices() -> None:
    """Scrapes the prices, saves them, and emails any new drops."""
    products = scrape(CATEGORY_URL)
    checked_at = datetime.now().isoformat(timespec="seconds")
    connection = connect()
    with connection:
        save_check(connection, products, checked_at)
        drops = find_drops(latest_prices(connection), load_watchlist())
        for drop in drops:
            logger.info(
                f"Drop: {drop.product.name} at {drop.product.price}, {drop.reason}"
            )
        if drops:
            subject = f"Price drops on your watchlist: {len(drops)}"
            send_email(subject, email_text(drops), email_html(drops))
            record_alerts(connection, drops, checked_at)
            logger.info("Alert email sent")
    connection.close()
    logger.info(f"Checked {len(products)} books: {len(drops)} new drops")


def main():
    setup_logging()
    load_dotenv(HERE / ".env")
    try:
        LOCK_FILE.touch(exist_ok=False)
    except FileExistsError:
        logger.warning(f"{LOCK_FILE.name} exists, so another run is still going")
        sys.exit(2)
    try:
        check_prices()
    except OSError:
        logger.exception("The check failed")
        sys.exit(1)
    finally:
        LOCK_FILE.unlink()


if __name__ == "__main__":
    main()

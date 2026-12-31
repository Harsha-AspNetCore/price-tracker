"""Scrapes book prices from the Books to Scrape practice store."""

import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from retry import retry

BASE_URL = "https://books.toscrape.com/"
CATEGORY_URL = BASE_URL + "catalogue/category/books/mystery_3/index.html"
USER_AGENT = "price-tracker/0.1 (learning project; tracker@example.com)"
TIMEOUT = 10
PAUSE_SECONDS = 2
RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


@dataclass
class Product:
    """One product card from the store."""

    name: str
    price: Decimal
    rating: int
    url: str


def site_rules(base_url: str) -> RobotFileParser:
    """Downloads a site's robots.txt file and returns its rules."""
    rules = RobotFileParser(base_url + "robots.txt")
    rules.read()
    return rules


def parse_price(text: str) -> Decimal | None:
    """Turns price text such as '$1,099.99' into a Decimal, or None without a price."""
    digits = "".join(char for char in text if char.isdigit() or char == ".")
    try:
        return Decimal(digits)
    except InvalidOperation:
        return None


def parse_products(soup: BeautifulSoup, page_url: str) -> list[Product]:
    """Turns every product card on a page into a Product, skipping broken cards."""
    products = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        price_tag = card.select_one(".price_color")
        if link is None or price_tag is None:
            continue
        price = parse_price(price_tag.get_text())
        if price is None:
            continue
        rating = 0
        rating_tag = card.select_one(".star-rating")
        if rating_tag is not None:
            rating = RATINGS.get(rating_tag["class"][-1], 0)
        name = link.get("title", link.get_text(strip=True))
        url = urljoin(page_url, link["href"])
        products.append(Product(name, price, rating, url))
    return products


def next_page_url(soup: BeautifulSoup, page_url: str) -> str | None:
    """Returns the full URL of the next page, or None on the last page."""
    link = soup.select_one("li.next a")
    if link is None:
        return None
    return urljoin(page_url, link["href"])


@retry(times=3, delay=5)
def fetch_page(url: str) -> bytes:
    """Downloads one page, naming our scraper in the User-Agent header."""
    headers = {"User-Agent": USER_AGENT}
    response = requests.get(url, headers=headers, timeout=TIMEOUT)
    response.raise_for_status()
    return response.content


def scrape(start_url: str) -> list[Product]:
    """Scrapes every page of a category, following its next links."""
    rules = site_rules(BASE_URL)
    products = []
    url = start_url
    while url is not None:
        if not rules.can_fetch(USER_AGENT, url):
            raise PermissionError(f"robots.txt doesn't allow {url}")
        soup = BeautifulSoup(fetch_page(url), "html.parser")
        products.extend(parse_products(soup, url))
        url = next_page_url(soup, url)
        if url is not None:
            time.sleep(PAUSE_SECONDS)
    return products

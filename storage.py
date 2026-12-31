"""Keeps every product and each of its price checks in a SQLite database."""

import sqlite3
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from scraper import Product

DB_FILE = Path(__file__).parent / "prices.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    url TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    rating INTEGER NOT NULL,
    last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS price_checks (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products (id),
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    checked_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products (id),
    price_cents INTEGER NOT NULL,
    sent_at TEXT NOT NULL
);
"""
SAVE_PRODUCT = """
INSERT INTO products (url, name, rating, last_seen) VALUES (?, ?, ?, ?)
ON CONFLICT (url) DO UPDATE SET
    name = excluded.name, rating = excluded.rating, last_seen = excluded.last_seen
RETURNING id
"""
LATEST_PRICES = """
SELECT p.id, p.name, p.url,
    (SELECT c.price_cents FROM price_checks AS c WHERE c.product_id = p.id
        ORDER BY c.id DESC LIMIT 1) AS latest_cents,
    (SELECT c.price_cents FROM price_checks AS c WHERE c.product_id = p.id
        ORDER BY c.id DESC LIMIT 1 OFFSET 1) AS previous_cents,
    (SELECT a.price_cents FROM alerts AS a WHERE a.product_id = p.id
        ORDER BY a.id DESC LIMIT 1) AS alert_cents
FROM products AS p
ORDER BY p.name
"""


@dataclass
class PriceHistory:
    """A product with its latest price, the price before it, and its last alert."""

    product_id: int
    name: str
    url: str
    price: Decimal
    previous: Decimal | None
    last_alert: Decimal | None


def connect(path: Path = DB_FILE) -> sqlite3.Connection:
    """Opens the database, creating its tables on the first run."""
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection


def to_price(cents: int | None) -> Decimal | None:
    """Turns whole cents from the database back into a Decimal price."""
    if cents is None:
        return None
    return Decimal(cents) / 100


def save_check(
    connection: sqlite3.Connection, products: list[Product], checked_at: str
) -> None:
    """Saves one price check of every product, inside the caller's transaction."""
    for product in products:
        values = (product.url, product.name, product.rating, checked_at)
        product_id = connection.execute(SAVE_PRODUCT, values).fetchone()["id"]
        connection.execute(
            "INSERT INTO price_checks (product_id, price_cents, checked_at) "
            "VALUES (?, ?, ?)",
            (product_id, int(product.price * 100), checked_at),
        )


def latest_prices(connection: sqlite3.Connection) -> list[PriceHistory]:
    """Returns every product with its latest and previous price."""
    history = []
    for row in connection.execute(LATEST_PRICES):
        history.append(
            PriceHistory(
                row["id"],
                row["name"],
                row["url"],
                to_price(row["latest_cents"]),
                to_price(row["previous_cents"]),
                to_price(row["alert_cents"]),
            )
        )
    return history


def record_alerts(connection: sqlite3.Connection, drops: list, sent_at: str) -> None:
    """Remembers the price of each alert, so the same price never alerts twice."""
    for drop in drops:
        connection.execute(
            "INSERT INTO alerts (product_id, price_cents, sent_at) VALUES (?, ?, ?)",
            (drop.product.product_id, int(drop.product.price * 100), sent_at),
        )

"""Decides which watched products deserve a price drop alert, and writes the alert."""

import csv
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from storage import PriceHistory

HERE = Path(__file__).parent
WATCHLIST_FILE = HERE / "watchlist.csv"
MIN_DROP_PERCENT = Decimal(10)
templates = Environment(
    loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape()
)


@dataclass
class Drop:
    """A watched product whose price deserves an alert, and the reason why."""

    product: PriceHistory
    reason: str


def load_watchlist(path: Path = WATCHLIST_FILE) -> dict[str, Decimal]:
    """Returns the target price of each watched product, keyed by its URL."""
    with open(path, newline="", encoding="utf-8") as file:
        return {row["url"]: Decimal(row["target"]) for row in csv.DictReader(file)}


def alert_reason(
    price: Decimal,
    previous: Decimal | None,
    target: Decimal,
    min_drop_percent: Decimal,
    last_alert: Decimal | None,
) -> str | None:
    """Returns why a price deserves an alert, or None when it doesn't."""
    if price == last_alert:
        return None
    if price <= target:
        return f"at or below your target of {target}"
    if previous is None:
        return None
    drop_percent = (previous - price) / previous * 100
    if drop_percent >= min_drop_percent:
        return f"down {drop_percent:.0f}% since the last check"
    return None


def find_drops(
    history: list[PriceHistory], watchlist: dict[str, Decimal]
) -> list[Drop]:
    """Returns a Drop for each watched product whose price deserves an alert."""
    drops = []
    for product in history:
        if product.url not in watchlist:
            continue
        target = watchlist[product.url]
        reason = alert_reason(
            product.price,
            product.previous,
            target,
            MIN_DROP_PERCENT,
            product.last_alert,
        )
        if reason is not None:
            drops.append(Drop(product, reason))
    return drops


def email_text(drops: list[Drop]) -> str:
    """Returns the alert as plain text, with one paragraph per book."""
    text = "Price drops on your watchlist:\n"
    for drop in drops:
        text += f"\n{drop.product.name}: {drop.product.price}, {drop.reason}\n"
        text += f"{drop.product.url}\n"
    return text


def email_html(drops: list[Drop]) -> str:
    """Returns the alert as HTML, with the drops in a table."""
    return templates.get_template("alert.html").render(drops=drops)

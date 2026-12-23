"""Single-page laptop tracker. All dependencies beyond Python are optional offline."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import math
from pathlib import Path
import re
import sqlite3
import sys
import time
from urllib.parse import urljoin, urlsplit

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data/laptops.db"
URL = "https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops"
UA = ("EcommercePriceTracker/1.0 (+https://github.com/Taeganirving/"
      "Ecommerce-Price-Tracker; educational sandbox scraper)")


def fetch_html(url, timeout=10, session=None, sleep=time.sleep):
    import requests

    client = session or requests
    for attempt in range(3):
        try:
            response = client.get(url, headers={"User-Agent": UA}, timeout=timeout)
            response.raise_for_status()
            return response.text
        except requests.HTTPError as error:
            if attempt == 2 or error.response is None or not 500 <= error.response.status_code < 600:
                raise
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


_AMOUNT = r"\$?\s*(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?"


def parse_price(text):
    if not isinstance(text, str):
        return None
    match = re.fullmatch(rf"(?:from\s+)?({_AMOUNT})(?:\s*(?:[-–—]|to)\s*{_AMOUNT})?",
                         text.strip(), re.I)
    if match:
        value = float(match[1].replace("$", "").replace(",", ""))
        if math.isfinite(value) and value > 0:
            return value
    return None


def stable_listing_id(title, source_url):
    slug = urlsplit(source_url).path.rstrip("/").split("/")[-1].strip().casefold()
    if slug:
        return slug
    return _title_hash(title, source_url)


def _title_hash(title, source_url):
    normalized = " ".join(title.casefold().split())
    return sha256(f"{normalized}|{source_url}".encode()).hexdigest()[:16]


class CardParser(HTMLParser):
    """Track open elements within a card, including nested title/price markup."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.cards = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if not self.stack:
            if "product-wrapper" not in classes:
                return
            self.cards.append({})
        if tag in "area base br col embed hr img input link meta param source track wbr".split():
            return
        card = self.cards[-1]
        field = None
        if tag == "a" and "title" in classes:
            field = "title"
            card.setdefault("href", attrs.get("href"))
        elif tag == "h4" and "price" in classes:
            field = "price"
        elif "pull-right" in classes:
            field = "fallback"
        if field in card:
            field = None
        if field:
            card[field] = ""
        self.stack.append((tag, field))

    def handle_data(self, data):
        for _, field in self.stack:
            if field:
                self.cards[-1][field] += data

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()


def _cards(html):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        parser = CardParser()
        parser.feed(html)
        parser.close()
        yield from parser.cards
        return
    for card in BeautifulSoup(html, "html.parser").select(".product-wrapper"):
        link = card.select_one("a.title")
        price = card.select_one("h4.price") or card.select_one(".pull-right")
        yield {"href": link.get("href") if link else None,
               "title": link.get_text() if link else "",
               "price": price.get_text() if price else ""}


def parse_listings(html, base_url):
    rows = []
    skipped = 0
    for card in _cards(html):
        title = " ".join(card.get("title", "").split())
        price = parse_price(card.get("price", card.get("fallback")))
        href = (card.get("href") or "").strip()
        try:
            source = urljoin(base_url, href)
            parts = urlsplit(source)
            valid = parts.scheme in ("http", "https") and parts.hostname
        except ValueError:
            valid = False
        if not title or price is None or not valid:
            skipped += 1
            continue
        # A page URL without a product href must never become a shared slug.
        if not href or not urlsplit(href).path:
            key = _title_hash(title, source)
        else:
            key = stable_listing_id(title, source)
        rows.append(dict(listing_id=key, title=title, price=price, source_url=source))
    return rows, skipped


def _validated(rows):
    for row in rows:
        fields = ("listing_id", "title", "source_url")
        if not all(isinstance(row.get(k), str) and row[k].strip() for k in fields):
            continue
        price = row.get("price")
        if isinstance(price, str):
            price = parse_price(price)
        if type(price) in (int, float) and math.isfinite(price) and price > 0:
            yield dict({k: row[k].strip() for k in fields}, price=float(price))


def clean_listings(rows):
    return list({row["listing_id"]: row for row in _validated(rows)}.values())


def clean_with_polars(rows):
    import polars as pl

    valid = list(_validated(rows))
    if not valid:
        return []
    return (pl.DataFrame(valid).group_by("listing_id", maintain_order=True)
            .agg(pl.all().last()).to_dicts())


SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
    listing_id TEXT PRIMARY KEY NOT NULL,
    title TEXT NOT NULL,
    source_url TEXT NOT NULL,
    price REAL NOT NULL CHECK(price > 0),
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY,
    listing_id TEXT NOT NULL REFERENCES listings(listing_id),
    price REAL NOT NULL CHECK(price > 0),
    scraped_at TEXT NOT NULL,
    source_url TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS history_time ON price_history(listing_id, scraped_at);
"""


def _connect(db_path):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(db_path)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db(db_path=DEFAULT_DB):
    with closing(_connect(db_path)) as db, db:
        db.executescript("BEGIN IMMEDIATE; " + SCHEMA)


def load_listings(rows, db_path, scraped_at):
    stats = dict(inserted=0, updated=0, history_appended=0, unchanged=0)
    with closing(_connect(db_path)) as db, db:
        db.executescript("BEGIN IMMEDIATE; " + SCHEMA)
        for row in rows:
            old = db.execute("SELECT price FROM listings WHERE listing_id = ?",
                             (row["listing_id"],)).fetchone()
            values = dict(row, seen=scraped_at)
            db.execute("""
                INSERT INTO listings (listing_id,title,source_url,price,first_seen_at,last_seen_at)
                VALUES (:listing_id,:title,:source_url,:price,:seen,:seen)
                ON CONFLICT(listing_id) DO UPDATE SET
                    title=excluded.title, source_url=excluded.source_url,
                    price=excluded.price, last_seen_at=excluded.last_seen_at
            """, values)
            if old and old[0] == row["price"]:
                stats["unchanged"] += 1
                continue
            stats["updated" if old else "inserted"] += 1
            db.execute("""
                INSERT INTO price_history (listing_id,price,scraped_at,source_url)
                VALUES (:listing_id,:price,:seen,:source_url)
            """, values)
            stats["history_appended"] += 1
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--url", default=URL)
    parser.add_argument("--html-file", type=Path)
    parser.add_argument("--timeout", type=float, default=10)
    args = parser.parse_args(argv)
    try:
        if args.html_file:
            html = args.html_file.read_text(encoding="utf-8")
        else:
            html = fetch_html(args.url, args.timeout)
        rows, skipped = parse_listings(html, args.url)
        try:
            cleaned = clean_with_polars(rows)
        except ImportError:
            print("Polars unavailable. Using Python cleaning.")
            cleaned = clean_listings(rows)
        print(f"valid={len(cleaned)} skipped={skipped} duplicates={len(rows)-len(cleaned)}")
        if not cleaned:
            return 1
        stats = load_listings(cleaned, args.db, datetime.now(timezone.utc).isoformat())
        print(" ".join(f"{key}={value}" for key, value in stats.items()))
    except (ImportError, OSError, ValueError, sqlite3.Error) as error:
        print(f"Pipeline failed ({type(error).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

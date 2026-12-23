import importlib.util
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import scraper as s

HTML = (ROOT / "tests/fixtures/laptops.html").read_text(encoding="utf-8")


class ScraperTests(unittest.TestCase):
    def test_import(self):
        code = """
import sqlite3, sys
from unittest.mock import patch
with patch.object(sqlite3, 'connect') as connect:
    import src.scraper, src.init_db
    connect.assert_not_called()
assert not {'requests', 'bs4', 'polars'} & sys.modules.keys()
"""
        self.assertEqual(subprocess.check_output([sys.executable, "-BS", "-c", code], cwd=ROOT), b"")

    def test_prices(self):
        for text, value in [("$1,299.99", 1299.99), ("from $499", 499), ("$12-$15", 12)]:
            self.assertEqual(s.parse_price(text), value)
        for bad in ("", None, "$0", "-$50", "$-1", "1,20", "TBD", "NaN"):
            self.assertIsNone(s.parse_price(bad))

    def test_cards(self):
        rows, skipped = s.parse_listings(HTML, s.URL)
        self.assertEqual(skipped, 3)
        self.assertEqual([(r["listing_id"], r["price"]) for r in rows],
                         [("a", 1299.99), ("b", 499), ("c", 300)])
        self.assertEqual(rows[0]["title"], rows[1]["title"])
        reverse = "\n".join(reversed(HTML.splitlines()))
        with patch.dict(sys.modules, {"bs4": None}):
            self.assertEqual(s.parse_listings(reverse, s.URL), (rows[::-1], 3))

    def test_identity(self):
        html = '<div class="product-wrapper"><a class="title" {}> A B </a><h4 class="price">$1</h4></div>'
        row = s.parse_listings(html.format('href="/p/ABC/?x"'), s.URL)[0][0]
        self.assertEqual(row["listing_id"], "abc")
        self.assertEqual(row["source_url"], "https://webscraper.io/p/ABC/?x")
        key = s.parse_listings(html.format(""), s.URL)[0][0]["listing_id"]
        self.assertEqual(len(key), 16)
        self.assertEqual(key, s.parse_listings(html.format("").replace("A B", "a  b"), s.URL)[0][0]["listing_id"])

    def test_clean(self):
        rows, _ = s.parse_listings(HTML, s.URL)
        change = dict(rows[0], price=99)
        self.assertEqual(s.clean_listings(rows + [change, {}, dict(change, price=-1)]),
                         [change, *rows[1:]])

    @unittest.skipUnless(importlib.util.find_spec("polars"), "Polars unavailable")
    def test_polars(self):
        rows, _ = s.parse_listings(HTML, s.URL)
        rows.extend([dict(rows[0], price=99), {}])
        self.assertEqual(s.clean_with_polars(rows), s.clean_listings(rows))

    def test_history(self):
        rows, _ = s.parse_listings(HTML, s.URL)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.db"
            self.assertEqual(s.load_listings(rows, path, "2026-01-01")["inserted"], 3)
            self.assertEqual(s.load_listings(rows, path, "2026-01-01")["history_appended"], 0)
            rows[0]["price"] = 900
            rows[1]["title"] = "Renamed"
            self.assertEqual(s.load_listings(rows, path, "2026-01-02"),
                             dict(inserted=0, updated=1, history_appended=1, unchanged=2))
            with self.assertRaises(sqlite3.IntegrityError):
                s.load_listings([dict(rows[0], price=10), dict(rows[1], price=-1)], path, "2026-01-03")
            db = sqlite3.connect(path)
            try:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM price_history").fetchone(), (4,))
                self.assertEqual(db.execute("SELECT DISTINCT first_seen_at,last_seen_at FROM listings").fetchall(),
                                 [("2026-01-01", "2026-01-02")])
            finally:
                db.close()

    def test_fetch(self):
        import requests
        session, sleep = Mock(), Mock()
        response = session.get.return_value
        response.text = HTML
        response.status_code = 503
        error = requests.HTTPError(response=response)
        response.raise_for_status.side_effect = [error, None]
        self.assertEqual(s.fetch_html(s.URL, 7, session, sleep), HTML)
        session.get.assert_called_with(s.URL, timeout=7, headers={"User-Agent": s.UA})
        self.assertIn("EcommercePriceTracker/1.0", s.UA)
        sleep.assert_called_once_with(1)
        response.status_code = 404
        response.raise_for_status.side_effect = error
        with self.assertRaises(requests.HTTPError):
            s.fetch_html(s.URL, session=session, sleep=sleep)
        self.assertEqual(session.get.call_count, 3)
        session.get.side_effect = requests.Timeout()
        with self.assertRaises(requests.Timeout):
            s.fetch_html(s.URL, session=session, sleep=sleep)
        self.assertEqual(session.get.call_count, 6)

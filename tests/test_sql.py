from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.scraper import init_db, load_listings


class SQLTests(unittest.TestCase):
    def test_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.db"
            init_db(path)
            for day, price in enumerate([120, 100, 75], 1):
                row = dict(listing_id="a", title="A", source_url="https://example.invalid/a", price=price)
                load_listings([row], path, f"2026-01-0{day}")
            with closing(sqlite3.connect(path)) as db:
                db.executescript((ROOT / "sql/analysis_queries.sql").read_text())
                queries = (ROOT / "sql/price_history.sql").read_text().split(";")
                results = [db.execute(q).fetchall() for q in queries if q.strip()]
                self.assertEqual(results[1], [("a", 100, 75, 25, 25)])
                self.assertEqual(results[2], [("a", 120, 75, -37.5)])

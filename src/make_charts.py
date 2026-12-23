"""Replay synthetic observations and render the SQL reports offline."""
from contextlib import closing
import csv
from itertools import groupby
from operator import itemgetter
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

if __package__:
    from .scraper import clean_listings, load_listings
else:
    from scraper import clean_listings, load_listings

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/assets"
COLORS = ["#116c67", "#a33e21", "#5446a7", "#006ba6", "#966100", "#903575"]


def label(x, y, text, color="#173451", size=16):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{escape(str(text))}</text>'


def save(name, title, marks):
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 420" font-family="sans-serif">',
        f"<title>{escape(title)}</title>",
        '<rect width="760" height="420" fill="#f7fafc"/>',
        label(32, 43, title, size=24),
        *marks,
        label(32, 397, "synthetic sample data", "#526479", 14),
        "</svg>",
    ]
    (ASSETS / f"{name}.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


def report(db, filename, index):
    statement = (ROOT / "sql" / filename).read_text().split(";")[index]
    result = db.execute(statement)
    print(" | ".join(col[0] for col in result.description))
    rows = result.fetchall()
    for row in rows:
        print(" | ".join(map(str, row)))
    return rows


def tiers(rows, date):
    marks = []
    maximum = max(count for _, count, _ in rows)
    for i, (tier, count, _) in enumerate(rows):
        y = 85 + i * 72
        width = 440 * count / maximum
        marks.extend([label(32, y + 25, tier),
                      f'<rect x="155" y="{y}" width="{width}" height="38" rx="6" fill="#116c67"/>',
                      label(170 + width, y + 25, count)])
    save("price-tiers", f"Listings by price tier  /  {date}", marks)


def history(series, dates):
    marks = []
    for tick in range(0, 1201, 300):
        y = 330 - tick / 5
        marks.extend([label(25, y + 5, f"${tick}"),
                      f'<path d="M90 {y}H600" stroke="#cedde6"/>'])
    for i, date in enumerate(dates):
        marks.append(label(90 + i * 160, 360, date, size=14))
    previous_label = 365
    for (name, prices), color in zip(series.items(), COLORS):
        points = [(120 + i * 160, 330 - price / 5) for i, price in enumerate(prices)]
        coords = " ".join(f"{x},{y}" for x, y in points)
        marks.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3"/>')
        for x, y in points:
            marks.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')
        previous_label = min(points[-1][1] + 5, previous_label - 21)
        marks.append(label(617, previous_label, f"{name}  ${prices[-1]:g}", color, 14))
    save("price-history", "Weekly laptop prices  /  USD", marks)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    with (ROOT / "samples/sample_price_history.csv").open(newline="", encoding="utf-8") as file:
        observations = sorted(csv.DictReader(file), key=itemgetter("scraped_at"))
    dates, series = [], {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "sample.db"
        for date, batch in groupby(observations, itemgetter("scraped_at")):
            dates.append(date)
            load_listings(clean_listings(batch), path, date)
            with closing(sqlite3.connect(path)) as db:
                for name, price in db.execute("SELECT title, price FROM listings ORDER BY title"):
                    series.setdefault(name, []).append(price)
        with closing(sqlite3.connect(path)) as db:
            print(f"Synthetic sample data | {dates[0]} to {dates[-1]} | USD")
            tiers(report(db, "analysis_queries.sql", 2), dates[-1])
            print()
            report(db, "price_history.sql", 1)
    history(series, dates)


if __name__ == "__main__":
    main()

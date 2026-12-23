# Ecommerce Price Tracker

Track laptop prices on one [Web Scraper practice page](https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops). Python extracts product cards, validates prices and updates SQLite. SQL compares the latest price with earlier observations. Phase 6 price history is complete.

## Offline demo

From the repository root (`Ecommerce-Price-Tracker`), use Python 3.11+ and SQLite with window functions. These commands use only Python's standard library and the bundled synthetic files. The fixture database stays separate from live observations.

```sh
python3 src/scraper.py --html-file tests/fixtures/laptops.html --db data/demo.db
python3 src/make_charts.py
sqlite3 -header -column data/demo.db
```

At the SQLite prompt run the following commands.

```text
.read sql/analysis_queries.sql
.read sql/price_history.sql
.quit
```

The HTML fixture yields three listings and three skipped cards. Repeating the import refreshes all three with zero new history rows. A single price per listing leaves the drop report empty. The chart script independently replays 24 synthetic CSV observations in date order through the same loader in a temporary database.

## Synthetic results

Six fictional laptops, four weekly dates from June 1 to June 22, 2026. Source file [sample_price_history.csv](samples/sample_price_history.csv) uses example.invalid URLs. No scraped dataset is included.

![Weekly synthetic prices for six laptops. Oak falls from $1,200 to $900 while Fir rises to $850.](docs/assets/price-history.svg)

![Synthetic June 22 inventory with one budget, two mid-range, one premium and two luxury laptops.](docs/assets/price-tiers.svg)

Output from `python3 src/make_charts.py` follows. Drops compare the last two recorded prices, which can span several visits.

```text
Synthetic sample data | 2026-06-01 to 2026-06-22 | USD
price_tier | listing_count | avg_price_in_tier
Budget | 1 | 250.0
Mid-range | 2 | 430.0
Premium | 1 | 600.0
Luxury | 2 | 875.0

listing_id | previous | latest | drop_usd | drop_pct
oak | 1100.0 | 900.0 | 200.0 | 18.18
elm | 700.0 | 600.0 | 100.0 | 14.29
ash | 280.0 | 250.0 | 30.0 | 10.71
birch | 420.0 | 390.0 | 30.0 | 7.14
cedar | 480.0 | 470.0 | 10.0 | 2.08
```

## Setup and tests

Use a virtual environment on macOS or Linux. Installation requires package access. The development requirements include the runtime dependencies.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m pip install -r requirements-dev.txt
python3 -m unittest discover -s tests -v
pytest -q
```

Tests run offline with fake HTTP responses. The fetch test needs Requests. The Polars test skips if unavailable. GitHub Actions runs pytest on pushes and pull requests with Python 3.11 and 3.12.

## Sandbox use and ethics

The default URL targets only the educational sandbox. Check robots.txt, terms of service, API availability and permission before using any new source. Keep requests infrequent. Use no login automation, CAPTCHA or anti-bot bypass, or proxies. No secrets are needed. Requests identifies the project with the EcommercePriceTracker/1.0 User-Agent and repository link. The default timeout is 10 seconds. Connection errors, timeouts and HTTP 5xx responses allow two retries after one and two seconds. There is no scheduled scraping.

```sh
python3 src/init_db.py
python3 src/scraper.py --timeout 10
sqlite3 -header -column data/laptops.db
```

The scraper command above makes a live request. Use the same two SQLite `.read` commands as in the demo. Both scripts accept `--db PATH` and default to `data/laptops.db` relative to the repository root. Initialization is optional because loads create the schema. Use `--url URL` to set the page or, with `--html-file PATH`, the base for relative links. File mode never fetches. Fetch failure or zero valid listings returns a nonzero exit code.

## Data model and limits

| Table | Columns |
| --- | --- |
| listings | listing_id (primary key), title, source_url, price, first_seen_at, last_seen_at |
| price_history | id (primary key), listing_id (foreign key to listings), price, scraped_at, source_url |

Each listing has one or more history rows indexed by listing_id and scraped_at. The loader expects chronological input. One transaction upserts current state and appends history on first sight or a price change. Title-only edits count as unchanged. The CLI records UTC timestamps. History averages weight recorded changes equally and cannot measure visit frequency.

- BeautifulSoup or the standard HTML parser reads one page without pagination. Missing titles and invalid or nonpositive prices count as skipped. Ranges use the first amount. The loader stores USD prices as SQLite REAL values.
- Absolute links supply the case-folded final path segment as ID. Without a product path, the first 16 hex characters of SHA-256 over the normalized title, a pipe and the source URL supply the ID. Title normalization folds case and collapses whitespace. Distinct slugs separate identical titles. Reused slugs can collide across sources. Use a separate database per source.
- Python validates rows. If available, Polars eagerly groups by ID and keeps the last row. Python handles deduplication otherwise.
- Snapshot SQL reports inventory, summary, tiers (cutoffs $300, $500 and $800), outliers above 150% of average, possible bargains below 70% and freshness. Price alone cannot establish quality. History SQL uses LAG for previous prices, reports drops, first-to-latest changes and per-listing statistics, and flags listings unseen for over seven days.

## Roadmap

- [x] Phase 6 — Change-only price history and SQL reports
- [ ] Phase 7 — Dashboard
- [ ] Phase 8 — Alerts

[MIT License](LICENSE) · Copyright (c) 2026 Taegan Irving

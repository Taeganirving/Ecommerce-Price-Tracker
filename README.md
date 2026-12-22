# E-Commerce Price Tracker

An end-to-end data engineering pipeline that scrapes, cleans, stores, and analyzes laptop pricing data from an e-commerce sandbox site.

Built with Python, Polars, SQLite, and SQL — the SQL queries summarize the latest snapshot and highlight deals relative to the current average price.

---

## Tech Stack

| Layer | Tool |
|---|---|
| Scraping | `requests`, `BeautifulSoup4` |
| Transformation | `Polars` |
| Storage | `SQLite` |
| Scheduling (optional) | `cron` |
| Analysis | `SQL` |

---

## Pipeline Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────┐     ┌──────────────┐
│   SCRAPE    │────▶│    TRANSFORM     │────▶│    LOAD     │────▶│   ANALYZE    │
│             │     │                  │     │             │     │              │
│  requests   │     │  Polars cleans   │     │  SQLite     │     │ Snapshot     │
│  + BS4 pull │     │  price strings,  │     │  upsert     │     │ stats and    │
│  raw HTML   │     │  casts types     │     │  by         │     │ deals vs.    │
│             │     │                  │     │ listing_id  │     │ current avg. │
└─────────────┘     └──────────────────┘     └─────────────┘     └──────────────┘
```

---

## Project Structure

```
Ecommerce-Price-Tracker/
├── src/
│   ├── scraper.py            # Scrapes listings and loads into SQLite
│   └── init_db.py            # Initializes the database schema
├── sql/
│   ├── analysis_queries.sql  # Currently empty
│   └── price_history.sql     # Current snapshot queries despite the filename
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Getting Started

**1. Clone the repo**
```bash
git clone https://github.com/Taeganirving/Ecommerce-Price-Tracker.git
cd Ecommerce-Price-Tracker
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Run the scraper**
```bash
python3 src/scraper.py
```

The scraper creates `real_estate.db` in the project root and upserts listings into `property_listings` by `listing_id`. The current code still uses the legacy names `real_estate.db` and `property_listings`.

Only the latest snapshot per listing is stored. Each run overwrites the previous `price` and `scraped_at` for each matching `listing_id`. Phase 6 price history is not implemented yet, so you cannot analyze trends or price drops over time.

**4. Query the data**
```bash
sqlite3 real_estate.db
```
```sql
.mode column
.headers on
.read sql/price_history.sql
```

The six snapshot queries are in `sql/price_history.sql`. `sql/analysis_queries.sql` is currently empty.

---

## Optional Scheduling

For example, this cron entry runs the scraper daily at 9:00 AM after switching to the project root.

```
0 9 * * * cd "/path/to/Ecommerce-Price-Tracker" && /usr/local/bin/python3 src/scraper.py >> "/path/to/cron.log" 2>&1
```

Repeated runs refresh the latest snapshot without building price history.

---

## Sample Query Output

**Market Snapshot**
```
total_listings  avg_price  min_price  max_price
--------------  ---------  ---------  ---------
117             909.39     295.99     1799.0
```

**Price Tier Distribution**
```
price_tier               listing_count  avg_price_in_tier
-----------------------  -------------  -----------------
Budget      (< $300)     3              298.0
Mid-Range   ($300–$500)  35             427.69
Premium     ($500–$800)  11             657.08
Luxury      ($800+)      68             1225.12
```
> 58% of inventory is in the Luxury tier — the market is heavily skewed toward high-end listings.

**Best Value Listings** *(priced below 70% of average)*
```
listing_id  title              price   discount_vs_avg
----------  -----------------  ------  ---------------
item_0      Asus VivoBook      295.99  613.40
item_1      Prestigio Smart    299.00  610.39
item_3      Aspire E1-510      306.99  602.40
```

**Outlier Listings** *(priced above 150% of average)*
```
listing_id  title              price    ratio_to_avg
----------  -----------------  -------  ------------
item_116    Asus ROG Strix     1799.0   1.98
item_114    Asus ROG Strix     1769.0   1.95
item_112    Lenovo Legion      1399.0   1.54
```

---

## Roadmap

- [x] Phase 1 — Web scraper with BeautifulSoup
- [x] Phase 2 — Polars transformation pipeline
- [x] Phase 3 — SQLite storage with upsert logic
- [x] Phase 4 — Optional cron scheduling example
- [x] Phase 5 — SQL market analysis queries
- [ ] Phase 6 — Price history table (not implemented yet)
- [ ] Phase 7 — Visualization dashboard (Matplotlib / Streamlit)
- [ ] Phase 8 — Alert system for significant price drops

---

## Key Design Decisions

**Why Polars over Pandas?**
Polars uses a lazy evaluation model and is significantly faster on larger datasets. Since this pipeline is designed to scale, Polars was chosen from the start to avoid a painful migration later.

**Why `INSERT OR REPLACE` instead of append?**
Using `INSERT OR REPLACE` keeps one row per `listing_id` in `property_listings`.

**Why SQLite?**
SQLite stores the snapshot in a local file and requires no separate database server.

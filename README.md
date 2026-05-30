# 💻 E-Commerce Price Tracker

An end-to-end data engineering pipeline that scrapes, cleans, stores, and analyzes laptop pricing data from an e-commerce sandbox site on a daily automated schedule.

Built with Python, Polars, SQLite, and SQL — designed to track price trends and surface deals over time.

---

## 📦 Tech Stack

| Layer | Tool |
|---|---|
| Scraping | `requests`, `BeautifulSoup4` |
| Transformation | `Polars` |
| Storage | `SQLite` |
| Scheduling | `cron` |
| Analysis | `SQL` |

---

## 🏗️ Pipeline Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────┐     ┌──────────────┐
│   SCRAPE    │────▶│    TRANSFORM     │────▶│    LOAD     │────▶│   ANALYZE    │
│             │     │                  │     │             │     │              │
│  requests   │     │  Polars cleans   │     │  SQLite     │     │  SQL queries │
│  + BS4 pull │     │  price strings,  │     │  upsert     │     │  find deals, │
│  raw HTML   │     │  casts types     │     │  on laptop  │     │  outliers,   │
│             │     │                  │     │  _id key    │     │  trends      │
└─────────────┘     └──────────────────┘     └─────────────┘     └──────────────┘
       ▲
       │
  cron @ 9AM daily
```

---

## 📁 Project Structure

```
ecommerce-price-tracker/
├── src/
│   ├── scraper.py            # Scrapes listings and loads into SQLite
│   └── init_db.py            # Initializes the database schema
├── sql/
│   ├── analysis_queries.sql  # Market analysis SQL queries
│   └── sandbox.sql           # Exploratory query scratch pad
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started

**1. Clone the repo**
```bash
git clone https://github.com/Taeganirving/ecommerce-price-tracker
cd ecommerce-price-tracker
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Run the scraper**
```bash
python3 src/scraper.py
```

This will create `laptops.db` in the project root and upsert all scraped listings.

**4. Query the data**
```bash
sqlite3 laptops.db
```
```sql
.mode column
.headers on
.read sql/analysis_queries.sql
```

---

## ⚙️ Automated Scheduling

The pipeline runs daily at 9:00 AM via cron, continuously building up historical data:

```
0 9 * * * /usr/local/bin/python3 "/path/to/src/scraper.py" >> "/path/to/cron.log" 2>&1
```

Each run upserts listings using `INSERT OR REPLACE`, so re-runs never duplicate data — only `scraped_at` updates to reflect the latest fetch time.

---

## 📊 Sample Query Output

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
laptop_id   title              price   discount_vs_avg
----------  -----------------  ------  ---------------
item_0      Asus VivoBook      295.99  613.40
item_1      Prestigio Smart    299.00  610.39
item_3      Aspire E1-510      306.99  602.40
```

**Outlier Listings** *(priced above 150% of average)*
```
laptop_id   title              price    ratio_to_avg
----------  -----------------  -------  ------------
item_116    Asus ROG Strix     1799.0   1.98
item_114    Asus ROG Strix     1769.0   1.95
item_112    Lenovo Legion      1399.0   1.54
```

---

## 🗺️ Roadmap

- [x] Phase 1 — Web scraper with BeautifulSoup
- [x] Phase 2 — Polars transformation pipeline
- [x] Phase 3 — SQLite storage with upsert logic
- [x] Phase 4 — Automated daily cron scheduling
- [x] Phase 5 — SQL market analysis queries
- [ ] Phase 6 — Price history table to track changes over time
- [ ] Phase 7 — Visualization dashboard (Matplotlib / Streamlit)
- [ ] Phase 8 — Alert system for significant price drops

---

## 💡 Key Design Decisions

**Why Polars over Pandas?**
Polars uses a lazy evaluation model and is significantly faster on larger datasets. Since this pipeline is designed to scale, Polars was chosen from the start to avoid a painful migration later.

**Why `INSERT OR REPLACE` instead of append?**
Appending on each run would duplicate all 117 rows daily. Upserting on `laptop_id` means the table always reflects the latest state — no duplicates, no crashes.

**Why SQLite?**
Zero infrastructure overhead. The pipeline runs locally on a schedule — SQLite is the right tool for a single-node analytical workload. Easy to swap for PostgreSQL later by changing the connection URI.
# Real Estate Market Data Pipeline

An end-to-end data engineering and analytics project designed to track, clean, and analyze local real estate listings over time.

## Tech Stack
* **Language:** Python
* **Libraries:** Requests, BeautifulSoup4, Polars
* **Database:** SQL (PostgreSQL/SQLite)

## Project Architecture (In Progress)
1. **Scrape:** Python extracts unstructured real estate data from the web.
2. **Transform:** Pandas cleans string formats, handles missing values, and fixes data types.
3. **Load:** Data is upserted into a local SQL database to track historical price changes.
4. **Analyze:** SQL queries identify market anomalies, price drops, and neighborhood averages.

*Status: Currently building Phase 1 (Initial Web Scraper).*
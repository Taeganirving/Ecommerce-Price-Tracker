import requests
from bs4 import BeautifulSoup
import polars as pl
import sqlite3
from datetime import datetime

URL = "https://webscraper.io/test-sites/e-commerce/allinone/computers/laptops"
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}

print(f"Fetching data from developer sandbox: {URL}")
response = requests.get(URL, headers=headers)

if response.status_code == 200:
    soup = BeautifulSoup(response.text, 'html.parser')
    cards = soup.find_all('div', class_='product-wrapper')

    raw_data = []
    for index, card in enumerate(cards):
        try:
            link_element = card.find('a', class_='title')

            # FIX 1: data-id doesn't exist on this site — use index-based ID always
            pid = f"item_{index}"

            title = link_element.text.strip() if link_element else "Unknown Laptop"

            price_element = card.find('h4', class_='price') or card.find(class_='pull-right')
            price = price_element.text.strip() if price_element else None

            if price:
                raw_data.append({
                    "listing_id": pid,
                    "title": title,
                    "price": price,
                    "scraped_at": datetime.now()
                })
        except Exception:
            continue

    print(f"Successfully scraped {len(raw_data)} inventory listings!")

    if raw_data:
        df = pl.DataFrame(raw_data)

        cleaned_df = df.with_columns([
            pl.col("price")
                .str.replace_all(r"[$,]", "")
                .cast(pl.Float64)
                .alias("price"),
            pl.col("scraped_at")
                .cast(pl.Utf8)
                .alias("scraped_at")  # SQLite stores datetimes as text
        ])

        print("\n--- Cleaned Polars Sample ---")
        print(cleaned_df.head(5))

        # FIX 2: Use sqlite3 directly with INSERT OR REPLACE for upsert behavior
        print("\nWriting data to SQLite database...")
        try:
            con = sqlite3.connect("real_estate.db")
            cur = con.cursor()

            cur.execute("""
                CREATE TABLE IF NOT EXISTS property_listings (
                    listing_id  TEXT PRIMARY KEY,
                    title       TEXT,
                    price       REAL,
                    scraped_at  TEXT
                )
            """)

            rows = cleaned_df.to_dicts()
            cur.executemany("""
                INSERT OR REPLACE INTO property_listings
                    (listing_id, title, price, scraped_at)
                VALUES
                    (:listing_id, :title, :price, :scraped_at)
            """, rows)

            con.commit()
            con.close()
            print(f"✅ Successfully upserted {len(rows)} listings into the SQL database!")

        except Exception as e:
            print(f"❌ Error writing to database: {e}")

    else:
        print("❌ Pipeline stopped: 0 listings found on sandbox site.")

else:
    print(f"Failed to connect to Sandbox. HTTP Status: {response.status_code}")
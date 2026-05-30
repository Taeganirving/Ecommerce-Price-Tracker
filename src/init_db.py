import sqlite3

# This tells Python to create a real SQL database file in my project folder
conn = sqlite3.connect("real_estate.db")
cursor = conn.cursor()

print("Creating database and tables...")

# SQL query to build the table structure
cursor.execute("""
CREATE TABLE IF NOT EXISTS property_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id TEXT UNIQUE,
    title TEXT,
    price INTEGER,
    scraped_at TIMESTAMP
);
""")

# Save the changes 
conn.commit()
conn.close()

print("✅ Database 'real_estate.db' initialized successfully!")
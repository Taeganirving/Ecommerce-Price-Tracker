-- Most recent observation and preceding recorded price
WITH ranked AS (
    SELECT listing_id, scraped_at, price,
           LAG(price) OVER (PARTITION BY listing_id ORDER BY scraped_at, id) AS previous,
           ROW_NUMBER() OVER (PARTITION BY listing_id ORDER BY scraped_at DESC, id DESC) AS rn
    FROM price_history
)
SELECT listing_id, scraped_at, previous, price AS latest
FROM ranked WHERE rn = 1 ORDER BY listing_id;

-- Biggest drops since the previous change
WITH ranked AS (
    SELECT listing_id, price,
           LAG(price) OVER (PARTITION BY listing_id ORDER BY scraped_at, id) AS previous,
           ROW_NUMBER() OVER (PARTITION BY listing_id ORDER BY scraped_at DESC, id DESC) AS rn
    FROM price_history
)
SELECT listing_id, previous, price AS latest,
       ROUND(previous - price, 2) AS drop_usd,
       ROUND(100 * (previous - price) / previous, 2) AS drop_pct
FROM ranked WHERE rn = 1 AND price < previous
ORDER BY drop_usd DESC, listing_id;

-- First to latest
WITH ranked AS (
    SELECT listing_id, price,
           FIRST_VALUE(price) OVER (PARTITION BY listing_id ORDER BY scraped_at, id) AS initial,
           ROW_NUMBER() OVER (PARTITION BY listing_id ORDER BY scraped_at DESC, id DESC) AS rn
    FROM price_history
)
SELECT listing_id, initial, price AS latest,
       ROUND(100 * (price - initial) / initial, 2) AS change_pct
FROM ranked WHERE rn = 1 ORDER BY listing_id;

SELECT listing_id, MIN(price) AS minimum, MAX(price) AS maximum,
       ROUND(AVG(price), 2) AS average, COUNT(*) AS snapshots
FROM price_history GROUP BY listing_id;

-- Stale after seven days
SELECT listing_id, last_seen_at FROM listings
WHERE julianday(last_seen_at) < julianday('now') - 7 ORDER BY last_seen_at;

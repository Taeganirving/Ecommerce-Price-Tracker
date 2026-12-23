
-- 1. FULL INVENTORY: All listings sorted cheapest to most expensive
SELECT
    listing_id,
    title,
    ROUND(price, 2) AS price,
    last_seen_at
FROM listings
ORDER BY price ASC;


-- 2. PRICE SUMMARY: Overall market snapshot
SELECT
    COUNT(*)             AS total_listings,
    ROUND(AVG(price), 2) AS avg_price,
    ROUND(MIN(price), 2) AS min_price,
    ROUND(MAX(price), 2) AS max_price
FROM listings;


-- 3. PRICE TIERS: How listings are distributed across price bands
SELECT
    CASE
        WHEN price < 300  THEN 'Budget'
        WHEN price < 500  THEN 'Mid-range'
        WHEN price < 800  THEN 'Premium'
        ELSE                   'Luxury'
    END AS price_tier,
    COUNT(*)             AS listing_count,
    ROUND(AVG(price), 2) AS avg_price_in_tier
FROM listings
GROUP BY price_tier
ORDER BY avg_price_in_tier ASC;


-- 4. OUTLIERS: Listings priced more than 1.5x the average
SELECT
    listing_id,
    title,
    ROUND(price, 2) AS price,
    ROUND(price / (SELECT AVG(price) FROM listings), 2) AS ratio_to_avg
FROM listings
WHERE price > (SELECT AVG(price) * 1.5 FROM listings)
ORDER BY price DESC;


-- 5. BEST VALUE: Listings priced below 70% of average
SELECT
    listing_id,
    title,
    ROUND(price, 2) AS price,
    ROUND((SELECT AVG(price) FROM listings) - price, 2) AS discount_vs_avg
FROM listings
WHERE price < (SELECT AVG(price) * 0.7 FROM listings)
ORDER BY price ASC;


-- 6. FRESHNESS CHECK: When was data last scraped?
SELECT
    MAX(last_seen_at) AS newest_last_seen,
    MIN(last_seen_at) AS oldest_last_seen,
    COUNT(*)        AS total_listings
FROM listings;

-- ================================================
-- E-Commerce Price Tracker — Market Analysis Queries
-- ================================================
-- This file currently holds snapshot analysis queries. Phase 6 price history is not implemented yet.

-- 1. FULL INVENTORY: All listings sorted cheapest to most expensive
SELECT
    listing_id,
    title,
    ROUND(price, 2) AS price,
    scraped_at
FROM property_listings
ORDER BY price ASC;


-- 2. PRICE SUMMARY: Overall market snapshot
SELECT
    COUNT(*)             AS total_listings,
    ROUND(AVG(price), 2) AS avg_price,
    ROUND(MIN(price), 2) AS min_price,
    ROUND(MAX(price), 2) AS max_price
FROM property_listings;


-- 3. PRICE TIERS: How listings are distributed across price bands
SELECT
    CASE
        WHEN price < 300  THEN 'Budget      (< $300)'
        WHEN price < 500  THEN 'Mid-Range   ($300–$500)'
        WHEN price < 800  THEN 'Premium     ($500–$800)'
        ELSE                   'Luxury      ($800+)'
    END AS price_tier,
    COUNT(*)             AS listing_count,
    ROUND(AVG(price), 2) AS avg_price_in_tier
FROM property_listings
GROUP BY price_tier
ORDER BY avg_price_in_tier ASC;


-- 4. OUTLIERS: Listings priced more than 1.5x the average (overpriced)
SELECT
    listing_id,
    title,
    ROUND(price, 2) AS price,
    ROUND(price / (SELECT AVG(price) FROM property_listings), 2) AS ratio_to_avg
FROM property_listings
WHERE price > (SELECT AVG(price) * 1.5 FROM property_listings)
ORDER BY price DESC;


-- 5. BEST VALUE: Listings priced below 70% of average (deals)
SELECT
    listing_id,
    title,
    ROUND(price, 2) AS price,
    ROUND((SELECT AVG(price) FROM property_listings) - price, 2) AS discount_vs_avg
FROM property_listings
WHERE price < (SELECT AVG(price) * 0.7 FROM property_listings)
ORDER BY price ASC;


-- 6. FRESHNESS CHECK: When was data last scraped?
SELECT
    MAX(scraped_at) AS last_scraped,
    MIN(scraped_at) AS first_scraped,
    COUNT(*)        AS total_listings
FROM property_listings;

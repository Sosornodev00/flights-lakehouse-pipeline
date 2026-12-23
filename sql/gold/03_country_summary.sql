-- Gold: outbound air connectivity by country.
CREATE OR REPLACE TABLE gold.country_summary AS
SELECT
    src_country                                          AS country,
    COUNT(DISTINCT src_code)                             AS airports_with_routes,
    COUNT(*)                                             AS outbound_routes,
    SUM(CASE WHEN is_international THEN 1 ELSE 0 END)    AS international_routes,
    COUNT(DISTINCT CASE WHEN is_international THEN dst_country END) AS destination_countries,
    COUNT(DISTINCT airline_code)                         AS airlines,
    ROUND(MEDIAN(distance_km), 0)                        AS median_distance_km
FROM gold.route_enriched
GROUP BY src_country
ORDER BY outbound_routes DESC;

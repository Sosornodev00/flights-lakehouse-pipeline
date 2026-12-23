-- Gold: the route network out of Bogotá El Dorado (BOG), one row per destination.
CREATE OR REPLACE TABLE gold.bog_network AS
SELECT
    dst_code                                    AS destination,
    dst_name                                    AS destination_name,
    dst_city                                    AS city,
    dst_country                                 AS country,
    is_international,
    COUNT(DISTINCT airline_code)                AS airlines,
    STRING_AGG(DISTINCT airline_code, ', ' ORDER BY airline_code) AS airline_codes,
    MAX(distance_km)                            AS distance_km
FROM gold.route_enriched
WHERE src_code = 'BOG'
GROUP BY dst_code, dst_name, dst_city, dst_country, is_international
ORDER BY airlines DESC, distance_km;

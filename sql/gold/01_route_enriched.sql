-- Gold fact: every route whose two airports are known, with geography and great-circle distance.
CREATE SCHEMA IF NOT EXISTS gold;

CREATE OR REPLACE TABLE gold.route_enriched AS
SELECT
    r.airline_code,
    al.name                                   AS airline_name,
    r.src_code,
    s.name                                    AS src_name,
    s.city                                    AS src_city,
    s.country                                 AS src_country,
    r.dst_code,
    d.name                                    AS dst_name,
    d.city                                    AS dst_city,
    d.country                                 AS dst_country,
    s.country <> d.country                    AS is_international,
    r.is_codeshare,
    r.stops,
    -- haversine distance, earth radius 6371 km
    ROUND(2 * 6371 * ASIN(SQRT(
        POWER(SIN(RADIANS(d.latitude - s.latitude) / 2), 2)
        + COS(RADIANS(s.latitude)) * COS(RADIANS(d.latitude))
        * POWER(SIN(RADIANS(d.longitude - s.longitude) / 2), 2)
    )), 1)                                    AS distance_km
FROM silver.routes r
JOIN silver.airports s ON r.src_airport_id = s.airport_id
JOIN silver.airports d ON r.dst_airport_id = d.airport_id
LEFT JOIN silver.airlines al ON r.airline_id = al.airline_id
WHERE r.src_airport_id <> r.dst_airport_id;

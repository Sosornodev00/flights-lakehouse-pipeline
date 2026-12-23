-- Silver airports: typed, '\N' turned into NULL, one row per airport_id (latest ingestion wins).
CREATE SCHEMA IF NOT EXISTS silver;

CREATE OR REPLACE TABLE silver.airports AS
SELECT
    TRY_CAST(airport_id AS INTEGER)                          AS airport_id,
    NULLIF(TRIM(name), '\N')                                 AS name,
    NULLIF(TRIM(city), '\N')                                 AS city,
    NULLIF(TRIM(country), '\N')                              AS country,
    NULLIF(NULLIF(UPPER(TRIM(iata)), '\N'), '')              AS iata,
    NULLIF(NULLIF(UPPER(TRIM(icao)), '\N'), '')              AS icao,
    TRY_CAST(latitude AS DOUBLE)                             AS latitude,
    TRY_CAST(longitude AS DOUBLE)                            AS longitude,
    TRY_CAST(altitude_ft AS INTEGER)                         AS altitude_ft,
    NULLIF(tz_database, '\N')                                AS tz_database,
    NULLIF(type, '\N')                                       AS airport_type,
    _ingested_at
FROM bronze.airports
WHERE TRY_CAST(airport_id AS INTEGER) IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY TRY_CAST(airport_id AS INTEGER) ORDER BY _ingested_at DESC) = 1;

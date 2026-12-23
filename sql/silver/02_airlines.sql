-- Silver airlines: typed, placeholder rows (id <= 0) removed, active flag as boolean.
CREATE OR REPLACE TABLE silver.airlines AS
SELECT
    TRY_CAST(airline_id AS INTEGER)                          AS airline_id,
    NULLIF(TRIM(name), '\N')                                 AS name,
    NULLIF(NULLIF(UPPER(TRIM(iata)), '\N'), '')              AS iata,
    NULLIF(NULLIF(UPPER(TRIM(icao)), '\N'), '')              AS icao,
    NULLIF(NULLIF(TRIM(country), '\N'), '')                  AS country,
    UPPER(TRIM(active)) = 'Y'                                AS is_active,
    _ingested_at
FROM bronze.airlines
WHERE TRY_CAST(airline_id AS INTEGER) > 0
QUALIFY ROW_NUMBER() OVER (PARTITION BY TRY_CAST(airline_id AS INTEGER) ORDER BY _ingested_at DESC) = 1;

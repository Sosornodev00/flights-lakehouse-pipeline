-- Silver routes: typed keys, codeshare as boolean, exact duplicates removed.
CREATE OR REPLACE TABLE silver.routes AS
SELECT DISTINCT
    NULLIF(TRIM(airline), '\N')                              AS airline_code,
    TRY_CAST(airline_id AS INTEGER)                          AS airline_id,
    UPPER(TRIM(src_airport))                                 AS src_code,
    TRY_CAST(src_airport_id AS INTEGER)                      AS src_airport_id,
    UPPER(TRIM(dst_airport))                                 AS dst_code,
    TRY_CAST(dst_airport_id AS INTEGER)                      AS dst_airport_id,
    COALESCE(UPPER(TRIM(codeshare)) = 'Y', FALSE)            AS is_codeshare,
    TRY_CAST(stops AS INTEGER)                               AS stops,
    NULLIF(TRIM(equipment), '')                              AS equipment
FROM bronze.routes;

-- Gold: how connected each airport is, ranked by number of distinct destinations.
CREATE OR REPLACE TABLE gold.airport_connectivity AS
WITH dep AS (
    SELECT src_code AS iata, src_name AS name, src_city AS city, src_country AS country,
           COUNT(*)                                   AS departing_routes,
           COUNT(DISTINCT dst_code)                   AS destinations,
           COUNT(DISTINCT airline_code)               AS airlines,
           COUNT(DISTINCT dst_country)                AS destination_countries,
           AVG(CASE WHEN is_international THEN 1.0 ELSE 0.0 END) AS intl_share
    FROM gold.route_enriched
    GROUP BY 1, 2, 3, 4
),
arr AS (
    SELECT dst_code AS iata, COUNT(*) AS arriving_routes
    FROM gold.route_enriched
    GROUP BY 1
)
SELECT
    RANK() OVER (ORDER BY dep.destinations DESC) AS connectivity_rank,
    dep.iata, dep.name, dep.city, dep.country,
    dep.destinations, dep.departing_routes, COALESCE(arr.arriving_routes, 0) AS arriving_routes,
    dep.airlines, dep.destination_countries,
    ROUND(dep.intl_share, 3) AS intl_share
FROM dep
LEFT JOIN arr USING (iata)
ORDER BY connectivity_rank, iata;

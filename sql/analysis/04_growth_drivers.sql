-- Who drove the growth in world solar and wind output, latest year on year?
-- Denominator is the World row, so the shares are of the true global increase.
WITH d AS (
    SELECT country_name, is_world, year,
           coalesce(solar_twh, 0) + coalesce(wind_twh, 0)
           - lag(coalesce(solar_twh, 0) + coalesce(wind_twh, 0)) OVER (PARTITION BY country_code ORDER BY year) AS added_twh
    FROM mart_country_year
)
SELECT country_name, added_twh,
       100 * added_twh / (SELECT added_twh FROM d WHERE is_world AND year = 2025) AS pct_of_world_growth
FROM d WHERE year = 2025 AND NOT is_world
ORDER BY added_twh DESC LIMIT 12;

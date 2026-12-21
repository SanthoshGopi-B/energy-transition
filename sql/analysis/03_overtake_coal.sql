-- When did wind and solar pass coal for good in each country that burned coal?
-- "For good" = the first year after the last year in which coal was still ahead.
WITH flagged AS (
    SELECT country_code, country_name, year, wind_solar_share, coal_share,
           max(year) FILTER (coal_share >= wind_solar_share) OVER (PARTITION BY country_code) AS last_coal_year,
           max(year) OVER (PARTITION BY country_code) AS last_year,
           max(coal_share) OVER (PARTITION BY country_code) AS peak_coal_share
    FROM mart_country_year WHERE NOT is_world
)
SELECT country_name, year AS overtake_year, peak_coal_share, coal_share, wind_solar_share
FROM flagged
WHERE peak_coal_share >= 20 AND year = last_coal_year + 1
ORDER BY overtake_year, country_name;

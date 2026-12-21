-- Is clean growth covering the growth in world demand? Year-on-year change, TWh.
SELECT year,
       generation_twh - lag(generation_twh) OVER w AS total_change,
       (solar_twh + wind_twh) - lag(solar_twh + wind_twh) OVER w AS wind_solar_change,
       fossil_twh - lag(fossil_twh) OVER w AS fossil_change
FROM mart_country_year WHERE is_world
WINDOW w AS (ORDER BY year)
QUALIFY total_change IS NOT NULL ORDER BY year;

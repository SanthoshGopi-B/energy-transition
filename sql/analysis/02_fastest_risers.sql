-- Which larger grids (>= 50 TWh) gained the most wind and solar share in ten years?
SELECT country_name, a.year AS from_year, b.year AS to_year,
       a.wind_solar_share AS share_from, b.wind_solar_share AS share_to,
       b.wind_solar_share - a.wind_solar_share AS gain_points
FROM mart_country_year b
JOIN mart_country_year a USING (country_code, country_name)
WHERE b.year = 2025 AND a.year = 2015 AND NOT b.is_world AND b.generation_twh >= 50
ORDER BY gain_points DESC LIMIT 15;

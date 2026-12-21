-- Which larger grids generated MORE electricity with LOWER power emissions, 2015-2025?
SELECT b.country_name,
       100 * (b.generation_twh / a.generation_twh - 1) AS generation_change_pct,
       100 * (b.emissions_mt / a.emissions_mt - 1)     AS emissions_change_pct,
       a.carbon_intensity AS intensity_from, b.carbon_intensity AS intensity_to
FROM mart_country_year b JOIN mart_country_year a USING (country_code)
WHERE b.year = 2025 AND a.year = 2015 AND NOT b.is_world AND b.generation_twh >= 50
  AND b.generation_twh > a.generation_twh AND b.emissions_mt < a.emissions_mt
ORDER BY emissions_change_pct;

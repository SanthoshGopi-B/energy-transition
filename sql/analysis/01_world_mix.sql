-- How has the world's electricity mix changed?
SELECT f.year, s.source_name, s.sort_order, f.twh,
       100 * f.twh / sum(f.twh) OVER (PARTITION BY f.year) AS share_pct
FROM fact_generation f JOIN dim_source s USING (source_code)
WHERE f.country_code = 'WLD' ORDER BY f.year, s.sort_order;

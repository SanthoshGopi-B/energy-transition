-- One wide, analysis-ready row per country and year. Shares are computed here,
-- once, and every query, chart and model feature reads them from this table.
CREATE OR REPLACE TABLE mart_country_year AS
WITH mix AS (
    SELECT f.country_code, f.year,
        sum(twh) FILTER (source_code = 'solar')           AS solar_twh,
        sum(twh) FILTER (source_code = 'wind')            AS wind_twh,
        sum(twh) FILTER (source_code = 'coal')            AS coal_twh,
        sum(twh) FILTER (source_code = 'gas')             AS gas_twh,
        sum(twh) FILTER (source_code = 'hydro')           AS hydro_twh,
        sum(twh) FILTER (source_code = 'nuclear')         AS nuclear_twh,
        sum(twh) FILTER (source_group = 'fossil')         AS fossil_twh,
        sum(twh)                                          AS mix_total_twh
    FROM fact_generation f JOIN dim_source USING (source_code)
    GROUP BY ALL
)
SELECT c.country_code, d.country_name, d.is_world, c.year,
    c.population, c.gdp, c.generation_twh, c.demand_twh, c.carbon_intensity, c.emissions_mt,
    solar_twh, wind_twh, coal_twh, gas_twh, hydro_twh, nuclear_twh, fossil_twh, mix_total_twh,
    100 * (coalesce(solar_twh, 0) + coalesce(wind_twh, 0)) / nullif(c.generation_twh, 0) AS wind_solar_share,
    100 * coalesce(solar_twh, 0)   / nullif(c.generation_twh, 0) AS solar_share,
    100 * coalesce(wind_twh, 0)    / nullif(c.generation_twh, 0) AS wind_share,
    100 * coalesce(coal_twh, 0)    / nullif(c.generation_twh, 0) AS coal_share,
    100 * coalesce(gas_twh, 0)     / nullif(c.generation_twh, 0) AS gas_share,
    100 * coalesce(hydro_twh, 0)   / nullif(c.generation_twh, 0) AS hydro_share,
    100 * coalesce(nuclear_twh, 0) / nullif(c.generation_twh, 0) AS nuclear_share,
    100 * coalesce(fossil_twh, 0)  / nullif(c.generation_twh, 0) AS fossil_share
FROM fact_country_year c
JOIN dim_country d USING (country_code)
LEFT JOIN mix m USING (country_code, year);

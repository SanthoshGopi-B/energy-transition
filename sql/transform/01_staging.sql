-- Typed, narrowed copy of the raw file.
-- Keeps countries (three-letter ISO code) plus Kosovo, which the source
-- publishes without a code, and the World row for global totals.
-- Drops regional aggregates such as 'Asia (Ember)' so nothing is counted twice.
CREATE OR REPLACE TABLE stg_energy AS
SELECT
    CASE country WHEN 'World' THEN 'WLD'
                 WHEN 'Kosovo' THEN 'XKX'
                 ELSE iso_code END        AS country_code,
    country                               AS country_name,
    country = 'World'                     AS is_world,
    CAST(year AS INTEGER)                 AS year,
    population, gdp,
    electricity_generation                AS generation_twh,
    electricity_demand                    AS demand_twh,
    carbon_intensity_elec                 AS carbon_intensity,   -- gCO2e per kWh
    greenhouse_gas_emissions              AS emissions_mt,       -- MtCO2e, electricity
    coal_electricity  AS coal,   gas_electricity  AS gas,   oil_electricity  AS oil,
    nuclear_electricity AS nuclear, hydro_electricity AS hydro,
    solar_electricity AS solar,  wind_electricity AS wind,
    other_renewable_electricity AS other_renewables,
    -- the published shares are kept only to test our own arithmetic against
    renewables_share_elec AS src_renewables_share,
    fossil_share_elec     AS src_fossil_share
FROM read_csv('{raw_csv}', header = true, sample_size = -1)
WHERE year >= {start_year}
  AND (iso_code IS NOT NULL OR country IN ('World', 'Kosovo'));

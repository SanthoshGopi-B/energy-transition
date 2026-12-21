-- Star schema: two facts at different grains, three dimensions.
CREATE OR REPLACE TABLE dim_country AS
SELECT country_code, any_value(country_name) AS country_name, bool_or(is_world) AS is_world,
       min(year) FILTER (generation_twh IS NOT NULL) AS first_year,
       max(year) FILTER (generation_twh IS NOT NULL) AS last_year
FROM stg_energy GROUP BY country_code;

CREATE OR REPLACE TABLE dim_source AS
SELECT * FROM (VALUES
    ('solar', 'Solar', 'wind_solar', 1), ('wind', 'Wind', 'wind_solar', 2),
    ('hydro', 'Hydro', 'other_low_carbon', 3),
    ('nuclear', 'Nuclear', 'other_low_carbon', 4),
    ('other_renewables', 'Other renewables', 'other_low_carbon', 5),
    ('gas', 'Gas', 'fossil', 6), ('oil', 'Oil and other fossil', 'fossil', 7),
    ('coal', 'Coal', 'fossil', 8)
) t(source_code, source_name, source_group, sort_order);

CREATE OR REPLACE TABLE dim_year AS
SELECT DISTINCT year, (year // 5) * 5 AS half_decade FROM stg_energy;

-- Grain: country x year x source
CREATE OR REPLACE TABLE fact_generation AS
SELECT country_code, year, source_code, twh
FROM (UNPIVOT stg_energy ON solar, wind, hydro, nuclear, other_renewables, gas, oil, coal
      INTO NAME source_code VALUE twh)
WHERE twh IS NOT NULL AND generation_twh IS NOT NULL;

-- Grain: country x year
CREATE OR REPLACE TABLE fact_country_year AS
SELECT country_code, year, population, gdp, generation_twh, demand_twh,
       carbon_intensity, emissions_mt
FROM stg_energy WHERE generation_twh IS NOT NULL;

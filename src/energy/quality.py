"""Step 3. Data-quality gate. Each check is SQL that returns the BAD rows."""

CHECKS = {
    "one row per country and year": """
        SELECT country_code, year FROM mart_country_year
        GROUP BY ALL HAVING count(*) > 1""",
    "no missing keys": """
        SELECT * FROM fact_generation
        WHERE country_code IS NULL OR year IS NULL OR source_code IS NULL""",
    "every fact has a country": """
        SELECT * FROM fact_generation ANTI JOIN dim_country USING (country_code)""",
    "no negative generation": "SELECT * FROM fact_generation WHERE twh < 0",
    "sources add up to total (2% or 0.1 TWh)": """
        SELECT * FROM mart_country_year
        WHERE abs(mix_total_twh - generation_twh) > greatest(0.02 * generation_twh, 0.1)""",
    "our fossil share matches the published one (0.5 pt, grids over 1 TWh)": """
        SELECT * FROM mart_country_year m JOIN stg_energy s USING (country_code, year)
        WHERE m.generation_twh > 1 AND abs(m.fossil_share - s.src_fossil_share) > 0.5""",
    "countries cover 99% of world output, 2000-2024": """
        SELECT year, sum(generation_twh) FILTER (NOT is_world)
                     / sum(generation_twh) FILTER (is_world) AS covered
        FROM mart_country_year WHERE year <= 2024
        GROUP BY year HAVING covered NOT BETWEEN 0.99 AND 1.01""",
}


def run(con) -> list[dict]:
    results = []
    for name, sql in CHECKS.items():
        bad = len(con.execute(sql).fetchall())
        results.append({"check": name, "bad_rows": bad, "passed": bad == 0})
        print(f"  {'PASS' if bad == 0 else 'FAIL'}  {name}" + (f" ({bad} bad rows)" if bad else ""))
    failed = [r["check"] for r in results if not r["passed"]]
    if failed:
        raise RuntimeError(f"Data quality failed: {failed}")
    return results

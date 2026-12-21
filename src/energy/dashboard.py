"""Step 7. Export compact JSON files that feed the web dashboard.

Each file carries the code that made it, so a reader can trace any number.
"""
import json

import pandas as pd

from .config import EXPORTS, SQL_DIR, SOURCE_URL


def _write(name, rows, *code_files):
    code = [{"label": p.name, "value": p.read_text(encoding="utf-8"), "type": "code",
             "lang": "sql" if p.suffix == ".sql" else "python"} for p in code_files]
    payload = {"rows": json.loads(rows.round(2).to_json(orient="records")),
               "meta": code + [{"label": "Source", "value": SOURCE_URL}]}
    path = EXPORTS / f"dashboard_{name}.json"
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"  {path.name}: {len(rows)} rows, {path.stat().st_size / 1e3:.0f} KB")


def run(con, results, summary):
    from pathlib import Path
    here = Path(__file__).parent
    history = con.execute("""
        WITH big AS (SELECT country_code FROM mart_country_year
                     GROUP BY 1 HAVING max(generation_twh) >= 5)
        SELECT country_name AS country, year, generation_twh AS twh, emissions_mt AS mt,
               carbon_intensity AS intensity, solar_share AS solar, wind_share AS wind,
               wind_solar_share AS wind_solar, coal_share AS coal,
               fossil_share - coal_share AS gas_oil,
               100 - fossil_share - wind_solar_share AS other_clean
        FROM mart_country_year JOIN big USING (country_code)
        ORDER BY NOT is_world, country_name, year""").df()
    marts = SQL_DIR / "transform" / "03_marts.sql"
    _write("history", history, marts)
    _write("growth", results["06_new_demand"], SQL_DIR / "analysis" / "06_new_demand.sql")
    _write("risers", results["02_fastest_risers"], SQL_DIR / "analysis" / "02_fastest_risers.sql")
    _write("forecast", pd.read_csv(EXPORTS / "forecasts.csv"), here / "features.py", here / "model.py")
    table = pd.read_csv(EXPORTS / "model_comparison.csv")
    lo, hi = summary["improvement_ci95"]
    table["better_by"], table["ci_low"], table["ci_high"] = summary["improvement_points"], lo, hi
    table["bias"], table["test_rows"] = summary["bias_points"], summary["test_rows"]
    _write("model", table, here / "model.py")

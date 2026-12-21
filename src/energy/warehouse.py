"""Steps 2 and 4. Build the DuckDB warehouse and run the analysis queries."""
import duckdb

from .config import DB_PATH, EXPORTS, RAW_CSV, SQL_DIR, START_YEAR


def connect(read_only: bool = False):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(DB_PATH), read_only=read_only)


def build(con) -> None:
    for path in sorted((SQL_DIR / "transform").glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        sql = sql.replace("{raw_csv}", RAW_CSV.as_posix().replace("'", "''"))
        con.execute(sql.replace("{start_year}", str(START_YEAR)))
        print(f"  ran {path.name}")


def analyse(con) -> dict:
    EXPORTS.mkdir(parents=True, exist_ok=True)
    results = {}
    for path in sorted((SQL_DIR / "analysis").glob("*.sql")):
        df = con.execute(path.read_text(encoding="utf-8")).df()
        df.round(4).to_csv(EXPORTS / f"{path.stem}.csv", index=False)
        results[path.stem] = df
        print(f"  {path.stem}: {len(df)} rows")
    return results

"""Paths and constants shared by every pipeline step."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = ROOT / "data" / "raw" / "owid-energy-data.csv"
DB_PATH = ROOT / "data" / "processed" / "energy.duckdb"
SQL_DIR = ROOT / "sql"
REPORTS = ROOT / "reports"
EXPORTS = REPORTS / "exports"
FIGURES = REPORTS / "figures"

SOURCE_URL = (
    "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv"
)
# Pinned so that a changed upstream file fails loudly instead of silently
# changing every number in the report.
SOURCE_SHA256 = "266f2e2baad7975351bc9bb4aa061d22b1da9fe4c47d51d2ac6071e01e171f76"

# Electricity data is sparse before 2000 (81 countries against 211).
START_YEAR = 2000
HORIZON = 3          # years ahead the model predicts
MIN_TWH = 5.0        # smaller grids swing wildly on a single new plant
FIRST_TEST_ORIGIN = 2020
SEED = 42

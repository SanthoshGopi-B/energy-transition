"""Run the whole project: python -m energy.pipeline"""
import time

from . import dashboard, features, figures, ingest, model, quality, warehouse
from .config import EXPORTS


def main() -> None:
    start = time.time()
    print("1. Ingest");            ingest.run()
    con = warehouse.connect()
    print("2. Build warehouse");   warehouse.build(con)
    print("3. Quality checks");    quality.run(con)
    print("4. SQL analysis");      results = warehouse.analyse(con)
    print("5. Forecast model");    summary = model.run(features.build(con))
    print(f"  selected {summary['selected']}: test error {summary['mae_model']:.2f} points "
          f"(best baseline {summary['mae_baseline']:.2f})")
    print("6. Charts");            figures.run(con, results, EXPORTS)
    print("7. Dashboard files");   dashboard.run(con, results, summary)
    con.close()
    print(f"Done in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()

# Global Clean Energy Analytics and Forecasting

An end-to-end data project on how the world makes its electricity: a tested pipeline, a SQL warehouse, an analysis, a forecast model and a dashboard. One command rebuilds everything.
**[Read the full documentation (PDF)](docs/documentation.pdf)**

**Main finding:** in 2025, wind and solar output grew by 840 TWh while total world output grew by 842 TWh. Fossil-fuel output fell by 41 TWh.

![World electricity mix](reports/figures/world_mix.png)

## Run it

You need Python 3.11 or later.

```bash
pip install -e ".[dev]"
python -m energy.pipeline
pytest -q
```

The first run downloads the source file (9 MB) and checks its checksum. After that, a full run takes about 10 seconds.

## How it works

```
OWID CSV -> ingest -> DuckDB staging -> star schema -> mart -> SQL analysis -> charts
                                             |           |
                                       quality checks    +-> features -> model -> 2028 forecast -> dashboard files
```

| Step | Code | What it does |
|---|---|---|
| Ingest | `src/energy/ingest.py` | Downloads the file and stops if its checksum has changed |
| Transform | `sql/transform/` | Removes 90+ regional aggregates, then builds two fact and three dimension tables |
| Quality | `src/energy/quality.py` | Runs seven checks and stops the run if any fails |
| Analysis | `sql/analysis/` | Answers six questions with window functions, self-joins and CTEs |
| Model | `src/energy/features.py`, `model.py` | Forecasts each country's wind and solar share three years ahead |
| Outputs | `src/energy/figures.py`, `dashboard.py` | Writes charts, CSVs and dashboard files to `reports/` |

## What the data shows

- **Wind and solar reached 17.3% of world electricity in 2025**, up from 4.5% in 2015. Coal fell from 38.7% to 33.0%.
- **China supplied 56% of the 2025 increase** in wind and solar output. The United States supplied 12% and India 9%.
- **The Netherlands gained the most share** of any grid over 50 TWh: 8% to 46% in ten years. Chile and Germany came next.
- **19 grids over 50 TWh generated more electricity in 2025 than in 2015 with lower power emissions.** Finland cut the most, by 62%.
- **Wind and solar passed coal in the United States in 2024** and in Germany in 2022.

![Yearly growth](reports/figures/growth.png)
![Largest gains](reports/figures/fastest_risers.png)

## The forecast model

The model predicts the change in wind and solar share over three years. The final test used forecasts made from 2020 to 2022, whose outcomes fell in 2023 to 2025. No tested forecast was trained on outcomes later than its own date.

| Method | Average test error (points) |
|---|---|
| No change | 4.14 |
| Repeat the last 3 years | 3.04 |
| Ridge regression | 2.91 |
| **Gradient boosting (selected)** | **2.85** |
| Random forest | 2.82 |

Gradient boosting was selected on earlier years, before the test. Random forest then scored slightly better, but switching to it afterwards would make the test result unfair.

**The model's advantage is small.** It beats the best simple rule by 0.18 points, with a 95% interval of -0.10 to 0.49, so the gain could be chance. It also under-predicted by 1.8 points on average, because growth sped up after the years it learned from.

![Test predictions](reports/figures/model_test.png)

## Limits

- Only 90 countries have 2025 data, covering 93% of world output. Saudi Arabia, Indonesia and the UAE are missing, so 2025 rankings and the 2028 forecasts leave them out.
- The 80% forecast ranges come from the same test errors and have not been checked on separate data.
- Policy, prices and grid limits are not in the model.
- The source repository was archived in April 2026. The file is pinned here, so results are repeatable but do not update. A newer file is linked from the [source repository](https://github.com/owid/energy-data), but its column names differ.

## Data source

[Our World in Data, energy dataset](https://github.com/owid/energy-data). See that repository for its licence and original sources.

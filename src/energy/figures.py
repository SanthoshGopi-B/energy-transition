"""Step 6. Static charts for the README."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .config import FIGURES

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": "#c2c2c2", "axes.labelcolor": MUTED, "axes.titlelocation": "left",
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlepad": 14,
    "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
    "xtick.color": MUTED, "ytick.color": MUTED, "grid.color": GRID, "figure.dpi": 150,
})


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGURES / f"{name}.png")
    plt.close(fig)


def world_mix(con):
    d = con.execute("""
        SELECT year, wind_solar_share AS ws, coal_share AS coal,
               fossil_share - coal_share AS gas_oil, 100 - fossil_share - wind_solar_share AS other
        FROM mart_country_year WHERE is_world ORDER BY year""").df()
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for col, label, color in [("coal", "Coal", ORANGE), ("gas_oil", "Gas and oil", YELLOW),
                              ("other", "Hydro, nuclear, other", AQUA), ("ws", "Wind and solar", BLUE)]:
        ax.plot(d.year, d[col], color=color, lw=2)
        nudge = {"gas_oil": -0.7, "other": 1.2}.get(col, 0)
        ax.text(2025.4, d[col].iloc[-1] + nudge, f"{label} {d[col].iloc[-1]:.0f}%", va="center")
    ax.set(title="Share of world electricity by source, 2000-2025", xlim=(2000, 2032), ylim=(0, 45), ylabel="% of generation")
    ax.set_xticks(range(2000, 2026, 5)); ax.grid(axis="y")
    save(fig, "world_mix")


def growth(results):
    d = results["06_new_demand"].query("year >= 2015")
    x = np.arange(len(d))
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(x - 0.2, d.total_change, 0.36, color="#b8b8b8", label="All electricity")
    ax.bar(x + 0.2, d.wind_solar_change, 0.36, color=BLUE, label="Wind and solar")
    ax.axhline(0, color="#c2c2c2", lw=1)
    ax.set_xticks(x, d.year); ax.grid(axis="y"); ax.legend(frameon=False, loc="upper left")
    ax.set(title="Year-on-year growth in world generation", ylabel="TWh")
    save(fig, "growth")


def risers(results):
    d = results["02_fastest_risers"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.hlines(d.country_name, d.share_from, d.share_to, color="#c2c2c2", lw=2, zorder=1)
    ax.scatter(d.share_from, d.country_name, s=50, color="#9dc8f7", label="2015", zorder=2)
    ax.scatter(d.share_to, d.country_name, s=50, color=BLUE, label="2025", zorder=2)
    ax.set(title="Largest gains in wind and solar share, grids of 50 TWh or more",
           xlabel="% of generation", xlim=(0, 52))
    ax.grid(axis="x"); ax.legend(frameon=False, loc="lower right")
    save(fig, "fastest_risers")


def model_test(exports):
    import pandas as pd
    d = pd.read_csv(exports / "test_predictions.csv")
    fig, ax = plt.subplots(figsize=(5.6, 5.4))
    ax.plot([0, 80], [0, 80], color="#c2c2c2", lw=1.5, zorder=1)
    ax.scatter(d.pred_share, d.target_share, s=26, color=BLUE, alpha=0.65, edgecolor="white", lw=0.6)
    ax.text(42, 77, "Above the line: grew\nfaster than predicted", color=MUTED, va="top", ha="right")
    ax.set(title="Test set: predicted against actual share", xlabel="Predicted, % of generation",
           ylabel="Actual, % of generation", xlim=(0, 80), ylim=(0, 80))
    ax.grid()
    save(fig, "model_test")


def run(con, results, exports):
    world_mix(con); growth(results); risers(results); model_test(exports)
    print(f"  4 charts in {FIGURES.relative_to(FIGURES.parents[1])}")

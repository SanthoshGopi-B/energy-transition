"""Step 5. Predict each country's wind and solar share three years ahead.

The model predicts the GAIN in share (percentage points), added to today's share.
Split by time: tune on origins whose outcome was known before the test period,
then test once on origins 2020-2022 (outcomes 2023-2025).
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .config import EXPORTS, FIRST_TEST_ORIGIN, HORIZON, REPORTS, SEED
from .features import FEATURES

CANDIDATES = {
    "Ridge regression": lambda: make_pipeline(
        StandardScaler(), RidgeCV(alphas=np.logspace(-2, 4, 25))),
    "Random forest": lambda: RandomForestRegressor(
        n_estimators=300, min_samples_leaf=5, max_features=0.5, n_jobs=-1, random_state=SEED),
    "Gradient boosting": lambda: HistGradientBoostingRegressor(
        loss="absolute_error", learning_rate=0.05, max_iter=200, max_leaf_nodes=12,
        min_samples_leaf=20, l2_regularization=1.0, random_state=SEED),
}
BASELINES = {
    "No change": lambda d: np.zeros(len(d)),
    "Repeat the last 3 years": lambda d: d.gain_3y.to_numpy(),
}


def to_share(df, gain):
    return np.clip(df.wind_solar_share.to_numpy() + gain, 0, 100)


def scores(df, gain) -> dict:
    pred = to_share(df, gain)
    return {"mae": mean_absolute_error(df.target_share, pred),
            "rmse": root_mean_squared_error(df.target_share, pred),
            "r2_gain": r2_score(df.target_gain, pred - df.wind_solar_share)}


def backtest(df, make, origins):
    """Expanding window: to predict from origin o, train only on outcomes known by o."""
    parts = []
    for o in origins:
        train, valid = df[df.year <= o - HORIZON], df[df.year == o]
        parts.append(valid.assign(pred_gain=make().fit(train[FEATURES], train.target_gain)
                                  .predict(valid[FEATURES])))
    return pd.concat(parts)


def run(panel: pd.DataFrame) -> dict:
    labelled = panel.dropna(subset=["target_share"])
    # Tuning may only see outcomes that existed before the first test origin.
    tune_origins = range(FIRST_TEST_ORIGIN - HORIZON - 4, FIRST_TEST_ORIGIN - HORIZON + 1)
    test_origins = range(FIRST_TEST_ORIGIN, int(labelled.year.max()) + 1)

    cv = {n: scores(b := backtest(labelled, m, tune_origins), b.pred_gain)["mae"]
          for n, m in CANDIDATES.items()}
    best = min(cv, key=cv.get)

    tests = {n: backtest(labelled, m, test_origins) for n, m in CANDIDATES.items()}
    test = labelled[labelled.year.isin(test_origins)]
    table = [{"model": n, "kind": "baseline", "cv_mae": None, **scores(test, f(test))}
             for n, f in BASELINES.items()]
    table += [{"model": n, "kind": "model", "cv_mae": cv[n], **scores(t, t.pred_gain)}
              for n, t in tests.items()]
    for row in table:
        row["selected"] = row["model"] == best

    # Is the win over the best baseline real? Resample whole countries, since a
    # country's three test years are not independent of each other.
    base = min((r for r in table if r["kind"] == "baseline"), key=lambda r: r["mae"])
    chosen = tests[best]
    diff = pd.DataFrame({
        "c": chosen.country_code.to_numpy(),
        "d": np.abs(to_share(chosen, BASELINES[base["model"]](chosen)) - chosen.target_share)
             - np.abs(to_share(chosen, chosen.pred_gain) - chosen.target_share)})
    g = diff.groupby("c").d.agg(["sum", "count"]).to_numpy()
    rng = np.random.default_rng(SEED)
    draws = g[rng.integers(0, len(g), (4000, len(g)))].sum(axis=1)
    lo, hi = np.percentile(draws[:, 0] / draws[:, 1], [2.5, 97.5])

    # 80% range from the test errors. Countries that move faster have larger errors,
    # so the width follows a line fitted to error size against recent movement.
    error = chosen.target_gain - chosen.pred_gain
    slope, intercept = np.polyfit(chosen.gain_3y.abs(), error.abs(), 1)
    scale = lambda d: np.maximum(intercept + slope * d.gain_3y.abs(), 0.25)
    ratio = error / scale(chosen)
    q10, q90 = np.quantile(ratio, [0.10, 0.90])

    final = CANDIDATES[best]().fit(labelled[FEATURES], labelled.target_gain)
    joblib.dump({"model": final, "features": FEATURES, "q10": q10, "q90": q90},
                REPORTS / "model.joblib")

    latest = panel[panel.year == panel.year.max()].copy()
    gain = final.predict(latest[FEATURES])
    latest["forecast_year"] = latest.year + HORIZON
    latest["forecast_share"] = to_share(latest, gain)
    latest["low"] = to_share(latest, gain + q10 * scale(latest))
    latest["high"] = to_share(latest, gain + q90 * scale(latest))
    cols = ["country_code", "country_name", "year", "wind_solar_share", "forecast_year",
            "forecast_share", "low", "high", "generation_twh"]
    forecasts = latest[cols].sort_values("forecast_share", ascending=False)
    forecasts.round(3).to_csv(EXPORTS / "forecasts.csv", index=False)

    imp = permutation_importance(
        CANDIDATES[best]().fit(*(lambda t: (t[FEATURES], t.target_gain))(
            labelled[labelled.year <= FIRST_TEST_ORIGIN - HORIZON])),
        test[FEATURES], test.target_gain, scoring="neg_mean_absolute_error",
        n_repeats=20, random_state=SEED)
    importance = (pd.DataFrame({"feature": FEATURES, "mae_increase": imp.importances_mean})
                  .sort_values("mae_increase", ascending=False))
    importance.round(4).to_csv(EXPORTS / "feature_importance.csv", index=False)
    pd.DataFrame(table).round(4).to_csv(EXPORTS / "model_comparison.csv", index=False)
    chosen.assign(pred_share=to_share(chosen, chosen.pred_gain), target_year=chosen.year + HORIZON)[
        ["country_name", "year", "target_year", "wind_solar_share", "target_share", "pred_share"]
    ].round(3).to_csv(EXPORTS / "test_predictions.csv", index=False)

    summary = {
        "selected": best, "best_baseline": base["model"],
        "test_rows": len(chosen), "test_countries": int(chosen.country_code.nunique()),
        "mae_model": next(r["mae"] for r in table if r["selected"]), "mae_baseline": base["mae"],
        "improvement_points": diff.d.mean(), "improvement_ci95": [lo, hi],
        "bias_points": float((chosen.pred_gain - chosen.target_gain).mean()),
        "origin_year": int(panel.year.max()), "forecast_year": int(panel.year.max()) + HORIZON,
        "n_forecasts": len(forecasts),
    }
    summary = json.loads(json.dumps(summary, default=float))
    (REPORTS / "metrics.json").write_text(json.dumps(summary, indent=2))
    return summary

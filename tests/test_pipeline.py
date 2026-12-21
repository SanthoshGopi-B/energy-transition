"""Tests run on the real warehouse, so build it first with `make run`."""
import numpy as np
import pandas as pd
import pytest

from energy import features, quality, warehouse
from energy.config import HORIZON
from energy.model import CANDIDATES, backtest, to_share


@pytest.fixture(scope="module")
def con():
    c = warehouse.connect(read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="module")
def panel(con):
    return features.build(con)


@pytest.mark.parametrize("name", quality.CHECKS)
def test_quality_check_passes(con, name):
    assert con.execute(quality.CHECKS[name]).fetchall() == []


def test_quality_gate_catches_bad_data():
    import duckdb
    c = duckdb.connect()
    c.execute("CREATE TABLE fact_generation AS SELECT 'IND' country_code, 2020 AS year, 'coal' source_code, -1.0 twh")
    assert len(c.execute(quality.CHECKS["no negative generation"]).fetchall()) == 1


def test_no_regional_aggregates(con):
    names = {r[0] for r in con.execute("SELECT country_name FROM dim_country").fetchall()}
    assert {"World", "India", "Kosovo"} <= names
    assert not names & {"Asia", "Europe", "OECD (Ember)", "European Union (27)"}


def test_target_is_exactly_three_years_ahead(con, panel):
    share = con.execute("SELECT country_code, year, wind_solar_share AS s FROM mart_country_year").df()
    truth = share.assign(year=share.year - HORIZON)
    m = panel.dropna(subset=["target_share"]).merge(truth, on=["country_code", "year"])
    assert len(m) == panel.target_share.notna().sum()
    np.testing.assert_allclose(m.target_share, m.s)


def test_backtest_never_trains_on_the_future(panel):
    seen = []

    class Spy:
        def fit(self, X, y):
            seen.append(X.index); return self
        def predict(self, X):
            return np.zeros(len(X))

    labelled = panel.dropna(subset=["target_share"])
    backtest(labelled, Spy, [2020])
    assert labelled.loc[seen[0], "year"].max() + HORIZON <= 2020


def test_predictions_stay_between_0_and_100():
    d = pd.DataFrame({"wind_solar_share": [1.0, 99.0]})
    assert to_share(d, np.array([-5, 5])).tolist() == [0, 100]


def test_all_models_fit(panel):
    train = panel.dropna(subset=["target_share"]).head(400)
    for make in CANDIDATES.values():
        p = make().fit(train[features.FEATURES], train.target_gain).predict(train[features.FEATURES])
        assert np.isfinite(p).all()

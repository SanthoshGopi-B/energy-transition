"""Model features. Everything is known in the origin year, so nothing leaks."""
import numpy as np
import pandas as pd

from .config import HORIZON, MIN_TWH

FEATURES = [
    "wind_solar_share", "solar_share", "wind_share", "gain_1y", "gain_3y",
    "coal_share", "gas_share", "hydro_share", "nuclear_share",
    "demand_growth_3y", "log_generation", "mwh_per_person", "world_gain_1y",
]


def build(con) -> pd.DataFrame:
    df = con.execute("SELECT * FROM mart_country_year ORDER BY country_code, year").df()
    world = df[df.is_world].set_index("year").wind_solar_share
    df = df[~df.is_world].copy()

    def at_offset(col: str, years: int) -> pd.Series:
        """Value `years` away, matched on the calendar year rather than row position."""
        lookup = df.set_index(["country_code", "year"])[col]
        keys = pd.MultiIndex.from_arrays([df.country_code, df.year + years])
        return pd.Series(lookup.reindex(keys).to_numpy(), index=df.index)

    df["gain_1y"] = df.wind_solar_share - at_offset("wind_solar_share", -1)
    df["gain_3y"] = df.wind_solar_share - at_offset("wind_solar_share", -3)
    df["demand_growth_3y"] = 100 * (df.generation_twh / at_offset("generation_twh", -3) - 1)
    df["log_generation"] = np.log(df.generation_twh.where(df.generation_twh > 0))
    df["mwh_per_person"] = df.generation_twh / df.population * 1e6   # MWh per person
    df["world_gain_1y"] = df.year.map(world.diff())
    df["target_share"] = at_offset("wind_solar_share", HORIZON)
    df["target_gain"] = df.target_share - df.wind_solar_share
    keep = (df.generation_twh >= MIN_TWH) & df.gain_3y.notna()
    return df[keep].reset_index(drop=True)

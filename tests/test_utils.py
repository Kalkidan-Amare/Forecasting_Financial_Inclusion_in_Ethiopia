import pandas as pd
import numpy as np
import pytest

from src.utils import ensure_columns, simple_trend_forecast


def test_ensure_columns_raises():
    df = pd.DataFrame({"a": [1], "b": [2]})
    with pytest.raises(ValueError):
        ensure_columns(df, ["a", "b", "c"])


def test_simple_trend_forecast_runs():
    df = pd.DataFrame(
        {
            "indicator_code": ["ACC_OWNERSHIP", "ACC_OWNERSHIP", "ACC_OWNERSHIP"],
            "value_numeric": [20, 30, 40],
            "observation_date": pd.to_datetime(["2014-12-31", "2017-12-31", "2021-12-31"]),
        }
    )
    result = simple_trend_forecast(df, "ACC_OWNERSHIP", [2025, 2026])
    assert len(result.forecast) == 2
    assert np.all(np.isfinite(result.forecast))

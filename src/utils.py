from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple
import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = [
    "record_id",
    "record_type",
    "category",
    "pillar",
    "indicator",
    "indicator_code",
    "indicator_direction",
    "value_numeric",
    "value_text",
    "value_type",
    "unit",
    "observation_date",
    "period_start",
    "period_end",
    "fiscal_year",
    "gender",
    "location",
    "region",
    "source_name",
    "source_type",
    "source_url",
    "confidence",
    "related_indicator",
    "relationship_type",
    "impact_direction",
    "impact_magnitude",
    "impact_estimate",
    "lag_months",
    "evidence_basis",
    "comparable_country",
    "collected_by",
    "collection_date",
    "original_text",
    "notes",
]


@dataclass
class ForecastResult:
    years: np.ndarray
    forecast: np.ndarray


def ensure_columns(df: pd.DataFrame, required: Iterable[str]) -> None:
    missing = [col for col in required if col not in df.columns]
    if missing:
        msg = f"Missing required columns: {', '.join(missing)}"
        logger.error(msg)
        raise ValueError(msg)


def load_raw_dataset(path: Path) -> pd.DataFrame:
    if not path.exists():
        msg = f"Raw dataset not found at {path}"
        logger.error(msg)
        raise FileNotFoundError(msg)
    df = pd.read_csv(path)
    ensure_columns(df, REQUIRED_COLUMNS)
    return df


def split_records(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    ensure_columns(df, ["record_type"])
    return {
        "observation": df[df["record_type"] == "observation"].copy(),
        "event": df[df["record_type"] == "event"].copy(),
        "impact_link": df[df["record_type"] == "impact_link"].copy(),
        "target": df[df["record_type"] == "target"].copy(),
    }


def to_datetime(df: pd.DataFrame, column: str) -> pd.DataFrame:
    if column not in df.columns:
        msg = f"Column '{column}' is required but not present"
        logger.error(msg)
        raise ValueError(msg)
    df[column] = pd.to_datetime(df[column], errors="coerce")
    return df


def simple_trend_forecast(df: pd.DataFrame, indicator_code: str, years: Iterable[int]) -> ForecastResult:
    ensure_columns(df, ["indicator_code", "value_numeric", "observation_date"])
    subset = df[df["indicator_code"] == indicator_code].copy()
    subset = to_datetime(subset, "observation_date")
    subset = subset.dropna(subset=["value_numeric", "observation_date"])
    if subset.empty:
        msg = f"No data available for indicator {indicator_code}"
        logger.error(msg)
        raise ValueError(msg)
    subset["year"] = subset["observation_date"].dt.year
    X = subset["year"].values
    y = subset["value_numeric"].values
    if len(np.unique(X)) < 2:
        msg = f"Need at least two years of data for {indicator_code}"
        logger.error(msg)
        raise ValueError(msg)
    coef = np.polyfit(X, y, deg=1)
    years_array = np.array(list(years))
    preds = np.polyval(coef, years_array)
    return ForecastResult(years=years_array, forecast=preds)

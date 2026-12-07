"""Forecasting models: simple baselines and LightGBM quantile models.

Quantile models give a range, not a single number:
  p50 = "most likely" demand, p90 = "busy week" demand (only 1 week in 10 is higher).
An order quantity is then chosen from that range depending on how much the
shop hates running out compared with leftover stock.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import lightgbm as lgb
import numpy as np
import pandas as pd

from .features import FEATURES

QUANTILES = (0.5, 0.75, 0.9)

LGB_PARAMS = dict(
    n_estimators=600,
    learning_rate=0.03,
    num_leaves=31,
    min_child_samples=50,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    reg_lambda=1.0,
    verbose=-1,
    n_jobs=-1,
    random_state=42,
)


@dataclass
class QuantileForecaster:
    quantiles: tuple = QUANTILES
    features: list = field(default_factory=lambda: list(FEATURES))
    params: dict = field(default_factory=lambda: dict(LGB_PARAMS))
    models: dict = field(default_factory=dict)

    def fit(self, rows: pd.DataFrame) -> "QuantileForecaster":
        X, y = rows[self.features], rows["y_scaled"]
        for q in self.quantiles:
            m = lgb.LGBMRegressor(objective="quantile", alpha=q, **self.params)
            m.fit(X, y)
            self.models[q] = m
        return self

    def predict(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Forecast in real units for each quantile (columns p50, p75, p90)."""
        X = rows[self.features]
        preds = {}
        for q in self.quantiles:
            preds[f"p{int(q * 100)}"] = np.clip(self.models[q].predict(X), 0, None) * rows["scale"].to_numpy()
        out = pd.DataFrame(preds, index=rows.index)
        # Quantile models are trained separately, so make sure p50 <= p75 <= p90.
        cols = [f"p{int(q * 100)}" for q in sorted(self.quantiles)]
        out[cols] = np.maximum.accumulate(out[cols].to_numpy(), axis=1)
        return out


def baseline_last4(rows: pd.DataFrame) -> np.ndarray:
    """What many shops do: order the average of the last 4 weeks."""
    return rows["mean_4"].to_numpy() * rows["scale"].to_numpy()


def baseline_last_year(rows: pd.DataFrame) -> np.ndarray:
    """Same week last year, falling back to the last-4-week average."""
    ly = rows["last_year"].to_numpy() * rows["scale"].to_numpy()
    return np.where(np.isnan(ly), baseline_last4(rows), ly)

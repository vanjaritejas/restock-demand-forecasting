"""Accuracy and business metrics for forecasts."""
from __future__ import annotations

import numpy as np


def wape(actual, forecast) -> float:
    """Weighted absolute percentage error: total miss / total demand. Lower is better."""
    actual, forecast = np.asarray(actual, float), np.asarray(forecast, float)
    return float(np.abs(actual - forecast).sum() / max(actual.sum(), 1e-9))


def bias(actual, forecast) -> float:
    """Positive = forecasts too high on average, negative = too low."""
    actual, forecast = np.asarray(actual, float), np.asarray(forecast, float)
    return float((forecast - actual).sum() / max(actual.sum(), 1e-9))


def coverage(actual, upper) -> float:
    """Share of weeks where real demand stayed at or below the upper forecast."""
    return float(np.mean(np.asarray(actual) <= np.asarray(upper)))


def stock_outcome(actual, order) -> dict:
    """If the shop stocks `order` units for the week, what happens?

    fill_rate: share of customer demand that could be served.
    lost_units: demand that could not be served (stock ran out).
    leftover_units: stock that did not sell that week.
    """
    actual, order = np.asarray(actual, float), np.asarray(order, float)
    lost = np.clip(actual - order, 0, None).sum()
    left = np.clip(order - actual, 0, None).sum()
    total = max(actual.sum(), 1e-9)
    return {
        "fill_rate": float(1 - lost / total),
        "lost_units": float(lost),
        "leftover_units": float(left),
        "stockout_weeks": float(np.mean(actual > order)),
    }

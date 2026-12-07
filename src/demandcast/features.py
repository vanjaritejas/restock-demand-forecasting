"""Turn weekly demand into training rows for a direct multi-week forecast.

Every row answers: "standing at the end of week `origin`, how many units will
sell in week `origin + h`?" All demand features are divided by the product's
recent average (its "scale"), so one model works for products that sell 20 a
week and products that sell 2,000 a week, and for a new shop's own data.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HORIZON = 4          # forecast 1 to 4 weeks ahead
MIN_HISTORY = 12     # weeks of history needed before we forecast
N_LAGS = 8

FEATURES = (
    [f"lag_{k}" for k in range(1, N_LAGS + 1)]
    + ["mean_4", "mean_8", "mean_26", "std_8", "zero_share_12",
       "last_year", "last_year_ratio", "log_scale", "h", "target_week", "target_month",
       "weeks_to_xmas"]
)

# For a shop's own uploaded data we can't assume this store's seasons (its huge
# pre-Christmas peak). The general model only looks at the shop's own recent sales.
CALENDAR_FEATURES = {"last_year", "last_year_ratio", "target_week", "target_month", "weeks_to_xmas"}
FEATURES_GENERAL = [f for f in FEATURES if f not in CALENDAR_FEATURES]


def _weeks_to_christmas(dates: pd.Series) -> np.ndarray:
    xmas = pd.to_datetime(dates.dt.year.astype(str) + "-12-25")
    delta = (xmas - dates).dt.days // 7
    # After Christmas, count towards next year's Christmas.
    delta = np.where(delta < 0, delta + 52, delta)
    return delta.astype(float)


def make_rows(weekly: pd.DataFrame, horizon: int = HORIZON, with_target: bool = True,
              origins: list | None = None) -> pd.DataFrame:
    """Build feature rows for every (product, origin, h).

    weekly: long table with product, week, units (one row per week, no gaps).
    with_target: training rows need the actual future value; forecasting rows don't.
    origins: restrict to these origin weeks (e.g. only the latest week).
    """
    frames = []
    for product, g in weekly.sort_values("week").groupby("product", sort=False):
        y = g["units"].to_numpy(dtype=float)
        weeks = pd.DatetimeIndex(g["week"])
        n = len(y)
        s = pd.Series(y)
        mean_12 = s.rolling(12, min_periods=MIN_HISTORY).mean().to_numpy()
        scale = mean_12 + 1.0
        lags = {k: s.shift(k - 1).to_numpy() for k in range(1, N_LAGS + 1)}
        mean_4 = s.rolling(4).mean().to_numpy()
        mean_8 = s.rolling(8).mean().to_numpy()
        mean_26 = s.rolling(26, min_periods=12).mean().to_numpy()
        std_8 = s.rolling(8).std().to_numpy()
        zero_12 = (s == 0).astype(float).rolling(12).mean().to_numpy()

        idx = np.arange(MIN_HISTORY - 1, n)
        if origins is not None:
            wanted = set(pd.to_datetime(origins))
            idx = np.array([i for i in idx if weeks[i] in wanted], dtype=int)
        for h in range(1, horizon + 1):
            t = idx + h
            if with_target:
                ok = t < n
                i, t = idx[ok], t[ok]
            else:
                i = idx
            if len(i) == 0:
                continue
            target_week = weeks[i] + pd.to_timedelta(7 * h, unit="D")
            sc = scale[i]
            ly_idx = i + h - 52
            last_year = np.where(ly_idx >= 0, y[np.clip(ly_idx, 0, None)], np.nan)
            ly_base_idx = i - 52
            ly_base = np.where(ly_base_idx >= 11,
                               [y[max(j - 11, 0):j + 1].mean() + 1.0 if j >= 11 else np.nan
                                for j in ly_base_idx], np.nan)
            row = {
                "product": product,
                "origin": weeks[i],
                "target_week": target_week,
                "h": float(h),
                "scale": sc,
                "log_scale": np.log(sc),
                "mean_4": mean_4[i] / sc,
                "mean_8": mean_8[i] / sc,
                "mean_26": mean_26[i] / sc,
                "std_8": std_8[i] / sc,
                "zero_share_12": zero_12[i],
                "last_year": last_year / sc,
                # How last year's week h compared with last year's level at the same time.
                "last_year_ratio": last_year / ly_base,
            }
            for k in range(1, N_LAGS + 1):
                row[f"lag_{k}"] = lags[k][i] / sc
            if with_target:
                row["y"] = y[t]
                row["y_scaled"] = y[t] / sc
            f = pd.DataFrame(row)
            frames.append(f)
    rows = pd.concat(frames, ignore_index=True)
    tw = pd.to_datetime(rows["target_week"])
    rows["target_week_num"] = tw.dt.isocalendar().week.astype(float).to_numpy()
    rows["target_month"] = tw.dt.month.astype(float)
    rows["weeks_to_xmas"] = _weeks_to_christmas(tw)
    # Model uses the numeric week of year; keep the date column for reporting.
    rows = rows.rename(columns={"target_week": "target_date"})
    rows["target_week"] = rows["target_week_num"]
    return rows.drop(columns=["target_week_num"])

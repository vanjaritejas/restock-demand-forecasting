"""Train, backtest and save the demand forecasting model.

Run:  python scripts/train.py

Backtest = "pretend it's an earlier date": we hide the last 16 weeks, forecast
them 4 weeks at a time using only data that existed then, and compare with
what really sold. Then we train the final model on all data and save it.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from demandcast.data import PROCESSED_DIR, build_dataset  # noqa: E402
from demandcast.evaluate import bias, coverage, stock_outcome, wape  # noqa: E402
from demandcast.features import FEATURES, FEATURES_GENERAL, HORIZON, make_rows  # noqa: E402
from demandcast.models import QuantileForecaster, baseline_last4, baseline_last_year  # noqa: E402

BACKTEST_WEEKS = 16
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"


def backtest(rows: pd.DataFrame, last_week: pd.Timestamp) -> pd.DataFrame:
    origins = [last_week - pd.Timedelta(weeks=BACKTEST_WEEKS - k) for k in range(0, BACKTEST_WEEKS, HORIZON)]
    preds = []
    for o in origins:
        train = rows[rows["target_date"] <= o]
        test = rows[rows["origin"] == o].copy()
        model = QuantileForecaster().fit(train)
        test[["p50", "p75", "p90"]] = model.predict(test)
        general = QuantileForecaster(features=list(FEATURES_GENERAL)).fit(train)
        test[["g50", "g75", "g90"]] = general.predict(test).to_numpy()
        test["last4"] = baseline_last4(test)
        test["last_year_bl"] = baseline_last_year(test)
        preds.append(test)
        print(f"  origin {o.date()}: trained on {len(train):,} rows, forecast {len(test):,}")
    return pd.concat(preds, ignore_index=True)


def summarise(bt: pd.DataFrame) -> dict:
    a = bt["y"]
    acc = {name: {"wape": wape(a, bt[col]), "bias": bias(a, bt[col])}
           for name, col in [("Last 4 weeks average", "last4"),
                             ("Same week last year", "last_year_bl"),
                             ("ML forecast (p50)", "p50"),
                             ("General ML, no calendar (p50)", "g50")]}
    policies = {
        "Order last 4 weeks average": bt["last4"],
        "ML: Lean (p50)": bt["p50"],
        "ML: Balanced (p75)": bt["p75"],
        "ML: Safe (p90)": bt["p90"],
        "Order 1.3x last 4 weeks": 1.3 * bt["last4"],
        "General ML: Balanced (p75)": bt["g75"],
    }
    stock = {name: stock_outcome(a, o) for name, o in policies.items()}
    # Fair comparison: give the simple rule a bigger safety buffer until it serves
    # as many customers as the ML level, then compare how much stock is left over.
    same_service = {}
    for col, label in [("p75", "Balanced"), ("p90", "Safe")]:
        ml = stock_outcome(a, bt[col])
        mults = np.linspace(0.8, 4.0, 641)
        fills = np.array([stock_outcome(a, m * bt["last4"])["fill_rate"] for m in mults])
        m = float(mults[np.argmin(np.abs(fills - ml["fill_rate"]))])
        rule = stock_outcome(a, m * bt["last4"])
        same_service[label] = {
            "fill_rate": ml["fill_rate"],
            "rule_multiplier": m,
            "ml_leftover": ml["leftover_units"],
            "rule_leftover": rule["leftover_units"],
            "leftover_saving": 1 - ml["leftover_units"] / rule["leftover_units"],
        }
    by_h = {int(h): {"ml_wape": wape(g["y"], g["p50"]), "last4_wape": wape(g["y"], g["last4"])}
            for h, g in bt.groupby("h")}
    return {
        "accuracy": acc,
        "stock_policies": stock,
        "same_service_comparison": same_service,
        "by_horizon": by_h,
        "p90_coverage": coverage(a, bt["p90"]),
        "p75_coverage": coverage(a, bt["p75"]),
        "backtest_rows": int(len(bt)),
        "backtest_products": int(bt["product"].nunique()),
        "backtest_weeks": [str(bt["target_date"].min().date()), str(bt["target_date"].max().date())],
    }


def main() -> None:
    t0 = time.time()
    print("Loading data ...")
    weekly, names = build_dataset()
    last_week = weekly["week"].max()
    print(f"  {weekly['product'].nunique()} products, {weekly['week'].nunique()} weeks "
          f"({weekly['week'].min().date()} to {last_week.date()})")

    rows = make_rows(weekly)
    print(f"Backtest over the last {BACKTEST_WEEKS} weeks ...")
    bt = backtest(rows, last_week)
    metrics = summarise(bt)

    print("Training final model on all data ...")
    final = QuantileForecaster().fit(rows)
    final_general = QuantileForecaster(features=list(FEATURES_GENERAL)).fit(rows)
    importance = pd.Series(final.models[0.5].booster_.feature_importance("gain"), index=FEATURES)
    metrics["feature_importance"] = (importance / importance.sum()).sort_values(ascending=False).round(4).to_dict()
    metrics["data"] = {"products": int(weekly["product"].nunique()), "weeks": int(weekly["week"].nunique()),
                       "first_week": str(weekly["week"].min().date()), "last_week": str(last_week.date()),
                       "total_units": float(weekly["units"].sum())}

    MODELS_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final, "general": final_general, "features": FEATURES,
                 "features_general": FEATURES_GENERAL}, MODELS_DIR / "forecaster.joblib")
    weekly.to_parquet(PROCESSED_DIR / "weekly_demand.parquet", index=False)
    names.rename("name").to_frame().to_parquet(PROCESSED_DIR / "product_names.parquet")
    bt[["product", "origin", "target_date", "h", "y", "p50", "p75", "p90", "g50", "g75", "g90", "last4"]].to_parquet(
        REPORTS_DIR / "backtest_predictions.parquet", index=False)
    with open(REPORTS_DIR / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    acc = metrics["accuracy"]
    print("\nAccuracy on hidden weeks (WAPE, lower is better):")
    for k, v in acc.items():
        print(f"  {k:24s} {v['wape']:.3f}   bias {v['bias']:+.3f}")
    print(f"  p90 coverage: {metrics['p90_coverage']:.3f}")
    print("\nStocking outcome:")
    for k, v in metrics["stock_policies"].items():
        print(f"  {k:28s} fill {v['fill_rate']:.3f}  lost {v['lost_units']:>9,.0f}  leftover {v['leftover_units']:>9,.0f}")
    print(f"\nDone in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

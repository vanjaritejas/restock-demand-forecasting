"""Fast checks on synthetic data (no download needed) plus a smoke test of the saved model."""
from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from demandcast.data import clean_transactions, to_weekly  # noqa: E402
from demandcast.evaluate import stock_outcome, wape  # noqa: E402
from demandcast.features import FEATURES, FEATURES_GENERAL, HORIZON, make_rows  # noqa: E402
from demandcast.forecast import (  # noqa: E402
    MODEL_PATH, UploadError, forecast_next_weeks, load_model, order_plan, read_sales_csv, sales_to_weekly,
)
from demandcast.models import QuantileForecaster  # noqa: E402


def synthetic_weekly(n_products=4, n_weeks=70, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    weeks = pd.date_range("2020-01-06", periods=n_weeks, freq="7D")
    rows = []
    for p in range(n_products):
        level = 20 * (p + 1)
        season = 1 + 0.3 * np.sin(np.arange(n_weeks) * 2 * np.pi / 52)
        y = rng.poisson(level * season)
        rows.append(pd.DataFrame({"product": f"P{p}", "week": weeks, "units": y.astype(float)}))
    return pd.concat(rows, ignore_index=True)


def test_clean_drops_cancellations_fees_and_returns():
    raw = pd.DataFrame({
        "Invoice": ["1", "C2", "3", "4", "5"],
        "StockCode": ["85123A", "85123A", "POST", "22423", "22423"],
        "Description": ["a", "a", "post", "b", "b"],
        "Quantity": [5, -5, 1, -2, 3],
        "InvoiceDate": pd.to_datetime(["2011-01-03"] * 5),
        "Price": [1.0, 1.0, 5.0, 1.0, 0.0],
    })
    out = clean_transactions(raw)
    assert list(out["Invoice"]) == ["1"]


def test_weekly_fills_missing_weeks_with_zero_and_drops_partial_week():
    lines = pd.DataFrame({
        "InvoiceDate": pd.to_datetime(["2021-01-04", "2021-01-18", "2021-01-25", "2021-01-26"]),
        "StockCode": ["A", "A", "A", "A"],
        "Quantity": [3, 4, 1, 1],
    })
    w = to_weekly(lines)
    # Week of 25 Jan only has data to Tuesday -> dropped; week of 11 Jan had no sales -> 0.
    assert list(w["week"].dt.strftime("%Y-%m-%d")) == ["2021-01-04", "2021-01-11", "2021-01-18"]
    assert list(w["units"]) == [3, 0, 4]


def test_features_use_only_the_past():
    w = synthetic_weekly(1, 40)
    rows = make_rows(w)
    y = w["units"].to_numpy()
    r = rows.iloc[0]
    origin_idx = int((w["week"] == r["origin"]).to_numpy().argmax())
    assert r["lag_1"] * r["scale"] == pytest.approx(y[origin_idx])
    target_idx = origin_idx + int(r["h"])
    assert r["y"] == pytest.approx(y[target_idx])
    assert pd.Timestamp(r["target_date"]) > pd.Timestamp(r["origin"])
    assert set(FEATURES) <= set(rows.columns)


def test_quantile_model_orders_and_beats_nothing():
    w = synthetic_weekly()
    rows = make_rows(w)
    model = QuantileForecaster(params=dict(n_estimators=60, learning_rate=0.1, verbose=-1, random_state=0,
                                           min_child_samples=10)).fit(rows)
    pred = model.predict(rows)
    assert (pred["p50"] <= pred["p75"]).all() and (pred["p75"] <= pred["p90"]).all()
    assert wape(rows["y"], pred["p50"]) < 0.5


def test_stock_outcome_math():
    out = stock_outcome([10, 10], [5, 15])
    assert out["lost_units"] == 5 and out["leftover_units"] == 5 and out["fill_rate"] == pytest.approx(0.75)


def test_upload_reader_guesses_columns_and_explains_errors():
    csv = io.StringIO("Order Date,Item Name,Qty Sold\n2021-01-04,Bread,3\n2021-01-05,Milk,2\n")
    s = read_sales_csv(csv)
    assert list(s.columns) == ["date", "product", "quantity"] and len(s) == 2
    with pytest.raises(UploadError, match="quantity"):
        read_sales_csv(io.StringIO("date,product\n2021-01-04,Bread\n"))


def test_too_little_history_is_a_friendly_error():
    if not MODEL_PATH.exists():
        pytest.skip("run scripts/train.py first")
    w = synthetic_weekly(1, 6)
    with pytest.raises(UploadError, match="at least"):
        forecast_next_weeks(load_model(general=True), w)


def test_saved_model_forecasts_four_weeks_for_an_uploaded_shop():
    if not MODEL_PATH.exists():
        pytest.skip("run scripts/train.py first")
    sample = ROOT / "data" / "sample" / "sample_shop_sales.csv"
    weekly = sales_to_weekly(read_sales_csv(sample))
    model = load_model(general=True)
    assert model.features == list(FEATURES_GENERAL)
    fc = forecast_next_weeks(model, weekly)
    assert fc.groupby("product")["h"].nunique().eq(HORIZON).all()
    assert (fc[["p50", "p75", "p90"]] >= 0).all().all()
    plan = order_plan(fc, "Safe", on_hand={fc["product"].iat[0]: 1e9})
    assert plan.loc[plan["product"] == fc["product"].iat[0], "to_order"].iat[0] == 0

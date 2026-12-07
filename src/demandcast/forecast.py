"""Use the saved model to forecast the next 4 weeks for any sales history.

Works for the built-in store data and for a CSV a shop uploads with three
columns: date, product, quantity (one row per sale or per day - both work).
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .data import to_weekly
from .features import HORIZON, MIN_HISTORY, make_rows

MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "forecaster.joblib"

STOCK_LEVELS = {
    "Lean": ("p50", "Least leftover stock. You will run out in about half of weeks."),
    "Balanced": ("p75", "A sensible middle. You run out in about 1 week in 4."),
    "Safe": ("p90", "Rarely run out (about 1 week in 10), but more stock on the shelf."),
}

DATE_HINTS = ("date", "day", "time", "invoicedate", "order_date")
PRODUCT_HINTS = ("product", "item", "sku", "name", "description", "stockcode")
QTY_HINTS = ("quantity", "qty", "units", "sold", "amount", "count")


class UploadError(ValueError):
    """A problem with an uploaded file, explained in plain words."""


def load_model(path: Path = MODEL_PATH, general: bool = False):
    """The full model knows this store's seasons; the general one is for other shops' data."""
    bundle = joblib.load(path)
    return bundle["general"] if general else bundle["model"]


def _guess(columns, hints):
    lower = {c: c.lower().replace(" ", "_") for c in columns}
    for h in hints:
        for c, lc in lower.items():
            if lc == h:
                return c
    for h in hints:
        for c, lc in lower.items():
            if h in lc:
                return c
    return None


def read_sales_csv(file) -> pd.DataFrame:
    """Read a shop's CSV and return date, product, quantity columns."""
    try:
        df = pd.read_csv(file)
    except Exception as exc:  # noqa: BLE001
        raise UploadError("We couldn't read this file. Please upload a CSV file (you can save "
                          "one from Excel with File > Save As > CSV).") from exc
    if df.empty:
        raise UploadError("The file is empty.")
    date_c = _guess(df.columns, DATE_HINTS)
    prod_c = _guess(df.columns, PRODUCT_HINTS)
    qty_c = _guess(df.columns, QTY_HINTS)
    missing = [n for n, c in [("date", date_c), ("product", prod_c), ("quantity", qty_c)] if c is None]
    if missing:
        raise UploadError("We couldn't find a column for: " + ", ".join(missing)
                          + ". Your file needs three columns: date, product, quantity.")
    out = pd.DataFrame({
        "date": pd.to_datetime(df[date_c], errors="coerce", dayfirst=False),
        "product": df[prod_c].astype(str).str.strip(),
        "quantity": pd.to_numeric(df[qty_c], errors="coerce"),
    }).dropna()
    out = out[out["quantity"] > 0]
    if out.empty:
        raise UploadError("We couldn't find any valid rows (a date, a product and a quantity above 0).")
    return out


def sales_to_weekly(sales: pd.DataFrame) -> pd.DataFrame:
    return to_weekly(sales, date_col="date", product_col="product", qty_col="quantity",
                     drop_last_partial=True)


def forecast_next_weeks(model, weekly: pd.DataFrame) -> pd.DataFrame:
    """Forecast weeks 1-4 after the last full week, for every product with enough history."""
    counts = weekly.groupby("product")["week"].count()
    ok = counts[counts >= MIN_HISTORY].index
    if len(ok) == 0:
        raise UploadError(f"We need at least {MIN_HISTORY} weeks of sales history to make a forecast. "
                          f"Your file has {int(counts.max()) if len(counts) else 0} weeks.")
    weekly = weekly[weekly["product"].isin(ok)]
    last = weekly["week"].max()
    rows = make_rows(weekly, horizon=HORIZON, with_target=False, origins=[last])
    preds = model.predict(rows)
    out = pd.concat([rows[["product", "target_date", "h"]].reset_index(drop=True),
                     preds.reset_index(drop=True)], axis=1)
    out = out.rename(columns={"target_date": "week"})
    out["h"] = out["h"].astype(int)
    return out


def order_plan(forecast: pd.DataFrame, level: str = "Balanced", on_hand: dict | None = None) -> pd.DataFrame:
    """Units to order per product for the next 4 weeks at the chosen stock level."""
    col = STOCK_LEVELS[level][0]
    plan = forecast.groupby("product").agg(next_week=(col, lambda s: s.iloc[0]),
                                           four_weeks=(col, "sum"),
                                           likely_4w=("p50", "sum")).reset_index()
    on_hand = on_hand or {}
    plan["on_hand"] = plan["product"].map(on_hand).fillna(0.0)
    plan["to_order"] = np.ceil(np.clip(plan["four_weeks"] - plan["on_hand"], 0, None))
    plan["next_week"] = np.round(plan["next_week"])
    plan["four_weeks"] = np.round(plan["four_weeks"])
    plan["likely_4w"] = np.round(plan["likely_4w"])
    return plan.sort_values("four_weeks", ascending=False).reset_index(drop=True)


def trend_word(weekly: pd.DataFrame, forecast: pd.DataFrame, product: str) -> tuple[str, float]:
    """Compare the next 4 weeks (likely) with the last 4 weeks of real sales."""
    recent = weekly[weekly["product"] == product].sort_values("week")["units"].tail(4).sum()
    ahead = forecast[forecast["product"] == product]["p50"].sum()
    if recent <= 0:
        return "new demand", 0.0
    change = ahead / recent - 1
    if change > 0.15:
        return "going up", change
    if change < -0.15:
        return "going down", change
    return "steady", change

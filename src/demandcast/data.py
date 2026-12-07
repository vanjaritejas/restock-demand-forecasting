"""Load the UCI Online Retail II data and turn it into weekly demand per product.

Source: UCI Machine Learning Repository, "Online Retail II" (Chen, 2019).
A UK-based online gift wholesaler, Dec 2009 - Dec 2011. Many customers are
small shops that resell the products, so this is real B2B demand data.
"""
from __future__ import annotations

from pathlib import Path
import urllib.request
import zipfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
UCI_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

# Stock codes that are fees, postage or manual adjustments rather than products.
NON_PRODUCT_CODES = {"POST", "DOT", "M", "m", "C2", "ADJUST", "ADJUST2", "BANK CHARGES",
                     "PADS", "D", "CRUK", "S", "B", "AMAZONFEE", "TEST001", "TEST002"}

WEEK_FREQ = "W-SUN"  # weeks run Monday-Sunday; a week is labelled by its Monday


def download_raw(force: bool = False) -> Path:
    """Download the dataset zip from UCI and extract the Excel file."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    xlsx = RAW_DIR / "online_retail_II.xlsx"
    if xlsx.exists() and not force:
        return xlsx
    zip_path = RAW_DIR / "online_retail_ii.zip"
    urllib.request.urlretrieve(UCI_URL, zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extract("online_retail_II.xlsx", RAW_DIR)
    return xlsx


def load_transactions() -> pd.DataFrame:
    """Return all raw invoice lines (both Excel sheets), cached as parquet."""
    cache = RAW_DIR / "online_retail_ii.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    xlsx = download_raw()
    sheets = pd.read_excel(xlsx, sheet_name=None,
                           dtype={"Invoice": str, "StockCode": str, "Description": str})
    df = pd.concat(sheets.values(), ignore_index=True)
    df.to_parquet(cache, index=False)
    return df


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Keep real product sales: no cancellations, returns, fees or free items."""
    out = df.copy()
    out["Invoice"] = out["Invoice"].astype(str)
    out["StockCode"] = out["StockCode"].astype(str).str.strip().str.upper()
    out = out[~out["Invoice"].str.startswith("C")]
    out = out[(out["Quantity"] > 0) & (out["Price"] > 0)]
    out = out[~out["StockCode"].isin({c.upper() for c in NON_PRODUCT_CODES})]
    # Real products have codes that start with a digit (e.g. 85123A); the rest are
    # gift vouchers, samples and manual entries.
    out = out[out["StockCode"].str[0].str.isdigit()]
    return out


def to_weekly(lines: pd.DataFrame, date_col: str = "InvoiceDate", product_col: str = "StockCode",
              qty_col: str = "Quantity", drop_last_partial: bool = True) -> pd.DataFrame:
    """Weekly units per product, with weeks that had no sales filled in as 0.

    Returns a long table: product, week (Monday), units.
    """
    d = lines[[date_col, product_col, qty_col]].copy()
    d[date_col] = pd.to_datetime(d[date_col])
    d["week"] = d[date_col].dt.to_period(WEEK_FREQ).dt.start_time
    if drop_last_partial:
        last_day = d[date_col].max().normalize()
        last_week = d["week"].max()
        if last_day < last_week + pd.Timedelta(days=6):
            d = d[d["week"] < last_week]
    weekly = d.groupby([product_col, "week"])[qty_col].sum().rename("units")
    weeks = pd.date_range(d["week"].min(), d["week"].max(), freq="7D")
    products = weekly.index.get_level_values(0).unique()
    full = pd.MultiIndex.from_product([products, weeks], names=["product", "week"])
    weekly.index = weekly.index.set_names(["product", "week"])
    weekly = weekly.reindex(full, fill_value=0).reset_index()
    weekly["units"] = weekly["units"].astype(float)
    return weekly


def product_names(lines: pd.DataFrame) -> pd.Series:
    """Most common description for each stock code, in readable case."""
    names = (lines.dropna(subset=["Description"])
             .groupby("StockCode")["Description"]
             .agg(lambda s: s.astype(str).str.strip().mode().iat[0]))
    return names.str.capitalize()


def select_regular_products(weekly: pd.DataFrame, min_active_share: float = 0.85) -> list[str]:
    """Products that sold in most weeks. Very sparse items need a different method."""
    active = weekly.assign(sold=weekly["units"] > 0).groupby("product")["sold"].mean()
    return sorted(active[active >= min_active_share].index)


def build_dataset(min_active_share: float = 0.85) -> tuple[pd.DataFrame, pd.Series]:
    """Cleaned weekly demand for regular products, plus product names."""
    lines = clean_transactions(load_transactions())
    weekly = to_weekly(lines)
    keep = select_regular_products(weekly, min_active_share)
    weekly = weekly[weekly["product"].isin(keep)].reset_index(drop=True)
    names = product_names(lines).reindex(keep)
    return weekly, names

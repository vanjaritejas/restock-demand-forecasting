"""Make a small example CSV a shop owner can download, look at and upload.

It uses real daily sales of 6 products from the UCI data (last 40 weeks), in
the simple format the app accepts: date, product, quantity.

Run:  python scripts/make_sample.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from demandcast.data import clean_transactions, load_transactions, product_names  # noqa: E402

PRODUCTS = ["85123A", "22423", "84879", "47566", "20725", "21212"]


def main() -> None:
    lines = clean_transactions(load_transactions())
    names = product_names(lines)
    end = lines["InvoiceDate"].max().normalize() - pd.Timedelta(days=4)  # stop at the last full week
    start = end - pd.Timedelta(weeks=40)
    d = lines[lines["StockCode"].isin(PRODUCTS) & (lines["InvoiceDate"] >= start) & (lines["InvoiceDate"] < end)]
    daily = (d.assign(date=d["InvoiceDate"].dt.date, product=d["StockCode"].map(names))
              .groupby(["date", "product"])["Quantity"].sum().rename("quantity").reset_index())
    out = ROOT / "data" / "sample" / "sample_shop_sales.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out, index=False)
    print(f"Wrote {len(daily)} rows for {daily['product'].nunique()} products to {out}")
    print(daily.head())


if __name__ == "__main__":
    main()

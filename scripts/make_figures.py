"""Charts for the PDF report, all drawn from the saved results.

Run after scripts/train.py:  python scripts/make_figures.py
Writes PNGs to reports/figures/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from demandcast.evaluate import stock_outcome, wape  # noqa: E402

FIG = ROOT / "reports" / "figures"
INK, INK2, INK3, LINE = "#16181d", "#4b5160", "#6b7180", "#e7e4dc"
BLUE, BLUE_SOFT, GREY, AMBER = "#1d4ed8", "#c9d7f8", "#cfcbc1", "#b45309"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": LINE, "axes.labelcolor": INK2,
    "xtick.color": INK3, "ytick.color": INK3, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#f0eee8", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlecolor": INK, "axes.titlelocation": "left",
    "figure.dpi": 200, "savefig.bbox": "tight", "savefig.facecolor": "white",
})

weekly = pd.read_parquet(ROOT / "data" / "processed" / "weekly_demand.parquet")
names = pd.read_parquet(ROOT / "data" / "processed" / "product_names.parquet")["name"]
bt = pd.read_parquet(ROOT / "reports" / "backtest_predictions.parquet")
m = json.loads((ROOT / "reports" / "metrics.json").read_text())


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name)
    plt.close(fig)


# 1. Total weekly demand: the seasons the model has to learn
tot = weekly.groupby("week")["units"].sum() / 1000
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.bar(tot.index, tot.values, width=6, color=GREY)
test_start = bt["target_date"].min()
ax.axvspan(test_start - pd.Timedelta(days=3), tot.index.max() + pd.Timedelta(days=4), color=BLUE_SOFT, alpha=0.45, lw=0)
ax.text(test_start, tot.max() * 0.97, "  hidden test weeks", color=BLUE, fontsize=9, va="top")
ax.set_title("Units sold per week, all 522 products")
ax.set_ylabel("Thousand units")
save(fig, "weekly_total.png")

# 2. Accuracy by method
acc = m["accuracy"]
labels = ["Same week\nlast year", "Average of\nlast 4 weeks", "Restock\ngeneral model", "Restock\nstore model"]
vals = [acc["Same week last year"]["wape"], acc["Last 4 weeks average"]["wape"],
        acc["General ML, no calendar (p50)"]["wape"], acc["ML forecast (p50)"]["wape"]]
fig, ax = plt.subplots(figsize=(7, 3.2))
bars = ax.barh(labels, vals, color=[GREY, GREY, BLUE_SOFT, BLUE], height=0.6)
for b, v in zip(bars, vals):
    ax.text(v + 0.01, b.get_y() + b.get_height() / 2, f"{v:.3f}", va="center", color=INK, fontsize=9)
ax.set_xlim(0, max(vals) * 1.15)
ax.set_xlabel("WAPE: total error ÷ total sales (lower is better)")
ax.set_title("Forecast error on 16 hidden weeks")
ax.grid(axis="y", visible=False)
save(fig, "accuracy.png")

# 3. Error by weeks ahead
h = m["by_horizon"]
ks = sorted(h, key=int)
fig, ax = plt.subplots(figsize=(6.5, 3))
x = np.arange(len(ks))
ax.bar(x - 0.18, [h[k]["last4_wape"] for k in ks], 0.36, color=GREY, label="Average of last 4 weeks")
ax.bar(x + 0.18, [h[k]["ml_wape"] for k in ks], 0.36, color=BLUE, label="Restock store model")
ax.set_xticks(x, [f"{k} week{'s' if k != '1' else ''} ahead" for k in ks])
ax.set_ylabel("WAPE (lower is better)")
ax.set_title("Error by how far ahead we forecast")
ax.legend(frameon=False, fontsize=9, loc="upper left")
ax.set_ylim(0, max(h[k]["last4_wape"] for k in ks) * 1.25)
save(fig, "by_horizon.png")

# 4. Stock trade-off: share of demand served vs leftover stock
a = bt["y"].to_numpy()
mults = np.linspace(0.6, 3.2, 40)
rule = [stock_outcome(a, mu * bt["last4"]) for mu in mults]
ml = [stock_outcome(a, bt[c]) for c in ["p50", "p75", "p90"]]
fig, ax = plt.subplots(figsize=(7, 3.8))
ax.plot([r["leftover_units"] / 1e3 for r in rule], [100 * r["fill_rate"] for r in rule], color=INK3, lw=2,
        label='Simple rule: "last 4 weeks × safety factor"')
ax.plot([r["leftover_units"] / 1e3 for r in ml], [100 * r["fill_rate"] for r in ml], color=BLUE, lw=2.5,
        marker="o", ms=7, label="Restock: Lean, Balanced, Safe")
for r, t in zip(ml, ["Lean", "Balanced", "Safe"]):
    ax.annotate(t, (r["leftover_units"] / 1e3, 100 * r["fill_rate"]), textcoords="offset points", xytext=(8, -12),
                color=BLUE, fontsize=9, fontweight="bold")
ax.set_xlabel("Leftover stock over the 16 weeks (thousand units)")
ax.set_ylabel("Customer demand served (%)")
ax.set_title("Serving customers vs leftover stock (up and left is better)")
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.set_xlim(0, 1500)
save(fig, "tradeoff.png")

# 5. One product: forecast vs what really sold
prod = "85123A"
hist = weekly[(weekly["product"] == prod) & (weekly["week"] >= test_start - pd.Timedelta(weeks=24))]
b = bt[bt["product"] == prod].sort_values("target_date")
fig, ax = plt.subplots(figsize=(8, 3.4))
ax.fill_between(b["target_date"], b["p50"], b["p90"], color=BLUE_SOFT, alpha=0.8, lw=0, label="Most likely → busy week",
                zorder=1)
ax.bar(hist["week"], hist["units"], width=5, color=GREY, label="Really sold", zorder=2, alpha=0.9)
ax.plot(b["target_date"], b["p50"], color=BLUE, lw=2, label="Most likely (p50)", zorder=3)
import matplotlib.dates as mdates  # noqa: E402
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.axvline(test_start - pd.Timedelta(days=3.5), color=INK3, ls="--", lw=1)
ax.text(test_start, ax.get_ylim()[1] * 0.95, " forecasts start", color=INK3, fontsize=9, va="top")
ax.set_title(f"{names.get(prod, prod)}: forecast vs real sales")
ax.set_ylabel("Units per week")
ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=3)
ax.set_ylim(0, max(hist["units"].max(), b["p90"].max()) * 1.25)
save(fig, "example_product.png")

# 6. What the model pays attention to
friendly = {
    "target_week": "Week of the year", "weeks_to_xmas": "Weeks until Christmas", "lag_1": "Sales last week",
    "log_scale": "How big a seller it is", "last_year": "Same week last year", "mean_26": "6-month average",
    "mean_4": "4-week average", "mean_8": "8-week average", "target_month": "Month", "std_8": "How jumpy sales are",
    "h": "Weeks ahead", "last_year_ratio": "Last year's change", "zero_share_12": "Weeks with no sales",
}
fi = pd.Series(m["feature_importance"]).head(8)[::-1]
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.barh([friendly.get(k, k.replace("_", " ")) for k in fi.index], 100 * fi.values, color=BLUE, height=0.6)
for i, v in enumerate(100 * fi.values):
    ax.text(v + 0.6, i, f"{v:.0f}%", va="center", fontsize=9, color=INK)
ax.set_xlabel("Share of the model's decisions (gain importance)")
ax.set_title("What the store model pays most attention to")
ax.grid(axis="y", visible=False)
save(fig, "importance.png")

print("Figures written to", FIG)
print("check:", round(wape(bt["y"], bt["p50"]), 3))

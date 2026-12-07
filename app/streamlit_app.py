"""Restock: plain-language demand forecasting for small shops.

Run locally:
    streamlit run app/streamlit_app.py

Flow for a non-technical user:
  1. pick data (try the demo shop, or upload a CSV: date, product, quantity)
  2. pick a stock level (Lean / Balanced / Safe)
  3. get an order list + a simple chart per product
Technical detail is in the optional "How it works" section. Design: DESIGN.md.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from demandcast.data import PROCESSED_DIR  # noqa: E402
from demandcast.features import MIN_HISTORY  # noqa: E402
from demandcast.forecast import (  # noqa: E402
    STOCK_LEVELS, UploadError, forecast_next_weeks, load_model, order_plan, read_sales_csv,
    sales_to_weekly, trend_word,
)
from ui import BOX, CHECK, TREND, TREND_CLASS, hero_demo, inject, show  # noqa: E402

st.set_page_config(page_title="Restock · Know what to order next week", page_icon=":material/inventory_2:",
                   layout="wide")
inject()

SAMPLE_CSV = ROOT / "data" / "sample" / "sample_shop_sales.csv"
DEMO_TOP_N = 30


# --------------------------------------------------------------------------
# Data and model (cached)
# --------------------------------------------------------------------------
@st.cache_resource
def get_model(general: bool):
    return load_model(general=general)


@st.cache_data
def demo_data() -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    """The demo pretends "today" is the last backtest date (31 Oct 2011).

    Its forecasts come from the backtest, made by a model that had only seen
    sales up to that day, so we can honestly show what really sold next.
    """
    weekly = pd.read_parquet(PROCESSED_DIR / "weekly_demand.parquet")
    names = pd.read_parquet(PROCESSED_DIR / "product_names.parquet")["name"].to_dict()
    bt = pd.read_parquet(ROOT / "reports" / "backtest_predictions.parquet")
    today = bt["origin"].max()
    past = weekly[weekly["week"] <= today]
    recent = past[past["week"] > today - pd.Timedelta(weeks=12)]
    top = recent.groupby("product")["units"].sum().nlargest(DEMO_TOP_N).index
    fc = (bt[(bt["origin"] == today) & bt["product"].isin(top)]
          .rename(columns={"target_date": "week", "y": "actual"})
          [["product", "week", "h", "p50", "p75", "p90", "actual"]].reset_index(drop=True))
    fc["h"] = fc["h"].astype(int)
    return past[past["product"].isin(top)].copy(), {p: names.get(p, p) for p in top}, fc


@st.cache_data
def metrics() -> dict | None:
    p = ROOT / "reports" / "metrics.json"
    return json.loads(p.read_text()) if p.exists() else None


@st.cache_data(show_spinner=False)
def run_forecast(weekly: pd.DataFrame, general: bool) -> pd.DataFrame:
    return forecast_next_weeks(get_model(general), weekly)


def fmt(n: float) -> str:
    return f"{int(round(n)):,}"


# --------------------------------------------------------------------------
# Top bar + hero
# --------------------------------------------------------------------------
show(f"""
<div class="rs rs-nav">
  <div class="rs-logo"><span class="mark">{BOX}</span>Restock</div>
  <div class="rs-nav-links"><a href="#start" target="_self">Get a forecast</a><a href="#how" target="_self">How it works</a></div>
</div>""")

left, right = st.columns([11, 9], gap="large", vertical_alignment="center")
with left:
    show(f"""
<div class="rs rs-hero">
  <div class="rs-eyebrow">Stock planning for small shops</div>
  <h1>Know how much to order next week.</h1>
  <p class="rs-lead">Restock reads your past sales and tells you how many of each product you will
  probably sell in the next four weeks, and how many to order so you don't run out or overstock.</p>
  <div class="rs-cta">
    <a class="rs-btn primary" href="#start" target="_self">Try it now</a>
    <a class="rs-btn secondary" href="#how" target="_self">How it works</a>
  </div>
  <div class="rs-trust">
    <span>{CHECK}Learned from 2 years of real store sales</span>
    <span>{CHECK}Just upload a spreadsheet</span>
    <span>{CHECK}No sign-up, nothing is saved</span>
  </div>
</div>""")
with right:
    show(hero_demo())

show("""
<div class="rs rs-steps">
  <div class="rs-step"><div class="rs-num">1</div><div><h3>Add your sales</h3>
  <p>Upload a spreadsheet with date, product and quantity, or try our demo shop.</p></div></div>
  <div class="rs-step"><div class="rs-num">2</div><div><h3>Choose how careful to be</h3>
  <p>Lean, Balanced or Safe: less leftover stock, or fewer empty shelves.</p></div></div>
  <div class="rs-step"><div class="rs-num">3</div><div><h3>Get your order list</h3>
  <p>How many to order for each product, with a simple chart. Download it as a spreadsheet.</p></div></div>
</div>""")

# --------------------------------------------------------------------------
# Step 1 + 2: inputs
# --------------------------------------------------------------------------
show("""
<div class="rs rs-section" id="start">
  <h2>Get your forecast</h2>
  <p class="sub">Takes about a minute. Your file stays in this browser session and is never stored.</p>
</div>""")

with st.container(key="rscard_inputs"):
    c1, c2 = st.columns(2, gap="large")
    with c1:
        show('<div class="rs-label">1. Whose sales?</div>')
        source = st.segmented_control("Whose sales?", ["Demo shop", "My own sales"], default="Demo shop",
                                      label_visibility="collapsed", key="source")
        source = source or "Demo shop"
        uploaded = None
        if source == "Demo shop":
            show('<p class="rs-hint">A real UK gift wholesaler that sells to small shops. '
                 'We use its 30 best-selling products.</p>')
        else:
            uploaded = st.file_uploader("Your sales file (CSV)", type=["csv"], label_visibility="collapsed")
            show(f'<p class="rs-hint">A CSV with three columns: <b>date</b>, <b>product</b>, <b>quantity</b>. '
                 f'One row per sale or per day is fine. At least {MIN_HISTORY} weeks of history.</p>')
            st.download_button("Download an example file", SAMPLE_CSV.read_bytes(), "restock_example_sales.csv",
                               "text/csv", type="secondary")
    with c2:
        show('<div class="rs-label">2. How careful should we be?</div>')
        level = st.segmented_control("Stock level", list(STOCK_LEVELS), default="Balanced",
                                     label_visibility="collapsed", key="level")
        level = level or "Balanced"
        show(f'<p class="rs-hint">{STOCK_LEVELS[level][1]}</p>')

    go = st.button("Show my forecast", type="primary")

if go:
    st.session_state["ran"] = True

if not st.session_state.get("ran"):
    st.stop()

# --------------------------------------------------------------------------
# Build the forecast
# --------------------------------------------------------------------------
demo_fc = None
if source == "Demo shop":
    weekly, names, demo_fc = demo_data()
    general = False
else:
    if uploaded is None:
        st.info("Upload your sales file above, or switch to the demo shop.")
        st.stop()
    try:
        sales = read_sales_csv(uploaded)
        weekly = sales_to_weekly(sales)
        names = {p: p for p in weekly["product"].unique()}
        general = True
    except UploadError as e:
        st.error(str(e))
        st.stop()

try:
    with st.spinner("Working out your forecast..."):
        fc = demo_fc if demo_fc is not None else run_forecast(weekly, general)
except UploadError as e:
    st.error(str(e))
    st.stop()

plan = order_plan(fc, level)
plan["name"] = plan["product"].map(names).fillna(plan["product"])
trends = {p: trend_word(weekly, fc, p) for p in plan["product"]}
plan["trend"] = plan["product"].map(lambda p: trends[p][0])
first_week = fc["week"].min()
last_week = fc["week"].max() + pd.Timedelta(days=6)
period = f"{first_week:%-d %b} – {last_week:%-d %b %Y}"
demo_note = ("" if demo_fc is None else
             f" <br>Demo: we pretend today is <b>{first_week - pd.Timedelta(days=1):%-d %b %Y}</b>. The forecast only used "
             "sales up to that day, so you can compare it with what really sold afterwards.")

# --------------------------------------------------------------------------
# Step 3: results
# --------------------------------------------------------------------------
show(f"""
<div class="rs rs-section" id="results" style="margin-top:56px">
  <h2>Your order list</h2>
  <p class="sub">For the 4 weeks from {period}, at the <b>{level}</b> stock level.
  Change the level above to see how the numbers move.{demo_note}</p>
</div>""")

n_up = int((plan["trend"] == "going up").sum())
n_down = int((plan["trend"] == "going down").sum())
show(f"""
<div class="rs-tiles">
  <div class="rs-tile"><div class="v">{len(plan)}</div><div class="l">Products forecast</div></div>
  <div class="rs-tile"><div class="v">{fmt(plan['to_order'].sum())}</div><div class="l">Units to order in total</div></div>
  <div class="rs-tile"><div class="v">{n_up}</div><div class="l">Products selling more than last month</div></div>
  <div class="rs-tile"><div class="v">{n_down}</div><div class="l">Products selling less than last month</div></div>
</div>""")

pick_col, card_col = st.columns([13, 8], gap="large")

with pick_col:
    labels = {row["product"]: row["name"] for _, row in plan.iterrows()}
    product = st.selectbox("Look at one product", list(labels), format_func=lambda p: labels[p], key="product")

    # Chart: last 26 weeks sold (grey) + next 4 weeks forecast (blue) with a "busy week" cap.
    col = STOCK_LEVELS[level][0]
    hist = weekly[weekly["product"] == product].sort_values("week").tail(26)
    f = fc[fc["product"] == product].sort_values("week")
    chart_df = pd.concat([
        pd.DataFrame({"week": hist["week"], "units": hist["units"], "kind": "Sold", "busy": None}),
        pd.DataFrame({"week": f["week"], "units": f[col], "kind": "Forecast", "busy": f["p90"]}),
    ], ignore_index=True)
    color = alt.Color("kind:N", scale=alt.Scale(domain=["Sold", "Forecast"], range=["#cfcbc1", "#1d4ed8"]),
                      legend=alt.Legend(title=None, orient="top-left", direction="horizontal"))
    base = alt.Chart(chart_df).encode(x=alt.X("week:T", title=None, axis=alt.Axis(format="%-d %b", labelColor="#6b7180",
                                                                                  tickColor="#e7e4dc", domainColor="#e7e4dc")))
    busy = base.transform_filter("datum.kind == 'Forecast'").mark_bar(
        color="#eaf0fd", stroke="#9db5f0", strokeDash=[3, 2], cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=14
    ).encode(y="busy:Q", tooltip=[alt.Tooltip("week:T", title="Week of", format="%-d %b %Y"),
                                  alt.Tooltip("busy:Q", title="Busy week", format=",.0f")])
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=14).encode(
        y=alt.Y("units:Q", title="Units per week", axis=alt.Axis(labelColor="#6b7180", titleColor="#6b7180",
                                                                 gridColor="#f0eee8", domain=False, tickCount=5)),
        color=color,
        tooltip=[alt.Tooltip("week:T", title="Week of", format="%-d %b %Y"), alt.Tooltip("kind:N", title=" "),
                 alt.Tooltip("units:Q", title="Units", format=",.0f")])
    layers = busy + bars
    if "actual" in f:
        real = pd.DataFrame({"week": f["week"], "real": f["actual"], "what": "Really sold"})
        layers = layers + alt.Chart(real).mark_tick(color="#16181d", thickness=2.5, size=22).encode(
            x="week:T", y="real:Q",
            tooltip=[alt.Tooltip("week:T", title="Week of", format="%-d %b %Y"),
                     alt.Tooltip("real:Q", title="Really sold", format=",.0f")])
    chart = layers.properties(height=300).configure_view(stroke=None).configure(background="#ffffff")
    with st.container(key="rspanel_chart"):
        st.altair_chart(chart, use_container_width=True)
        show('<p class="rs-note" style="margin:-4px 0 10px !important">Grey: what really sold. Blue: what we expect '
             f'at the {level} level. Dashed box: a busy week (only 1 week in 10 should be higher).'
             + (' Black line: what really sold (demo only).' if demo_fc is not None else '') + '</p>')

with card_col:
    row = plan[plan["product"] == product].iloc[0]
    word, change = trends[product]
    recent4 = hist["units"].tail(4).sum()
    if word == "going up":
        reason = (f"Expected sales for the next 4 weeks are about {abs(change):.0%} higher than the last 4 weeks, "
                  "so order more than usual.")
    elif word == "going down":
        reason = (f"Expected sales for the next 4 weeks are about {abs(change):.0%} lower than the last 4 weeks, "
                  "so order less than usual to avoid leftover stock.")
    elif word == "steady":
        reason = "Sales look steady, so a normal order should be about right."
    else:
        reason = "This product had no recent sales, so treat this number with care."
    extra = row["to_order"] - row["likely_4w"]
    if level != "Lean" and extra > 0:
        reason += (f" You will most likely sell about {fmt(row['likely_4w'])}. The extra {fmt(extra)} are safety "
                   "stock for busy weeks.")
    weeks_html = "".join(
        f'<div class="rs-wk"><span>Week of {r["week"]:%-d %b}</span><span>{fmt(r[col])}</span></div>'
        for _, r in f.iterrows())
    if demo_fc is not None:
        real4, ordered = f["actual"].sum(), row["to_order"]
        served = min(real4, ordered) / real4 if real4 else 1.0
        weeks_html += (f'<div class="rs-wk" style="color:var(--ink-2)"><span>Really sold in these 4 weeks</span>'
                       f'<span>{fmt(real4)}</span></div>'
                       f'<p class="rs-note">With this order you could have served {served:.0%} of those customers.</p>')
    with st.container(key="rsorder_card"):
        show(f"""
<div class="rs">
  <div class="rs-oc-top">
    <div><div class="rs-oc-name">{html.escape(str(row['name']))}</div>
    <div class="rs-oc-code">Sold {fmt(recent4)} in the last 4 weeks</div></div>
    <span class="rs-chip {TREND_CLASS[word]}">{TREND[word]}{word.capitalize()}</span>
  </div>
  <div class="rs-oc-big">{fmt(row['to_order'])}<small>units to order</small></div>
  <p class="rs-oc-sub">for the next 4 weeks, about {fmt(row['four_weeks'] / 4)} a week</p>
  <p class="rs-reason">{reason}</p>
  <div class="rs-weeks">{weeks_html}</div>
</div>""")

# Full order list + download
show('<div class="rs" style="margin-top:28px"><div class="rs-label">All products</div></div>')
table = pd.DataFrame({
    "Product": plan["name"],
    "Order for 4 weeks": plan["to_order"].astype(int),
    "Next week": plan["next_week"].astype(int),
    "Most likely 4 weeks": plan["likely_4w"].astype(int),
    "Trend": plan["trend"].str.capitalize(),
})
st.dataframe(table, hide_index=True, use_container_width=True,
             column_config={"Order for 4 weeks": st.column_config.NumberColumn(format="%d", help=f"At the {level} level"),
                            "Most likely 4 weeks": st.column_config.NumberColumn(
                                format="%d", help="The middle estimate: half of the time sales are higher")})
st.download_button("Download order list", table.to_csv(index=False).encode(), f"restock_order_list_{level.lower()}.csv",
                   "text/csv", type="primary")

# --------------------------------------------------------------------------
# How it works (optional, for curious users)
# --------------------------------------------------------------------------
m = metrics()
show("""
<div class="rs rs-section" id="how">
  <h2>How it works</h2>
  <p class="sub">You don't need to read this to use Restock. It's here if you want to know why you can trust the numbers.</p>
</div>
<div class="rs rs-how">
  <div><h3>It learns from real sales</h3><p>We trained it on two years of weekly sales of 522 products from a real
  UK store (over 1 million sales lines), so it has seen busy seasons, quiet weeks and sudden spikes.</p></div>
  <div><h3>It gives a range, not a guess</h3><p>For every week it works out a "most likely" number and a
  "busy week" number. Your stock level picks a point in that range.</p></div>
  <div><h3>It was tested on weeks it never saw</h3><p>We hid the last 16 weeks of sales, asked it to forecast
  them, then compared with what really sold.</p></div>
</div>""")

if m:
    acc = m["accuracy"]
    better = 1 - acc["ML forecast (p50)"]["wape"] / acc["Last 4 weeks average"]["wape"]
    saving = m["same_service_comparison"]["Balanced"]["leftover_saving"]
    cover = m["p90_coverage"]
    show(f"""
<div class="rs-proof">
  <div class="c"><div class="v">{better:.0%}</div><div class="l">closer to real sales than ordering
  "the average of the last 4 weeks"</div></div>
  <div class="c"><div class="v">{saving:.0%}</div><div class="l">less leftover stock, while serving the same share of
  customers as that simple rule with extra safety stock</div></div>
  <div class="c"><div class="v">{cover:.0%}</div><div class="l">of weeks stayed at or below the "busy week" number
  (the goal is 90%)</div></div>
</div>""")
    with st.expander("Details for technical readers"):
        rows = [{"Method": k, "WAPE (lower is better)": round(v["wape"], 3), "Bias": round(v["bias"], 3)}
                for k, v in acc.items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        st.markdown(
            "- **Model:** LightGBM quantile regression (p50, p75, p90), one global model across all products, "
            "forecasting 1 to 4 weeks ahead directly.\n"
            "- **Features:** the last 8 weeks of sales, 4/8/26-week averages, volatility, share of zero weeks, "
            "same week last year, week of year and weeks to Christmas. All sales features are divided by each "
            "product's recent average, so one model works for small and large sellers.\n"
            "- **Your own file** uses a *general* version of the model without the calendar features, because your "
            "shop's busy seasons may be different from this store's.\n"
            f"- **Backtest:** {m['backtest_products']} products, weeks {m['backtest_weeks'][0]} to "
            f"{m['backtest_weeks'][1]}, retrained every 4 weeks on past data only.\n"
            "- **WAPE** = total forecast error ÷ total real sales.\n"
            "- **Full report:** [20-page PDF with every result, chart and limit]"
            "(https://github.com/vanjaritejas/restock-demand-forecasting/blob/main/docs/Restock_Report.pdf)")

show("""
<div class="rs-foot"><a href="https://github.com/vanjaritejas/restock-demand-forecasting/blob/main/docs/Restock_Report.pdf" target="_blank">Read the full report (PDF)</a> ·
<a href="https://github.com/vanjaritejas/restock-demand-forecasting" target="_blank">Code on GitHub</a><br>Data: <a href="https://archive.ics.uci.edu/dataset/502/online+retail+ii" target="_blank">Online Retail II</a>
(UCI Machine Learning Repository, CC BY 4.0), a UK online gift wholesaler, Dec 2009 – Dec 2011. Demo project:
forecasts can be wrong, so check the numbers against what you know about your shop before you order.</div>""")

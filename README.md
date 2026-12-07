# Restock: know how much to order next week

Restock is a demand forecasting web app for small shops. It reads past sales and
tells a shop owner, in plain words, **how many of each product they will probably
sell in the next 4 weeks and how many to order**, so they neither run out nor
sit on leftover stock.

**Live app:** https://restock-demand-forecasting.streamlit.app

**Full report (PDF, 20 pages, plain language):** [docs/Restock_Report.pdf](docs/Restock_Report.pdf)

![Restock home page](docs/screenshots/home_desktop.jpg)

## The industry problem

Every retailer, restaurant and wholesaler has to decide how much to order before
they know what customers will buy.

* **Order too little** and shelves go empty: lost sales and unhappy customers.
* **Order too much** and money is stuck in leftover stock that may spoil, go out
  of season or need discounting.

Large chains pay for forecasting software and data teams. Most small shops
order by gut feeling or a simple rule such as "order what I sold last month".
Restock gives them a forecast, a *range* (normal week vs busy week), and an
order list they can download, with no technical knowledge needed.

## Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
(UCI Machine Learning Repository, CC BY 4.0): every sale of a real UK online
gift wholesaler from December 2009 to December 2011, about 1.07 million
invoice lines. Many of its customers are small shops.

Cleaning (`src/demandcast/data.py`): remove cancellations, returns, zero-price
lines, postage, fees and manual adjustments; add up units per product per
week (Monday-Sunday), fill weeks with no sales as 0, and drop the final
partial week. We keep the **522 products that sold in at least 85% of weeks**
(very sparse items need a different method). That leaves 105 weeks of history.

## Method

* **One global model for all products** (LightGBM). It forecasts 1, 2, 3 and 4
  weeks ahead directly.
* **Scale-free features:** the last 8 weeks of sales, 4/8/26-week averages,
  volatility, share of zero-sale weeks, the same week last year, week of year
  and weeks until Christmas. Sales features are divided by each product's
  recent average, so the same model works for a product that sells 20 a week
  and one that sells 2,000, and for a new shop's own data.
* **Quantile forecasts** p50 / p75 / p90 instead of one number. The app turns
  them into three stock levels a shop owner understands:
  **Lean** (p50), **Balanced** (p75) and **Safe** (p90).
* **Two versions of the model.** The *store model* uses the calendar features
  and powers the demo shop. Uploaded files use a *general model* without
  calendar features, because another shop's busy seasons won't match this
  store's huge pre-Christmas peak.

## Results (backtest on 16 hidden weeks)

We hid the last 16 weeks (Aug-Nov 2011, including the Christmas build-up),
forecast them 4 weeks at a time while retraining only on earlier data, and
compared with what really sold. 522 products × 16 weeks.

| Method | WAPE (lower is better) | Bias |
|---|---|---|
| Same week last year | 1.042 | +0.417 |
| Average of the last 4 weeks (common shop rule) | 0.649 | -0.059 |
| **Restock store model (p50)** | **0.575** | -0.160 |
| Restock general model, no calendar (p50), used for uploads | 0.573 | -0.321 |

The general model is as accurate overall, but it forecasts too low in the
Christmas build-up because it can't know about seasons. At its Balanced level
it serves about the same share of demand as "1.3× last 4 weeks" (73%) with
about 20% less leftover stock.

* Forecasts are **11% closer to real sales** than the last-4-weeks rule.
* **Business view:** to serve the same share of customers as the Balanced
  level (79% of demand served from stock), the simple rule needs a 1.56×
  safety multiplier and leaves **18% more leftover stock**. The Safe level
  gives the same 18% saving at 89% of demand served.
* **The range is honest:** real sales stayed at or below the p90 "busy week"
  number in 91% of weeks (target 90%).

Wholesale demand is lumpy (one big order can triple a week), so a WAPE of
0.58 is still a large error per product-week. The value is in being
*consistently* better than the rule of thumb and in giving a range.
Full numbers: `reports/metrics.json`.

## The web app

A single page made for non-technical users (design notes in `DESIGN.md`):

1. **Add your sales:** try the demo shop (its 30 best sellers) or upload a CSV
   with `date, product, quantity`. Column names are guessed (`Order Date`,
   `Item`, `Qty` all work). An example file can be downloaded in the app.
2. **Choose how careful to be:** Lean, Balanced or Safe.
3. **Get your order list:** totals, a chart per product (past sales, forecast
   and a busy-week box), an order card with a plain-language reason, and a
   downloadable order list.

The demo shop pretends "today" is 6 Nov 2011. Its forecasts come from the
backtest (a model that had only seen sales up to that day), so the chart also
shows what really sold afterwards.

![Forecast and order card](docs/screenshots/forecast_desktop.jpg)

An animated preview in the hero shows the whole idea in 8 seconds. It
respects the "reduce motion" setting. Technical detail stays in an optional
"How it works" section.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/train.py        # downloads the data (45 MB), backtests, saves models/forecaster.joblib (~2 min)
python scripts/make_sample.py  # the example CSV used in the app
streamlit run app/streamlit_app.py
pytest -q
python scripts/make_figures.py # charts for the report
python scripts/build_report.py # docs/Restock_Report.pdf
```

The trained model, the small processed weekly tables and the example CSV
are committed, so the app runs on Streamlit Community Cloud without training.

## Project layout

```
app/streamlit_app.py     the web app (main file for Streamlit Cloud)
app/ui.py                styles, icons and the hero animation
src/demandcast/          data cleaning, features, models, metrics, forecasting
scripts/train.py         backtest + final training
scripts/make_sample.py   example upload file
scripts/make_figures.py  report charts (reports/figures/)
scripts/build_report.py  the PDF report (docs/Restock_Report.pdf)
reports/metrics.json     backtest results
tests/                   unit tests and a model smoke test
```

## Limits

* One store, one country (UK), 2009-2011. Seasons and buying habits differ for
  other shops; that's why uploads use the general model.
* Very slow-moving products (sold in fewer than 85% of weeks) aren't covered.
* It doesn't know about promotions, price changes, stock-outs in the history
  or supplier lead times. These would be the next features for a real product.

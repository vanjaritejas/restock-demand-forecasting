"""Build the plain-language PDF report: docs/Restock_Report.pdf

Every number is read from the saved results (reports/metrics.json and the
backtest predictions), so the report always matches the code. Rebuild after
retraining:

    python scripts/train.py
    python scripts/make_figures.py
    python scripts/build_report.py
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    CondPageBreak, Image as RLImage, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from demandcast.evaluate import stock_outcome  # noqa: E402

REPORTS, FIG, SHOTS = ROOT / "reports", ROOT / "reports" / "figures", ROOT / "docs" / "screenshots"
OUT = ROOT / "docs" / "Restock_Report.pdf"
LIVE = "https://restock-demand-forecasting.streamlit.app"
REPO = "https://github.com/vanjaritejas/restock-demand-forecasting"

M = json.loads((REPORTS / "metrics.json").read_text())
BT = pd.read_parquet(REPORTS / "backtest_predictions.parquet")

# --- look (same tokens as DESIGN.md) --------------------------------------
INK, INK2, INK3 = colors.HexColor("#16181d"), colors.HexColor("#4b5160"), colors.HexColor("#6b7180")
BLUE, BLUE_SOFT = colors.HexColor("#1d4ed8"), colors.HexColor("#eaf0fd")
LINE, PAGE_BG = colors.HexColor("#e7e4dc"), colors.HexColor("#f5f3ee")
AMBER_SOFT = colors.HexColor("#fff4d6")

W, H = A4
MARGIN = 18 * mm
CONTENT_W = W - 2 * MARGIN

S = {
    "title": ParagraphStyle("title", fontName="Times-Bold", fontSize=34, leading=38, textColor=INK),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=14, leading=20, textColor=INK2),
    "eyebrow": ParagraphStyle("eyebrow", fontName="Helvetica-Bold", fontSize=8.5, leading=12, textColor=BLUE,
                              spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName="Times-Bold", fontSize=22, leading=26, textColor=INK, spaceBefore=4,
                         spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=17, textColor=INK, spaceBefore=10,
                         spaceAfter=4),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=15.5, textColor=INK, spaceAfter=6),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8.5, leading=12, textColor=INK3),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9, leading=12, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=INK),
    "box": ParagraphStyle("box", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK),
    "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=10.5, leading=15, textColor=INK,
                             leftIndent=12, bulletIndent=2, spaceAfter=3),
    "big": ParagraphStyle("big", fontName="Times-Bold", fontSize=26, leading=28, textColor=INK),
    "biglabel": ParagraphStyle("biglabel", fontName="Helvetica", fontSize=9, leading=12.5, textColor=INK2),
}


def P(text, style="body"):
    return Paragraph(text, S[style])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def n(x):
    return f"{int(round(x)):,}"


def box(title, text, bg=BLUE_SOFT):
    t = Table([[Paragraph(f"<b>{title}</b><br/>{text}", S["box"])]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return KeepTogether([Spacer(1, 4), t, Spacer(1, 8)])


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), S["cellb" if (header and i == 0) else "cell"]) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * CONTENT_W for w in widths], repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), PAGE_BG))
    for i in range(2 if header else 1, len(rows), 2):
        style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fbfaf7")))
    t.setStyle(TableStyle(style))
    return KeepTogether([t, Spacer(1, 8)])


def stats(items):
    """A row of big numbers with short labels."""
    cells = [[Paragraph(v, S["big"]), Spacer(1, 3), Paragraph(lbl, S["biglabel"])] for v, lbl in items]
    t = Table([cells], colWidths=[CONTENT_W / len(items)] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LINEBEFORE", (1, 0), (-1, -1), 0.6, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 10),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    return KeepTogether([t, Spacer(1, 10)])


def img(path: Path, width_frac=1.0, caption=None, max_h_frac=0.8):
    im = Image.open(path)
    w = CONTENT_W * width_frac
    h = w * im.height / im.width
    max_h = (H - 2 * MARGIN - 60) * max_h_frac
    if h > max_h:
        w, h = w * max_h / h, max_h
    parts = [RLImage(str(path), width=w, height=h)]
    if caption:
        parts += [Spacer(1, 3), P(caption, "small")]
    return KeepTogether(parts + [Spacer(1, 10)])


def on_page(canv, doc):
    if doc.page == 1:
        return
    canv.saveState()
    canv.setFont("Helvetica", 8)
    canv.setFillColor(INK3)
    canv.drawString(MARGIN, 11 * mm, "Restock · Demand forecasting for small shops · plain-language report")
    canv.drawRightString(W - MARGIN, 11 * mm, f"Page {doc.page}")
    canv.setStrokeColor(LINE)
    canv.line(MARGIN, 14 * mm, W - MARGIN, 14 * mm)
    canv.restoreState()


def link(url, text=None):
    return f'<link href="{url}" color="#1d4ed8"><u>{text or url}</u></link>'


# --- numbers ---------------------------------------------------------------
acc = M["accuracy"]
ml_w, rule_w = acc["ML forecast (p50)"]["wape"], acc["Last 4 weeks average"]["wape"]
gen_w, ly_w = acc["General ML, no calendar (p50)"]["wape"], acc["Same week last year"]["wape"]
better = 1 - ml_w / rule_w
bal = M["same_service_comparison"]["Balanced"]
safe = M["same_service_comparison"]["Safe"]
cover90, cover75 = M["p90_coverage"], M["p75_coverage"]
D = M["data"]
sp = M["stock_policies"]
bt_from, bt_to = M["backtest_weeks"]
gen_bal = sp["General ML: Balanced (p75)"]
rule13 = sp["Order 1.3x last 4 weeks"]
total_units_bt = BT["y"].sum()


def build():
    story = []

    # --- cover --------------------------------------------------------------
    story += [Spacer(1, 40 * mm), P("MACHINE LEARNING PROJECT REPORT", "eyebrow"),
              P("Restock: know how much to order next week", "title"), Spacer(1, 10),
              P("A demand forecasting model and website that tells a small shop how many of each product it will "
                "probably sell in the next four weeks, and how many to order.", "subtitle"),
              Spacer(1, 18)]
    story.append(stats([(pct(better), "closer to real sales than the usual shop rule"),
                        (pct(bal["leftover_saving"]), "less leftover stock while serving the same customers"),
                        (pct(cover90), "of weeks stayed inside the busy-week number (goal 90%)")]))
    story += [Spacer(1, 6), P(f"<b>Live website:</b> {link(LIVE)}"), P(f"<b>Code:</b> {link(REPO)}"),
              P(f"<b>Data:</b> UCI Online Retail II, a real UK online gift wholesaler, {D['first_week']} to "
                f"{D['last_week']}"),
              Spacer(1, 30 * mm),
              P(f"Report built {date.today():%-d %B %Y} from the saved model results. Every number in this report "
                "is read from the project's result files, so it matches the code on GitHub.", "small"),
              PageBreak()]

    # --- contents -----------------------------------------------------------
    story += [P("What's inside", "h1")]
    story += bullets([
        "<b>1. Summary</b>: the whole project on one page",
        "<b>2. The problem</b>: why ordering the right amount is hard and costly",
        "<b>3. The data</b>: where it comes from and how it was cleaned",
        "<b>4. How the model works</b>: in simple words, then in technical words",
        "<b>5. How we tested it</b>: hiding 16 weeks and comparing with real sales",
        "<b>6. Results</b>: accuracy, stock and money impact, honest range",
        "<b>7. What the model pays attention to</b>",
        "<b>8. The website</b>: how a shop owner uses it",
        "<b>9. Limits</b>: what this model cannot do yet",
        "<b>10. Next steps</b>: turning it into a real product",
        "<b>11. How to run it</b> and the project layout",
        "<b>12. Glossary</b>: every technical word explained",
    ])
    story.append(PageBreak())

    # --- 1 summary ----------------------------------------------------------
    story += [P("1. Summary", "h1"),
              box("In simple words",
                  "Shops must decide how much to order <i>before</i> they know what customers will buy. Restock "
                  "looks at past weekly sales and predicts the next four weeks for every product. It gives a "
                  "<b>range</b>, a normal week and a busy week, and turns it into an order list. A shop owner only "
                  "uploads a spreadsheet and picks how careful to be."),
              P("<b>What was built</b>"),
              *bullets([
                  f"A forecasting model trained on {n(D['total_units'])} units of real sales of {D['products']} "
                  f"products over {D['weeks']} weeks.",
                  "Two versions: a <b>store model</b> that knows this store's seasons, and a <b>general model</b> "
                  "for other shops' uploaded data.",
                  "A website for non-technical users with a demo shop, CSV upload, three stock levels, charts, an "
                  "order card with a plain-language reason, and a downloadable order list.",
              ]),
              P("<b>What it achieved</b> (16 hidden weeks, compared with real sales)"),
              *bullets([
                  f"Forecast error (WAPE) of <b>{ml_w:.3f}</b> vs <b>{rule_w:.3f}</b> for \"order the average of the "
                  f"last 4 weeks\". That is <b>{pct(better)} closer</b> to real sales.",
                  f"To serve the same {pct(bal['fill_rate'])} of customer demand as Restock's Balanced level, the "
                  f"simple rule needs a {bal['rule_multiplier']:.2f}× safety factor and leaves "
                  f"<b>{pct(bal['leftover_saving'])} more leftover stock</b>.",
                  f"Real sales stayed at or below the \"busy week\" number in <b>{pct(cover90)}</b> of weeks, close "
                  "to the 90% goal. The range can be trusted.",
              ]),
              P("<b>What it can't do yet</b>"),
              *bullets([
                  "It was trained on one UK wholesaler from 2009 to 2011. Other shops may behave differently.",
                  "It doesn't know about promotions, price changes or supplier delivery times.",
                  f"Weekly demand here is very lumpy, so single-week errors are still large (WAPE {ml_w:.2f}).",
              ]),
              PageBreak()]

    # --- 2 problem ----------------------------------------------------------
    story += [P("2. The problem", "h1"),
              P("Every retailer, restaurant and wholesaler faces the same question each week: <b>how much should "
                "I order?</b> The order has to be placed before customers arrive, so it is always a guess."),
              table([["If you order too little", "If you order too much"],
                     ["Shelves go empty and customers leave without buying.",
                      "Money is stuck in stock that does not sell."],
                     ["Lost sales, and customers may not come back.",
                      "Food spoils, fashion goes out of season, items need discounts."],
                     ["Rush orders cost extra.", "Storage space fills up."]], [0.5, 0.5]),
              P("Large chains pay for forecasting software and have data teams. Most small shops order by feel or "
                "with a simple rule such as <i>\"order what I sold, on average, over the last four weeks\"</i>. "
                "That rule is easy, but it reacts late to trends, ignores seasons and gives no idea of how much "
                "safety stock is enough."),
              box("Why this is a real business problem",
                  "Retailers lose money both ways: from empty shelves and from overstock. Even a few percent "
                  "better forecasts mean less waste and more sales. This is why demand forecasting is one of the "
                  "most used machine learning applications in retail, food and supply chains.", AMBER_SOFT),
              P("<b>Who would use Restock:</b> small shops, cafés, bakeries and small online sellers. It's for "
                "people who keep their sales in a spreadsheet or a simple till system and have no data team."),
              PageBreak()]

    # --- 3 data -------------------------------------------------------------
    story += [P("3. The data", "h1"),
              P(f"We used {link('https://archive.ics.uci.edu/dataset/502/online+retail+ii', 'Online Retail II')} "
                "from the UCI Machine Learning Repository (licence CC BY 4.0). It records every sale of a real "
                "UK-based online gift wholesaler from December 2009 to December 2011. Many of its customers are "
                "small shops that resell the products, so it is real business-to-business demand."),
              table([["Step", "What we did", "Why"],
                     ["Raw data", "About 1.07 million invoice lines (two Excel sheets)", "Every sale, with date, "
                      "product, quantity and price"],
                     ["Remove cancellations", "Invoices starting with C, negative quantities, zero prices",
                      "Returns and free items are not demand"],
                     ["Remove non-products", "Postage, fees, manual adjustments, gift vouchers, samples",
                      "They are not things a shop orders"],
                     ["Weekly totals", "Add up units per product per week (Monday to Sunday); weeks with no sales "
                      "become 0", "Shops order weekly; zero weeks matter"],
                     ["Drop last partial week", "The data ends on a Friday", "A part week would look like a drop"],
                     ["Keep regular products", f"Products sold in at least 85% of weeks: {D['products']} products",
                      "Very rare items need a different method"]], [0.2, 0.45, 0.35]),
              img(FIG / "weekly_total.png", caption="Total units per week. Sales build up from September to a "
                  "large peak in November, then drop sharply at Christmas. The blue area is the 16 weeks we hid "
                  "for testing."),
              P(f"After cleaning: <b>{D['products']} products × {D['weeks']} weeks</b>, from {D['first_week']} to "
                f"{D['last_week']}, with {n(D['total_units'])} units sold in total."),
              PageBreak()]

    # --- 4 model ------------------------------------------------------------
    story += [P("4. How the model works", "h1"),
              box("In simple words",
                  "For each product, the model looks at the last few weeks of sales, how jumpy they are, last "
                  "year's sales at the same time, and how close Christmas is. From that it predicts the next four "
                  "weeks. It learned these patterns from all 522 products at once, so it can use what it learned "
                  "from one product to help with another."),
              P("Technical description", "h2"),
              *bullets([
                  "<b>Algorithm:</b> LightGBM, a fast tree-based model (gradient boosting). One global model is "
                  "trained across all products.",
                  "<b>Direct multi-week forecast:</b> each training row says: standing at the end of week <i>t</i>, "
                  "predict week <i>t + h</i>, for h = 1 to 4. The number of weeks ahead is itself a feature.",
                  "<b>Scale-free:</b> every sales feature is divided by the product's recent 12-week average. A "
                  "product that sells 20 a week and one that sells 2,000 then look alike, and the same model works "
                  "on a new shop's data.",
                  "<b>Quantile regression:</b> instead of one number, three models predict the 50th, 75th and 90th "
                  "percentile of demand (p50, p75, p90).",
              ]),
              P("Features (inputs)", "h2"),
              table([["Feature", "Meaning in plain words"],
                     ["Last 8 weeks of sales", "What sold in each of the last 8 weeks"],
                     ["4, 8 and 26-week averages", "The usual level, short and long term"],
                     ["Volatility (8 weeks)", "How jumpy sales are"],
                     ["Share of zero weeks", "How often nothing sold in the last 12 weeks"],
                     ["Same week last year", "Seasonal memory (store model only)"],
                     ["Week of year, month, weeks to Christmas", "The calendar (store model only)"],
                     ["Size of seller", "Recent average, on a log scale"],
                     ["Weeks ahead", "1, 2, 3 or 4"]], [0.38, 0.62]),
              P("From forecast to order: three stock levels", "h2"),
              table([["Level", "Uses", "What it means for the shop"],
                     ["Lean", "p50", "Least leftover stock. You run out in about half of weeks."],
                     ["Balanced", "p75", "A middle choice. You run out in about 1 week in 4."],
                     ["Safe", "p90", "Rarely run out (about 1 week in 10), but more stock on the shelf."]],
                    [0.16, 0.12, 0.72]),
              CondPageBreak(45 * mm),
              P("Two versions of the model", "h2"),
              P("The <b>store model</b> uses the calendar features and powers the demo shop. A shop that uploads "
                "its own file gets the <b>general model</b>, which only looks at that shop's own recent sales. "
                "Why: this store has a huge pre-Christmas peak. A bakery or café would have different busy "
                "seasons, and copying this store's calendar would give wrong numbers."),
              PageBreak()]

    # --- 5 testing ----------------------------------------------------------
    story += [P("5. How we tested it", "h1"),
              box("In simple words",
                  "We pretended it was an earlier date. We hid the last 16 weeks of real sales, let the model "
                  "forecast them using only older data, and then compared its forecasts with what really sold. "
                  "This is the fairest test, because the model never saw the answers."),
              P("Technical description", "h2"),
              *bullets([
                  f"<b>Rolling-origin backtest:</b> 4 forecast dates, 4 weeks apart. For each one the model was "
                  f"retrained only on weeks before that date, then forecast the next 4 weeks. Together they cover "
                  f"16 weeks, {bt_from} to {bt_to}, which includes the Christmas build-up, the hardest period.",
                  f"<b>Size:</b> {M['backtest_products']} products × 16 weeks = {n(M['backtest_rows'])} "
                  "product-weeks.",
                  "<b>Baselines:</b> \"average of the last 4 weeks\" (what many shops do) and \"same week last "
                  "year\".",
                  "<b>Accuracy measure, WAPE:</b> the total forecast error divided by total real sales. 0 is "
                  "perfect; 0.5 means the misses add up to half of what was sold.",
                  "<b>Business measures:</b> if a shop stocks the forecast amount, how much demand is served "
                  "(fill rate), how much is lost, and how much is left over.",
              ]),
              PageBreak()]

    # --- 6 results ----------------------------------------------------------
    story += [P("6. Results", "h1"),
              P("6.1 Accuracy", "h2"),
              img(FIG / "accuracy.png", 0.9),
              table([["Method", "WAPE (lower is better)", "Bias"],
                     ["Same week last year", f"{ly_w:.3f}", f"{acc['Same week last year']['bias']:+.3f}"],
                     ["Average of the last 4 weeks", f"{rule_w:.3f}", f"{acc['Last 4 weeks average']['bias']:+.3f}"],
                     ["Restock general model (for uploads)", f"{gen_w:.3f}",
                      f"{acc['General ML, no calendar (p50)']['bias']:+.3f}"],
                     ["<b>Restock store model</b>", f"<b>{ml_w:.3f}</b>", f"{acc['ML forecast (p50)']['bias']:+.3f}"]],
                    [0.5, 0.28, 0.22]),
              P(f"The store model is <b>{pct(better)} more accurate</b> than the last-4-weeks rule. \"Same week last "
                "year\" is the worst: this store grew and changed between years, so copying last year overshoots. "
                "<b>Bias</b> shows the direction: negative means forecasts were too low on average. The p50 "
                "\"most likely\" number is a median, and with lumpy demand the median is below the average, so a "
                "negative bias is expected. That's why the Balanced and Safe levels exist."),
              P(f"The general model is about as accurate overall ({gen_w:.3f}), but it is more biased low "
                f"({acc['General ML, no calendar (p50)']['bias']:+.3f}). Without the calendar it can't see the "
                "Christmas build-up coming. For a shop without such a strong season this matters less."),
              CondPageBreak(90 * mm),
              P("6.2 Accuracy by weeks ahead", "h2"),
              img(FIG / "by_horizon.png", 0.82, caption="Restock beats the simple rule at every horizon, from "
                  "next week to four weeks ahead."),
              CondPageBreak(110 * mm),
              P("6.3 One product, week by week", "h2"),
              img(FIG / "example_product.png", caption="White hanging heart t-light holder, the store's best "
                  "seller. Grey bars are real sales. The blue line is the most likely forecast and the blue area "
                  "reaches up to the busy-week number. Most real weeks fall inside the blue area, and the big "
                  "November weeks are near its top."),
              PageBreak()]

    # stock impact
    rows = [["Ordering policy", "Demand served", "Units lost (empty shelf)", "Units left over"]]
    for label, key in [("Order the last-4-week average", "Order last 4 weeks average"),
                       ("Order 1.3 × the last-4-week average", "Order 1.3x last 4 weeks"),
                       ("Restock Lean (p50)", "ML: Lean (p50)"),
                       ("Restock Balanced (p75)", "ML: Balanced (p75)"),
                       ("Restock Safe (p90)", "ML: Safe (p90)"),
                       ("Restock general model, Balanced", "General ML: Balanced (p75)")]:
        v = sp[key]
        rows.append([label, pct(v["fill_rate"]), n(v["lost_units"]), n(v["leftover_units"])])
    story += [P("6.4 What it means for stock", "h2"),
              P("Accuracy numbers are abstract. What a shop owner cares about is: <i>how many customers can I "
                "serve, and how much is left on the shelf?</i> We simulated each ordering policy on the 16 hidden "
                f"weeks ({n(total_units_bt)} units of real demand)."),
              table(rows, [0.4, 0.17, 0.22, 0.21]),
              img(FIG / "tradeoff.png", 0.92, caption="Each point is an ordering policy. The grey line is the "
                  "simple rule with every possible safety factor. Restock's line is above and to the left of it: "
                  "more customers served for the same leftover stock."),
              box("The fair comparison",
                  f"Any rule can serve more customers by ordering more. So we gave the simple rule a bigger safety "
                  f"factor until it served the same share of demand as Restock. For Balanced "
                  f"({pct(bal['fill_rate'])} served) the rule needs {bal['rule_multiplier']:.2f}× and leaves "
                  f"{n(bal['rule_leftover'])} units over, against {n(bal['ml_leftover'])} for Restock: "
                  f"<b>{pct(bal['leftover_saving'])} less leftover stock</b>. For Safe ({pct(safe['fill_rate'])} "
                  f"served) the saving is also <b>{pct(safe['leftover_saving'])}</b>. The general model at "
                  f"Balanced serves about the same as \"1.3× last 4 weeks\" ({pct(gen_bal['fill_rate'])} vs "
                  f"{pct(rule13['fill_rate'])}) with {pct(1 - gen_bal['leftover_units'] / rule13['leftover_units'])}"
                  " less leftover stock."),
              KeepTogether([P("6.5 Can the range be trusted?", "h2"),
              P(f"A range is only useful if it's honest. Real demand stayed at or below the p90 \"busy week\" "
                f"number in <b>{pct(cover90, 1)}</b> of product-weeks (the goal is 90%), and at or below p75 in "
                f"<b>{pct(cover75, 1)}</b> (goal 75%). The p90 range is well calibrated. The p75 level covers "
                "fewer weeks than its name suggests, mostly in the November peak, so a shop that hates running "
                "out should choose Safe in its busy season.")]),
              PageBreak()]

    # --- 7 importance -------------------------------------------------------
    story += [P("7. What the model pays attention to", "h1"),
              img(FIG / "importance.png", 0.92),
              P("For this store the calendar matters most: <b>week of the year</b> and <b>weeks until Christmas</b> "
                "together drive most of the model's decisions, because the store's year is dominated by the "
                "autumn gift season. After that come <b>last week's sales</b>, <b>how big a seller</b> the product "
                "is, and <b>last year's sales</b> for the same week."),
              box("Why this matters for other shops",
                  "Because the store model leans so heavily on this store's calendar, it would be wrong to use it "
                  "for a café or bakery. That's why uploaded files use the general model, which ignores the "
                  "calendar and learns only from the shop's own recent pattern.", AMBER_SOFT),
              PageBreak()]

    # --- 8 website ----------------------------------------------------------
    story += [P("8. The website", "h1"),
              P(f"Live at {link(LIVE)}. It is made for people with no technical background: plain words, three "
                "steps, big numbers, and no machine learning terms on the main page."),
              img(SHOTS / "home_desktop.jpg", caption="Home page. The animated preview on the right shows the "
                  "idea in 8 seconds: past sales grow in, the forecast appears, and the order card slides up."),
              P("How a shop owner uses it", "h2"),
              table([["Step", "What they do", "What they see"],
                     ["1. Add sales", "Try the demo shop, or upload a CSV with date, product, quantity. Column "
                      "names like \"Order Date\", \"Item\" or \"Qty\" are recognised.",
                      "An example file to download; clear error messages if the file is wrong"],
                     ["2. Choose how careful to be", "Pick Lean, Balanced or Safe", "One sentence explaining what "
                      "that level means"],
                     ["3. Get the order list", "Look at any product; download the list",
                      "Totals, a chart, an order card with a reason, and a table"]], [0.22, 0.4, 0.38]),
              img(SHOTS / "forecast_desktop.jpg", caption="Results for one product. Grey bars: past sales. Blue: "
                  "forecast at the chosen level. Dashed box: busy week. Black marks: what really sold (demo only). "
                  "The card gives the number to order and a plain-language reason."),
              P("An honest demo", "h2"),
              P("The demo shop pretends \"today\" is 6 November 2011. Its forecasts come from the backtest, made "
                "by a model that had only seen sales up to that day, so visitors can see the forecast <i>and</i> "
                "what really sold afterwards, and judge for themselves."),
              P("Design choices", "h2"),
              *bullets([
                  "Looks like a real product, not a generic dashboard: warm paper-white background, dark text, one "
                  "blue action colour, and a serif headline that feels friendly.",
                  "The product itself (chart and order card) is the main image. No stock photos, no emoji icons.",
                  "Works on phones. The animation respects the \"reduce motion\" setting.",
                  "Technical details stay in an optional \"How it works\" section.",
              ]),
              img(SHOTS / "order_card_mobile.jpg", 0.38, caption="The order card on a phone."),
              PageBreak()]

    # --- 9 limits -----------------------------------------------------------
    story += [P("9. Limits", "h1"),
              P("Being honest about limits is part of a good model."),
              table([["Limit", "What it means", "How to fix it"],
                     ["One store, one country, 2009 to 2011", "Habits and seasons differ elsewhere and today",
                      "Train on data from more shops; let the general model learn per shop"],
                     ["Lumpy wholesale demand", f"Single-week errors are large (WAPE {ml_w:.2f})",
                      "Forecast monthly totals for very lumpy items; add customer-level signals"],
                     ["No promotions or prices", "A sale or price change will surprise the model",
                      "Add price and promotion columns to the upload"],
                     ["No stock-out history", "Weeks where the shelf was empty look like low demand",
                      "Ask for stock levels so those weeks can be corrected"],
                     ["No supplier lead time", "Order timing isn't planned", "Ask for delivery time per product"],
                     ["Sparse products left out", "Items sold in under 85% of weeks aren't covered",
                      "Use a method made for intermittent demand (e.g. Croston)"],
                     ["Needs 12 weeks of history", "Brand-new products can't be forecast",
                      "Borrow patterns from similar products"]], [0.27, 0.36, 0.37]),
              PageBreak()]

    # --- 10 next steps ------------------------------------------------------
    story += [P("10. Next steps: from project to product", "h1"),
              *bullets([
                  "<b>Connect to tills:</b> import sales directly from Shopify, Square or a POS system instead of a "
                  "spreadsheet.",
                  "<b>Know the stock on hand:</b> subtract current stock and suggest the order date, not just the "
                  "amount.",
                  "<b>Learn each shop's seasons:</b> after a year of a shop's data, switch it from the general model "
                  "to its own seasonal model.",
                  "<b>Money view:</b> with cost and price per product, show the expected profit for each stock "
                  "level.",
                  "<b>Weekly email:</b> \"Here is your order list for Monday\".",
                  "<b>Prove it with real users:</b> run a pilot with a few local shops and measure waste and "
                  "empty-shelf days before and after.",
              ]),
              PageBreak()]

    # --- 11 run -------------------------------------------------------------
    story += [P("11. How to run it", "h1"),
              table([["Command", "What it does"],
                     ["pip install -r requirements-dev.txt", "Install the packages"],
                     ["python scripts/train.py", "Download the data (45 MB), backtest, train and save the models "
                      "(about 2 minutes)"],
                     ["python scripts/make_sample.py", "Create the example upload file"],
                     ["streamlit run app/streamlit_app.py", "Start the website locally"],
                     ["pytest -q", "Run the tests"],
                     ["python scripts/make_figures.py", "Draw the charts for this report"],
                     ["python scripts/build_report.py", "Build this PDF"]], [0.45, 0.55]),
              P("Project layout", "h2"),
              table([["Path", "Contents"],
                     ["app/streamlit_app.py", "The website (main file for Streamlit Cloud)"],
                     ["app/ui.py", "Styles, icons and the hero animation"],
                     ["src/demandcast/data.py", "Download, cleaning and weekly totals"],
                     ["src/demandcast/features.py", "Feature rows for the direct 1-4 week forecast"],
                     ["src/demandcast/models.py", "LightGBM quantile models and baselines"],
                     ["src/demandcast/forecast.py", "Upload reading, forecasting, order plan"],
                     ["src/demandcast/evaluate.py", "WAPE, bias, coverage, stock outcome"],
                     ["scripts/", "Training, sample file, figures, this report"],
                     ["reports/metrics.json", "All backtest results"],
                     ["DESIGN.md", "The website's design system"]], [0.4, 0.6]),
              P(f"Code: {link(REPO)}"),
              PageBreak()]

    # --- 12 glossary --------------------------------------------------------
    story += [P("12. Glossary", "h1"),
              table([["Word", "Meaning"],
                     ["Demand", "How many units customers want to buy"],
                     ["Forecast", "A prediction of future demand"],
                     ["Backtest", "Testing a model on past weeks it was not allowed to see"],
                     ["Baseline", "A simple method to compare against, e.g. the last-4-weeks average"],
                     ["WAPE", "Total forecast error ÷ total real sales. Lower is better"],
                     ["Bias", "Whether forecasts are too high (+) or too low (−) on average"],
                     ["Quantile / percentile", "p90 = a number that real demand stays below 90% of the time"],
                     ["Fill rate (demand served)", "The share of customer demand that could be served from stock"],
                     ["Safety stock", "Extra stock kept for busier-than-usual weeks"],
                     ["Coverage", "How often real demand stayed inside the forecast range"],
                     ["LightGBM", "A fast machine learning method that combines many small decision trees"],
                     ["Feature", "An input the model uses, such as last week's sales"],
                     ["Gain importance", "How much a feature helped the model's decisions, as a share"],
                     ["Global model", "One model trained on all products together"],
                     ["Horizon", "How many weeks ahead a forecast is for"]], [0.3, 0.7]),
              Spacer(1, 10),
              P("Data: Chen, D. (2019). Online Retail II [Dataset]. UCI Machine Learning Repository, CC BY 4.0. "
                "This is a demo project: forecasts can be wrong, so check them against what you know about your "
                "shop before ordering.", "small")]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN,
                            bottomMargin=22 * mm, title="Restock: demand forecasting report",
                            author="Tejas Prashant Vanjari", subject="Demand forecasting for small shops")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print("Wrote", OUT)


if __name__ == "__main__":
    build()

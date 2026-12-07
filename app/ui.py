"""Shared look for Restock: CSS tokens (see DESIGN.md), icons, the hero animation, an HTML helper."""
from __future__ import annotations

import streamlit as st

CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Inter:wght@400;500;600&display=swap');
:root {
  --ink:#16181d; --ink-2:#4b5160; --ink-3:#6b7180; --page:#fbfaf7; --surface:#ffffff; --line:#e7e4dc;
  --primary:#1d4ed8; --primary-dark:#1a3fae; --primary-soft:#eaf0fd;
  --up:#0f7a3d; --up-bg:#e8f5ee; --down:#b42318; --down-bg:#fdeceb; --steady:#4b5160; --steady-bg:#f0eee8;
  --shadow:0 1px 2px rgba(22,24,29,.06), 0 10px 28px rgba(22,24,29,.07);
}
html, body, .stApp, .stMarkdown, button, input, select, textarea, label { font-family:'Inter', system-ui, -apple-system, sans-serif; }
.stApp { background:var(--page); }
.block-container { max-width:1120px; padding-top:3.5rem; padding-bottom:2rem; }
header[data-testid="stHeader"] { background:transparent; }
.rs h1, .rs h2, .rs h3 { font-family:'Fraunces', Georgia, serif; font-weight:600; color:var(--ink); letter-spacing:-0.015em; margin:0; padding:0 !important; }
.rs [data-testid="stHeaderActionElements"], .rs .anchor-link { display:none !important; }
.rs p { margin-bottom:0; }
.num { font-variant-numeric:tabular-nums; }

/* top bar */
.rs-nav { display:flex; justify-content:space-between; align-items:center; margin-bottom:56px; }
.rs-logo { display:flex; align-items:center; gap:10px; font-weight:600; font-size:18px; color:var(--ink); }
.rs-logo .mark { width:30px; height:30px; border-radius:8px; background:var(--primary); display:flex; align-items:center; justify-content:center; }
.rs-nav-links { display:flex; gap:24px; font-size:15px; }
.rs-nav-links a { color:var(--ink-2) !important; text-decoration:none !important; }
.rs-nav-links a:hover { color:var(--primary) !important; }

/* hero */
.rs-eyebrow { font-size:12px; font-weight:600; letter-spacing:.08em; text-transform:uppercase; color:var(--primary); margin-bottom:16px; }
.rs-hero h1 { font-size:50px; line-height:1.05; max-width:14ch; }
.rs-lead { font-size:18px; line-height:1.55; color:var(--ink-2); margin:20px 0 28px !important; max-width:46ch; }
.rs-cta { display:flex; gap:12px; flex-wrap:wrap; }
.rs-btn { display:inline-flex; align-items:center; gap:8px; height:48px; padding:0 22px; border-radius:999px;
  font-weight:600; font-size:16px; text-decoration:none !important; transition:background .2s ease-out, border-color .2s; }
.rs-btn.primary { background:var(--primary); color:#fff !important; }
.rs-btn.primary:hover { background:var(--primary-dark); }
.rs-btn.secondary { background:var(--surface); color:var(--ink) !important; border:1px solid var(--line); }
.rs-btn.secondary:hover { border-color:var(--ink-3); }
.rs-btn:focus-visible { outline:3px solid #1d4ed855; outline-offset:2px; }
.rs-trust { display:flex; flex-wrap:wrap; gap:8px 22px; margin-top:28px; color:var(--ink-2); font-size:14px; }
.rs-trust span { display:inline-flex; align-items:center; gap:7px; }
.rs-trust svg { color:var(--primary); flex:none; }

/* hero animation: past sales -> forecast -> order card */
.rs-demo { position:relative; background:var(--surface); border:1px solid var(--line); border-radius:20px; box-shadow:var(--shadow);
  padding:22px 22px 18px; height:410px; overflow:hidden; }
.rs-demo-top { display:flex; justify-content:space-between; align-items:baseline; }
.rs-demo-top .t { font-weight:600; font-size:15px; color:var(--ink); }
.rs-demo-top .s { font-size:13px; color:var(--ink-3); }
.rs-legend { display:flex; gap:16px; font-size:12px; color:var(--ink-3); margin:8px 0 6px; }
.rs-legend i { display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; vertical-align:-1px; }
.rs-chart { display:flex; align-items:flex-end; gap:7px; height:190px; padding-top:10px; border-bottom:1px solid var(--line); position:relative; }
.rs-chart .b { flex:1; border-radius:5px 5px 0 0; transform-origin:bottom; transform:scaleY(0); }
.rs-chart .past { background:#cfcbc1; animation:grow 8s infinite; }
.rs-chart .fc { background:var(--primary); animation:growfc 8s infinite; position:relative; }
.rs-chart .fc::before { content:""; position:absolute; left:0; right:0; bottom:100%; height:var(--busy); background:var(--primary-soft);
  border-radius:5px 5px 0 0; border:1px dashed #9db5f0; border-bottom:none; }
.rs-today { position:absolute; top:0; bottom:0; width:0; border-left:1.5px dashed var(--ink-3); opacity:0; animation:today 8s infinite; }
.rs-today span { position:absolute; top:-2px; left:6px; font-size:11px; color:var(--ink-3); white-space:nowrap; }
@keyframes grow { 0%{transform:scaleY(0); opacity:1} 18%,92%{transform:scaleY(1); opacity:1} 100%{transform:scaleY(1); opacity:0} }
@keyframes growfc { 0%,26%{transform:scaleY(0); opacity:1} 42%,92%{transform:scaleY(1); opacity:1} 100%{transform:scaleY(1); opacity:0} }
@keyframes today { 0%,20%{opacity:0} 26%,92%{opacity:1} 100%{opacity:0} }
.rs-order { position:absolute; left:22px; right:22px; bottom:18px; background:var(--surface); border:1px solid var(--line); border-radius:14px;
  padding:14px 16px; display:flex; justify-content:space-between; align-items:center; box-shadow:var(--shadow);
  opacity:0; transform:translateY(24px); animation:card 8s infinite; }
@keyframes card { 0%,48%{opacity:0; transform:translateY(24px)} 56%,92%{opacity:1; transform:none} 100%{opacity:0} }
.rs-order .l { font-size:13px; color:var(--ink-3); }
.rs-order .p { font-size:15px; font-weight:600; color:var(--ink); margin-top:2px; }
.rs-order .n { font-size:30px; font-weight:600; color:var(--ink); text-align:right; line-height:1; }
.rs-order .u { font-size:12px; color:var(--ink-3); text-align:right; margin-top:4px; }
@property --cnt { syntax:'\3C integer\3E'; initial-value:0; inherits:false; }
.rs-count { --cnt:0; counter-reset:c var(--cnt); animation:count 8s infinite; }
.rs-count::after { content:counter(c); }
@keyframes count { 0%,50%{--cnt:0} 66%,100%{--cnt:340} }
@media (prefers-reduced-motion: reduce) {
  .rs-chart .b, .rs-today, .rs-order, .rs-count { animation:none !important; }
  .rs-chart .b { transform:none; } .rs-today { opacity:1; } .rs-order { opacity:1; transform:none; }
  .rs-count { --cnt:340; }
}

/* steps row */
.rs-steps { display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:32px; margin:72px 0 8px; padding-top:32px; border-top:1px solid var(--line); }
.rs-step { display:flex; gap:14px; align-items:flex-start; }
.rs-num { flex:none; width:34px; height:34px; border-radius:50%; border:1.5px solid var(--primary); color:var(--primary);
  display:flex; align-items:center; justify-content:center; font-weight:600; font-size:15px; }
.rs-step h3 { font-family:'Inter',sans-serif !important; font-size:17px; font-weight:600 !important; letter-spacing:0 !important; margin-bottom:4px !important; }
.rs-step p { font-size:15px; color:var(--ink-2); line-height:1.5; }

/* sections */
.rs-section { margin-top:72px; scroll-margin-top:24px; }
.rs-section h2 { font-size:30px; line-height:1.15; }
.rs-section .sub { font-size:17px; color:var(--ink-2); margin:10px 0 24px !important; max-width:62ch; line-height:1.55; }
.rs-label { font-size:15px; font-weight:600; color:var(--ink); margin:4px 0 8px; }
.rs-hint { font-size:14px; color:var(--ink-3); margin-top:6px !important; line-height:1.5; }
[class*="st-key-rscard"] { background:var(--surface); border:1px solid var(--line); border-radius:16px; padding:24px 24px 20px; }
[class*="st-key-rsorder"] { background:var(--surface); border:1px solid var(--line); border-radius:16px; padding:24px; box-shadow:var(--shadow); }
[class*="st-key-rspanel"] { background:var(--surface); border:1px solid var(--line); border-radius:16px; padding:20px 20px 8px; }
.stButton button, [data-testid="stDownloadButton"] button { border-radius:999px; height:48px; font-weight:600; font-size:16px; padding:0 22px; }
[data-testid="stBaseButton-segmented_control"], [data-testid="stBaseButton-segmented_controlActive"] { min-height:44px; font-size:15px; }
[data-testid="stFileUploaderDropzone"] { border-radius:12px; background:var(--page); }

/* summary tiles */
.rs-tiles { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); border:1px solid var(--line); border-radius:16px; background:var(--surface); margin:8px 0 20px; }
.rs-tile { padding:18px 20px; border-left:1px solid var(--line); }
.rs-tile:first-child { border-left:none; }
.rs-tile .v { font-size:28px; font-weight:600; color:var(--ink); font-variant-numeric:tabular-nums; }
.rs-tile .l { font-size:13px; color:var(--ink-2); line-height:1.4; margin-top:2px; }

/* order card */
.rs-oc-top { display:flex; justify-content:space-between; align-items:flex-start; gap:12px; }
.rs-oc-name { font-size:18px; font-weight:600; color:var(--ink); line-height:1.3; }
.rs-oc-code { font-size:13px; color:var(--ink-3); margin-top:2px; }
.rs-chip { display:inline-flex; align-items:center; gap:6px; padding:5px 11px; border-radius:999px; font-weight:600; font-size:13px; white-space:nowrap; }
.rs-chip.up { background:var(--up-bg); color:var(--up); } .rs-chip.down { background:var(--down-bg); color:var(--down); }
.rs-chip.steady { background:var(--steady-bg); color:var(--steady); } .rs-chip.new { background:var(--primary-soft); color:var(--primary); }
.rs-oc-big { font-size:44px; font-weight:600; color:var(--ink); margin:18px 0 0; line-height:1; font-variant-numeric:tabular-nums; }
.rs-oc-big small { font-size:16px; font-weight:500; color:var(--ink-2); margin-left:6px; }
.rs-oc-sub { font-size:15px; color:var(--ink-2); margin-top:8px !important; }
.rs-reason { font-size:15px; color:var(--ink); line-height:1.55; margin-top:16px !important; padding:13px 15px; background:#faf9f6; border-radius:12px; border:1px solid var(--line); }
.rs-weeks { margin-top:16px; }
.rs-wk { display:flex; justify-content:space-between; font-size:15px; padding:9px 0; border-top:1px solid var(--line); color:var(--ink); }
.rs-wk span:last-child { font-weight:600; font-variant-numeric:tabular-nums; }

/* how it works */
.rs-how { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:32px; }
.rs-how h3 { font-family:'Inter',sans-serif !important; font-size:17px; font-weight:600 !important; letter-spacing:0 !important; margin-bottom:6px !important; }
.rs-how p { font-size:15px; color:var(--ink-2); line-height:1.55; }
.rs-proof { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:0; border:1px solid var(--line); border-radius:16px; background:var(--surface); margin:32px 0 16px; }
.rs-proof div.c { padding:20px 22px; border-left:1px solid var(--line); }
.rs-proof div.c:first-child { border-left:none; }
.rs-proof .v { font-family:'Fraunces',Georgia,serif; font-size:34px; font-weight:600; color:var(--ink); }
.rs-proof .l { font-size:14px; color:var(--ink-2); line-height:1.45; margin-top:4px; }
.rs-note { font-size:13px; color:var(--ink-3); line-height:1.55; margin-top:10px !important; }
.rs-foot { margin-top:72px; padding-top:20px; border-top:1px solid var(--line); font-size:13px; color:var(--ink-3); line-height:1.6; }
.rs-foot a { color:var(--primary); }

@media (max-width: 1000px) { .rs-hero h1 { font-size:42px; } }
@media (max-width: 760px) {
  .block-container { padding-top:2rem; }
  .rs-nav { margin-bottom:32px; } .rs-nav-links { display:none; }
  .rs-hero h1 { font-size:34px; }
  .rs-lead { font-size:17px; }
  .rs-steps, .rs-how { grid-template-columns:1fr; gap:22px; margin-top:48px; }
  .rs-section { margin-top:48px; }
  .rs-section h2 { font-size:26px; }
  .rs-tiles { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .rs-tile:nth-child(3) { border-left:none; }
  .rs-tile:nth-child(n+3) { border-top:1px solid var(--line); }
  .rs-proof { grid-template-columns:1fr; }
  .rs-proof div.c { border-left:none; border-top:1px solid var(--line); }
  .rs-proof div.c:first-child { border-top:none; }
  .rs-demo { height:380px; } .rs-chart { height:160px; }
}
</style>
"""


def _svg(path: str, size: int = 18, stroke: str = "currentColor", width: float = 1.75) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{stroke}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>')


CHECK = _svg('<path d="M20 6 9 17l-5-5"/>', 18, width=2)
BOX = _svg('<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>', 18, "#fff", 2)
TREND = {
    "going up": _svg('<path d="M12 19V5M5 12l7-7 7 7"/>', 14, width=2.2),
    "going down": _svg('<path d="M12 5v14M19 12l-7 7-7-7"/>', 14, width=2.2),
    "steady": _svg('<path d="M5 12h14M13 6l6 6-6 6"/>', 14, width=2.2),
    "new demand": _svg('<path d="M12 5v14M5 12h14"/>', 14, width=2.2),
}
TREND_CLASS = {"going up": "up", "going down": "down", "steady": "steady", "new demand": "new"}


def show(markup: str) -> None:
    """Render trusted HTML (keeps inline SVG). Lines are trimmed so Markdown never makes a code block."""
    st.markdown("\n".join(ln.strip() for ln in markup.splitlines() if ln.strip()), unsafe_allow_html=True)


def inject() -> None:
    st.html(CSS)


def hero_demo() -> str:
    """Animated product preview: 10 weeks of past sales, then 4 forecast weeks, then the order card."""
    past = [52, 60, 48, 66, 58, 71, 64, 75, 69, 80]
    fc = [(78, 14), (84, 16), (88, 17), (90, 18)]  # (likely height %, extra busy-week height %)
    bars = []
    for i, h in enumerate(past):
        bars.append(f'<div class="b past" style="height:{h}%;animation-delay:{i * 0.05:.2f}s"></div>')
    bars.append('<div class="rs-today" style="left:71.4%"><span>Today</span></div>')
    for i, (h, busy) in enumerate(fc):
        bars.append(f'<div class="b fc" style="height:{h}%;--busy:{busy}px;'
                    f'animation-delay:{i * 0.08:.2f}s"></div>')
    return f"""
<div class="rs-demo" role="img" aria-label="Animated example: past weekly sales, a 4-week forecast, and a suggested order of 340 units">
  <div class="rs-demo-top"><div class="t">Heart tea-light holder</div><div class="s">Weekly sales</div></div>
  <div class="rs-legend"><span><i style="background:#cfcbc1"></i>Sold</span><span><i style="background:var(--primary)"></i>Forecast</span>
  <span><i style="background:var(--primary-soft);border:1px dashed #9db5f0"></i>Busy week</span></div>
  <div class="rs-chart">{''.join(bars)}</div>
  <div class="rs-order">
    <div><div class="l">Order for the next 4 weeks</div><div class="p">Balanced stock level</div></div>
    <div><div class="n"><span class="rs-count"></span></div><div class="u">units</div></div>
  </div>
</div>"""

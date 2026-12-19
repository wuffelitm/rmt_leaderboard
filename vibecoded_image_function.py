"""Render a medal-style table (index = name, 4 count columns) as a 2048x2048 PNG.

Usage:
    python render.py input.csv output.png [--n N] [--title "RMT Leaderboard"]

The CSV's first column is the name; the next four columns are the 1st-4th place
counts (their header text is ignored and replaced by medal symbols).
If --n is omitted, as many rows as fit in the image are used.
"""
import argparse
import html
import pandas as pd
from playwright.sync_api import sync_playwright

SIZE = 2048
PAD = 90
TITLE_H = 250
HEADER_H = 130
ROW_H = 93
FOOTER_H = 70
HEADERS = ["🥇", "🥈", "🥉", "🍫"]


def build_html(df, title, updated):
    rows = []
    for i, (name, *vals) in enumerate(df.itertuples(index=False), start=1):
        rank_cls = {1: "r1", 2: "r2", 3: "r3"}.get(i, "")
        cells = "".join(f'<td class="num">{int(v)}</td>' for v in vals)
        rows.append(
            f'<tr class="{rank_cls}"><td class="rank">{i}</td>'
            f'<td class="name">{html.escape(str(name))}</td>{cells}</tr>'
        )
    head = "".join(f'<th class="num">{h}</th>' for h in HEADERS)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; }}
html, body {{ width: {SIZE}px; height: {SIZE}px; }}
body {{
  background: radial-gradient(ellipse at 50% 15%, #2b66c4 0%, #245aa8 45%, #1b447f 100%);
  font-family: 'Noto Sans', 'DejaVu Sans', sans-serif;
  color: #fff; padding: {PAD}px; position: relative; overflow: hidden;
}}
h1 {{
  height: {TITLE_H}px; text-align: center; font-size: 190px; line-height: {TITLE_H}px;
  font-weight: 800; letter-spacing: 2px; white-space: nowrap;
  background: linear-gradient(180deg, #fff3b8 0%, #e2c066 40%, #9c7a2a 65%, #e9cf7c 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 6px 6px rgba(0,0,0,.45));
}}
table {{
  width: 100%; border-collapse: separate; border-spacing: 0 10px; margin-top: 0;
}}
th {{
  height: {HEADER_H}px; font-size: 92px; font-weight: 400; text-align: center;
  font-family: 'Noto Color Emoji', sans-serif; padding-bottom: 6px;
}}
td {{
  height: {ROW_H - 10}px; background: rgba(8, 25, 60, .38); font-size: 52px;
  font-weight: 600; padding: 0 28px;
}}
td:first-child {{ border-radius: 22px 0 0 22px; }}
td:last-child  {{ border-radius: 0 22px 22px 0; }}
td.rank {{ width: 130px; text-align: center; color: #e9cf7c; font-weight: 800; }}
td.name {{ text-align: left; }}
td.num, th.num {{ width: 230px; text-align: center; font-variant-numeric: tabular-nums; }}
tr.r1 td {{ background: rgba(226,192,102,.42); }}
tr.r2 td {{ background: rgba(200,210,226,.38); }}
tr.r3 td {{ background: rgba(196,132,78,.42); }}
footer {{
  position: absolute; left: 0; right: 0; bottom: 28px; text-align: center;
  font-size: 30px; color: rgba(255,255,255,.65); letter-spacing: 1px;
}}
</style></head><body>
<h1>{html.escape(title)}</h1>
<table>
<thead><tr><th></th><th></th>{head}</tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
<footer>Updated {html.escape(updated)}</footer>
</body></html>"""


def max_rows():
    # table = header row + n rows (each ROW_H incl. 10px spacing)
    avail = SIZE - 2 * PAD - TITLE_H - HEADER_H - FOOTER_H - 10
    return avail // ROW_H


def render(df, out_png, title="RMT Leaderboard", n=None, updated=None):
    # If the names are the DataFrame index (4 count columns only), make them a column
    if not isinstance(df.index, pd.RangeIndex):
        df = df.reset_index()
    if df.shape[1] < 5:
        raise ValueError(f"Expected a name column plus 4 count columns, got {df.shape[1]} columns")
    df = df.iloc[:, :5]
    n = min(n or max_rows(), max_rows())
    df = df.head(n)
    updated = updated or pd.Timestamp.now(tz="Europe/Helsinki").strftime("%Y-%m-%d")
    page_html = build_html(df, title, updated)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=1)
        page.set_content(page_html)
        page.evaluate("""() => {
            const h = document.querySelector('h1');
            let fs = 190;
            while (h.scrollWidth > h.clientWidth && fs > 40) {
                fs -= 4;
                h.style.fontSize = fs + 'px';
            }
        }""")
        page.wait_for_timeout(300)
        page.screenshot(path=out_png)
        browser.close()
    return len(df)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--title", default="RMT Leaderboard")
    a = ap.parse_args()
    data = pd.read_csv(a.csv)
    shown = render(data, a.out, a.title, a.n)
    print(f"Rendered {shown} rows to {a.out}")

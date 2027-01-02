#!/usr/bin/env python3
"""Regenerate ../freshness.json — the lightweight data-date manifest each
GoShare subpage reads (via ../freshness-badge.js) to show its data date
in small text at the top of the page, coloured when stale. The homepage
shows NO freshness labels (2027-01-02: keep the homepage visually clean;
labels live inside each subpage).

Run after updating any page, and push freshness.json together with that
page's own files:
    python3 scripts/update_freshness.py

Adding a new page: add one entry to PAGES below (page file -> frequency
+ how to read its data date), run this script, push freshness.json with
the page. See README-freshness.md for the full checklist.

Frequencies and stale thresholds (age in days, > yellow / > red) live in
THRESHOLDS and are copied into freshness.json so the badge script and
this script never drift apart. This script also re-injects the
freshness-badge.js <script> tag into any page whose rebuild dropped it,
so cron-regenerated pages keep their in-page label.
"""
import calendar
import json
import os
import re
import sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

def today():
    return datetime.now(ZoneInfo('Asia/Taipei')).date()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

THRESHOLDS = {           # freq: [yellow_after_days, red_after_days]
    "daily":   [2, 4],   # updated every calendar day
    "weekday": [3, 5],   # trading-day pages: Fri data is 3 days old on Mon
    "weekly":  [9, 16],  # weekly check / weekly data
    "monthly": [45, 75], # monthly period data already lags ~1 month
    "event":   None,     # activity page: show the event date, never stale
    "static":  None,     # no date shown (e.g. quiz)
    "annual":  [400, 550], # yearly guide (Michelin)
}

# page file -> (freq, source)
# source kinds:
#   ("updated", datafile)        "updated" field, read from the file head
#                                only, so multi-MB data files stay cheap
#   ("listdate", datafile)       max "date" in a JSON list (or .articles)
#   ("csvperiod", csvfile)       last row's YYYY Mmm period (PCE breadth)
#   ("htmlmax", htmlfile)        max YYYY-MM-DD embedded in the page
#   ("htmlre", htmlfile, regex)  first capture group in the page
#   ("manual", "YYYY-MM-DD")     fixed date, edited by hand when it moves
#   ("none",)                    no label
PAGES = {
    # 產品
    "etf-registration.html":    ("daily",   ("updated", "etf-registration-data.json")),
    "etf-prospectus.html":      ("daily",   ("updated", "etf-prospectus-data.json")),
    "insurer-etf-flow.html":    ("daily",   ("htmlmax", "insurer-etf-flow.html")),
    "ctbc-etf-voice.html":      ("daily",   ("updated", "ctbc-etf-voice-data.json")),
    "etf-news.html":            ("daily",   ("updated", "etf-news-data.json")),
    "etf-market-scale.html":    ("monthly", ("htmlre", "etf-market-scale.html",
                                              r"最新可取得日期：(20\d\d/\d\d/\d\d)")),
    "fund-performance-risk.html": ("monthly", ("htmlre", "fund-performance-risk.html",
                                              r"LAST='(20\d\d-\d\d-\d\d)")),
    "sitca-scale.html":         ("monthly", ("updated", "sitca-scale-data.json")),
    "sitca-discretionary.html": ("monthly", ("updated", "sitca-discretionary-data.json")),
    "sitca-orders.html":        ("monthly", ("updated", "sitca-orders-data.json")),
    "etf-foreign.html":         ("weekday", ("updated", "etf-foreign-data.json")),
    "tdcc-holders.html":        ("weekly",  ("updated", "tdcc-holders-data.json")),
    "etf-intelligence.html":    ("weekday", ("updated", "etf-intelligence-data.json")),
    "etf-lending.html":         ("weekday", ("updated", "etf-lending-data.json")),
    # 投資
    "pce-breadth.html":         ("monthly", ("csvperiod", "pce-breadth-data.csv")),
    "calendar.html":            ("weekly",  ("updated", "calendar-data.json")),
    "us-radar.html":            ("weekday", ("updated", "us-radar-data.json")),
    "fi-radar.html":            ("weekday", ("updated", "fi-radar-data.json")),
    "sitca-holdings.html":      ("weekly",  ("updated", "sitca-holdings-data.json")),
    "bond-market.html":         ("weekday", ("updated", "bond-market-data.json")),
    "gdelt.html":               ("daily",   ("updated", "gdelt-data.json")),
    # 活動
    "dinner.html":              ("event",   ("manual", "2027-01-15")),
    "quiz.html":                ("static",  ("none",)),
    "michelin.html":            ("annual",  ("manual", "2027-01-02")),
    # Level UP — date = latest publication, so "no new issue" shows as age
    "blackwater.html":          ("weekly",  ("listdate", "blackwater-data.json")),
    "semianalysis.html":        ("weekly",  ("listdate", "semianalysis-data.json")),
    "jpmorgan.html":            ("weekly",  ("listdate", "jpmorgan-data.json")),
    "goldman.html":             ("weekly",  ("listdate", "goldman-data.json")),
    "pimco.html":               ("weekly",  ("listdate", "pimco-data.json")),
}


def read_head(name, n=16384):
    with open(os.path.join(ROOT, name), encoding="utf-8", errors="ignore") as f:
        return f.read(n)


def read_all(name):
    with open(os.path.join(ROOT, name), encoding="utf-8", errors="ignore") as f:
        return f.read()


def raw_date(source):
    kind = source[0]
    if kind == "none":
        return None
    if kind == "manual":
        return source[1]
    if kind == "updated":
        m = re.search(r'"updated"\s*:\s*"([^"]+)"', read_head(source[1]))
        return m.group(1) if m else None
    if kind == "listdate":
        d = json.loads(read_all(source[1]))
        items = d if isinstance(d, list) else d.get("articles", [])
        dates = [str(a.get("date", ""))[:10] for a in items if a.get("date")]
        return max(dates) if dates else None
    if kind == "csvperiod":
        last = read_all(source[1]).strip().splitlines()[-1]
        return last.split(",")[0]           # e.g. 2026M11
    if kind == "htmlmax":
        dates = re.findall(r"20\d\d-\d\d-\d\d", read_all(source[1]))
        t = today().isoformat()
        past = [d for d in dates if d <= t]
        return max(past) if past else None
    if kind == "htmlre":
        m = re.search(source[2], read_all(source[1]))
        return m.group(1) if m else None
    raise ValueError(f"unknown source kind {kind}")


def normalize(raw):
    """Return (iso_date, label). Monthly periods date to month-end and
    label as YYYY/MM; day dates label as M/D."""
    raw = raw.strip()
    m = re.match(r"^(20\d\d)[-/](\d\d)[-/](\d\d)", raw)
    if m:
        y, mo, d = map(int, m.groups())
        return f"{y:04d}-{mo:02d}-{d:02d}", f"{mo}/{d}"
    m = re.match(r"^(20\d\d)(\d\d)(\d\d)$", raw)
    if m:
        y, mo, d = map(int, m.groups())
        return f"{y:04d}-{mo:02d}-{d:02d}", f"{mo}/{d}"
    m = re.match(r"^(20\d\d)M(\d\d)$", raw) or re.match(r"^(20\d\d)(\d\d)$", raw) \
        or re.match(r"^(20\d\d)\s*(\d{1,2})月$", raw)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        last = calendar.monthrange(y, mo)[1]
        return f"{y:04d}-{mo:02d}-{last:02d}", f"{y}/{mo:02d}"
    raise ValueError(f"unrecognised date format: {raw!r}")


BADGE_TAG = '<script src="freshness-badge.js?v=20270102f"></script>'
UI_TAG = '<link rel="stylesheet" href="goshare-ui.css?v=20270102b">'
UI_SKIP = {"quiz.html", "dinner.html"}  # game / invitation keep own design


def ensure_badge_tags():
    """Idempotently ensure every non-static page loads freshness-badge.js."""
    injected = []
    for page, (freq, _source) in PAGES.items():
        if freq == "static":
            continue
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            continue
        html = read_all(page)
        changed = False
        if "freshness-badge.js" not in html:
            html = html.replace("</body>", BADGE_TAG + "</body>", 1) \
                if "</body>" in html else html + BADGE_TAG
            changed = True
        if page not in UI_SKIP and "goshare-ui.css" not in html:
            html = html.replace("</head>", UI_TAG + "</head>", 1) \
                if "</head>" in html else html.replace("</style>", "</style>" + UI_TAG, 1)
            changed = True
        if not changed:
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        injected.append(page)
    return injected


def main():
    pages, missing = {}, []
    for page, (freq, source) in PAGES.items():
        raw = raw_date(source)
        if raw is None:
            if freq != "static":
                missing.append(page)
            else:
                pages[page] = {"freq": freq}
            continue
        iso, label = normalize(raw)
        pages[page] = {"date": iso, "label": label, "freq": freq}
    out = {
        "generated": today().isoformat(),
        "thresholds": THRESHOLDS,
        "pages": pages,
    }
    with open(os.path.join(ROOT, "freshness.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    injected = ensure_badge_tags()
    if injected:
        print("badge tag re-injected:", ", ".join(injected))
    for page in sorted(pages):
        p = pages[page]
        print(f"{page:32s} {p['freq']:8s} {p.get('date','-')}  {p.get('label','')}")
    if missing:
        print("MISSING date for:", ", ".join(missing), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

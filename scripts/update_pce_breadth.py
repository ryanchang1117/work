#!/usr/bin/env python3
"""Recompute PCE 199-component breadth from BEA flat files.

199 components = Cleveland Fed Median PCE component list (200) minus NPISH.
Data: BEA NipaDataM.txt + SeriesRegister.txt (no API key needed).
Writes pce-breadth-data.csv and pce-components-199.csv in repo root.
"""
import csv
import io
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (pce-breadth updater)"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read().decode("utf-8", errors="ignore")


def main():
    comp_csv = fetch(
        "https://www.clevelandfed.org/-/media/files/webcharts/medianpce/current-components.csv"
    )
    comp = [r["Component"] for r in csv.DictReader(io.StringIO(comp_csv))]
    comp = [c for c in comp if "NPISH" not in c]

    register = fetch("https://apps.bea.gov/national/Release/TXT/SeriesRegister.txt")
    u = {}
    for r in csv.DictReader(io.StringIO(register)):
        for t in (r["TableId:LineNo"] or "").split("|"):
            if t.startswith("U20404:"):
                u.setdefault(r["SeriesLabel"].strip().lower(), []).append(
                    (int(t.split(":")[1]), r["%SeriesCode"], r["SeriesLabel"])
                )

    def variants(c):
        yield c.strip().lower()
        yield re.sub(r"\(part of \d+\)", "", c).strip().lower()
        yield re.sub(r"\s*\(\d+\)", "", c).strip().lower()

    items = []
    for c in comp:
        for v in variants(c):
            if v in u:
                line, code, label = u[v][0]
                items.append({"component": c, "line": line, "code": code, "bea_label": label})
                break
    if len(items) != 199:
        raise SystemExit(f"component match failed: {len(items)} != 199")
    codes = {i["code"] for i in items}

    data = defaultdict(dict)
    monthly = fetch("https://apps.bea.gov/national/Release/TXT/NipaDataM.txt")
    rd = csv.reader(io.StringIO(monthly))
    next(rd)
    for code, period, val in rd:
        if code in codes:
            try:
                data[code][period] = float(val.replace(",", ""))
            except ValueError:
                pass

    periods = sorted({p for d in data.values() for p in d})

    def shift(p, n):
        y, m = int(p[:4]), int(p[5:7])
        idx = y * 12 + m - 1 - n
        return f"{idx // 12}M{idx % 12 + 1:02d}"

    out = []
    for p in periods:
        p12, p6 = shift(p, 12), shift(p, 6)
        yoy, six = [], []
        for i in items:
            d = data[i["code"]]
            if p in d and p12 in d and d[p12] > 0:
                yoy.append((d[p] / d[p12] - 1) * 100)
            if p in d and p6 in d and d[p6] > 0:
                six.append(((d[p] / d[p6]) ** 2 - 1) * 100)
        if len(yoy) >= 50:
            out.append(
                {
                    "period": p,
                    "valid": len(yoy),
                    "above3": sum(1 for v in yoy if v > 3),
                    "share_yoy": round(sum(1 for v in yoy if v > 3) / len(yoy) * 100, 2),
                    "share_6m_ann": round(sum(1 for v in six if v > 3) / len(six) * 100, 2)
                    if six
                    else "",
                }
            )

    with open(ROOT / "pce-breadth-data.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    with open(ROOT / "pce-components-199.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["component", "line", "code", "bea_label"])
        w.writeheader()
        w.writerows(items)
    print("rows", len(out), "latest", out[-1])


if __name__ == "__main__":
    main()

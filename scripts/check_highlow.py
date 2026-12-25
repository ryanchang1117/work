#!/usr/bin/env python3
"""中信投信 ETF/基金 創新高/創新低偵測（每日重跑）。

ETF：Yahoo Finance 日收盤全歷史，判斷最新收盤是否為歷史/近1年最高或最低。
基金：MoneyDJ 各級別淨值頁（最新淨值＋近1年最高/最低淨值），判斷近1年高低；
      歷史高低無公開全歷史來源，靠 history.json 每日累積，累積滿後自動判斷
      （累積期間標示為「累積期間」，不冒充歷史）。
輸出 ticker-data.json（僅當日觸發）與 history.json（累積）。
用法：python3 check_highlow.py [--refresh-funds]
"""
import json, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0"}
# MoneyDJ 中國信託投信基金代碼（2026-12-25 以搜尋多種排序/分類枚舉，含 ETF 級別，執行時排除 ETF）
FUND_CODES = ['ACDS100','ACDS101','ACDS102','ACDS103','ACDS104','ACDS105','ACDS106','ACDS107','ACDS108','ACDS109','ACDS110','ACDS111','ACDS112','ACDS113','ACDS114','ACDS115','ACDS116','ACDS117','ACDS118','ACDS119','ACDS120','ACDS121','ACDS122','ACDS123','ACDS124','ACDS125','ACDS126','ACDS127','ACDS128','ACDS129','ACDS13','ACDS130','ACDS131','ACDS132','ACDS133','ACDS134','ACDS135','ACDS136','ACDS137','ACDS138','ACDS139','ACDS140','ACDS141','ACDS142','ACDS143','ACDS144','ACDS145','ACDS146','ACDS147','ACDS148','ACDS149','ACDS150','ACDS151','ACDS152','ACDS153','ACDS154','ACDS156','ACDS157','ACDS158','ACDS159','ACDS160','ACDS161','ACDS162','ACDS163','ACDS164','ACDS165','ACDS166','ACDS167','ACDS168','ACDS169','ACDS170','ACDS171','ACDS172','ACDS173','ACDS174','ACDS175','ACDS176','ACDS177','ACDS178','ACDS21','ACDS36','ACDS37','ACDS38','ACDS39','ACDS59','ACDS60','ACDS61','ACDS62','ACDS63','ACDS64','ACDS65','ACDS71','ACDS72','ACDS73','ACDS74','ACDS75','ACDS84','ACDS85','ACDS94','ACDS95','ACDS96','ACDS98','ACDS99']

def fetch(url, encoding=None):
    req = urllib.request.Request(url, headers=UA)
    raw = urllib.request.urlopen(req, timeout=25).read()
    return raw.decode(encoding, "ignore") if encoding else raw

def etf_list():
    p = HERE.parent / "ctbc-etf-voice" / "data-2026-12-25.json"
    return [(e["code"], e["name"]) for e in json.loads(p.read_text())["etfs"]]

def yahoo_history(code):
    for suffix in (".TW", ".TWO"):
        try:
            d = json.loads(fetch(f"https://query1.finance.yahoo.com/v8/finance/chart/{code}{suffix}?range=max&interval=1d"))
            r = d["chart"]["result"][0]
            ts, closes = r["timestamp"], r["indicators"]["quote"][0]["close"]
            pts = [(datetime.fromtimestamp(t).date(), c) for t, c in zip(ts, closes) if c]
            if pts:
                return pts
        except Exception:
            continue
    return []

def check_series(name, kind, pts, items):
    """pts: [(date, value)] 升冪。最新值為期間極值（含等於）即觸發。"""
    if len(pts) < 2:
        return
    d_last, v_last = pts[-1]
    year_ago = d_last - timedelta(days=365)
    for period, sub in (("歷史", pts), ("近1年", [p for p in pts if p[0] >= year_ago])):
        if len(sub) < 2:
            continue
        vals = [v for _, v in sub]
        if v_last >= max(vals):
            items.append({"name": name, "kind": kind, "period": period,
                          "direction": "創新高", "value": round(v_last, 4), "date": str(d_last)})
            break  # 歷史已涵蓋近1年，不重複
        if v_last <= min(vals):
            items.append({"name": name, "kind": kind, "period": period,
                          "direction": "創新低", "value": round(v_last, 4), "date": str(d_last)})
            break

def refresh_fund_codes():
    base = "https://www.moneydj.com/funddj/ya/yFundSearch.djhtm?a=" + urllib.parse.quote("中國信託")
    codes = set()
    for b in range(1, 10):
        for c in range(4):
            try:
                h = fetch(f"{base}&B={b}&C={c}&D=&ff=1", "big5")
                codes.update(x.upper() for x in re.findall(r"yp010000\.djhtm\?a=([A-Za-z0-9]+)", h, re.I))
            except Exception as e:
                print("fund search fail", b, c, e, file=sys.stderr)
            time.sleep(0.3)
    return sorted(codes)

def fund_page(code):
    h = fetch(f"https://www.moneydj.com/funddj/ya/yp010000.djhtm?a={code}", "big5")
    m = re.search(r"<title>(.+?)-中國信託投信-淨值表", h, re.S)
    name = m.group(1).strip() if m else code
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))
    # 淨值日期 最新淨值 每日變化 最高淨值(年) 最低淨值(年)
    m2 = re.search(r"(\d{4}/\d{2}/\d{2})\s+([\d.]+)\s+(-?[\d.]+)\s+([\d.]+)\s+([\d.]+)", text)
    if not m2:
        return None
    d = m2.group(1).replace("/", "-")
    return {"code": code, "name": name, "date": d, "nav": float(m2.group(2)),
            "year_high": float(m2.group(4)), "year_low": float(m2.group(5))}

def main():
    codes = refresh_fund_codes() if "--refresh-funds" in sys.argv else FUND_CODES
    hist_path = HERE / "history.json"
    history = json.loads(hist_path.read_text()) if hist_path.exists() else {}
    items, stats = [], {"etf_ok": 0, "etf_fail": [], "fund_ok": 0, "fund_fail": [], "fund_etf_skipped": 0}

    for code, name in etf_list():
        pts = yahoo_history(code)
        if not pts:
            stats["etf_fail"].append(code)
            continue
        stats["etf_ok"] += 1
        check_series(f"{code} {name}", "市價", pts, items)
        key = f"ETF:{code}"
        history.setdefault(key, {})[str(pts[-1][0])] = pts[-1][1]
        time.sleep(0.2)

    for code in codes:
        try:
            f = fund_page(code)
        except Exception as e:
            stats["fund_fail"].append(code)
            continue
        if not f:
            stats["fund_fail"].append(code)
            continue
        if "ETF" in f["name"]:
            stats["fund_etf_skipped"] += 1
            continue
        stats["fund_ok"] += 1
        key = f"FUND:{code}"
        series = history.setdefault(key, {})
        series[f["date"]] = f["nav"]
        # 近1年：以 MoneyDJ 年高/年低判斷（年高/年低含最新淨值時，最新即極值）
        if f["nav"] >= f["year_high"]:
            items.append({"name": f["name"], "kind": "淨值", "period": "近1年",
                          "direction": "創新高", "value": f["nav"], "date": f["date"]})
        elif f["nav"] <= f["year_low"]:
            items.append({"name": f["name"], "kind": "淨值", "period": "近1年",
                          "direction": "創新低", "value": f["nav"], "date": f["date"]})
        # 累積期間極值（累積 >= 250 個交易日約1年後才標示，避免首日全觸發）
        if len(series) >= 250:
            pts = sorted((date.fromisoformat(d), v) for d, v in series.items())
            before = len(items)
            check_series(f["name"], "淨值", pts, items)
            for it in items[before:]:
                if it["period"] == "歷史":
                    it["period"] = "累積期間"
        time.sleep(0.2)

    # 同產品同方向只留最長期間；排除貨幣市場基金（幾乎天天創新高）；
    # 同一基金多級別只顯示一個（台幣級別優先）
    import re as _re
    def base(name):
        n = _re.sub(r"[-－][A-Za-z]?類型.*$", "", name)
        n = _re.sub(r"[(（][^)）]*[)）]$", "", n)
        return n
    items = [it for it in items if "貨幣市場" not in it["name"]]
    items.sort(key=lambda x: (0 if "台幣" in x["name"] or "臺幣" in x["name"] else 1))
    seen, dedup = set(), []
    for it in sorted(items, key=lambda x: {"歷史": 0, "累積期間": 1, "近1年": 2}[x["period"]]):
        k = (base(it["name"]), it["direction"])
        if k not in seen:
            seen.add(k)
            it = dict(it); it["name"] = base(it["name"]) if it["kind"] == "淨值" else it["name"]
            dedup.append(it)

    today = str(date.today())
    (HERE / "ticker-data.json").write_text(json.dumps(
        {"updated": today, "items": dedup}, ensure_ascii=False, indent=1))
    hist_path.write_text(json.dumps(history, ensure_ascii=False))
    print(json.dumps({"updated": today, "items": dedup, "stats": stats}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()

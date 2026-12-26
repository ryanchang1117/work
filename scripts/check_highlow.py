#!/usr/bin/env python3
"""中信投信 ETF/基金 創新高/創新低偵測（每日重跑）。

ETF：Yahoo Finance 日收盤全歷史，判斷最新收盤是否為歷史/近1年最高或最低。
基金：中信投信官網 API（product/FundList 清單＋product/GetNAV 成立以來完整
      歷史淨值），判斷歷史/近1年高低；官網失敗時退回 MoneyDJ 近1年判斷備援。
ETF 淨值：官網 etf/ETFINav 僅即時預估淨值、GetNAV 不接受 ETF 代碼，
      故 ETF 以市價判斷（需求為市價或淨值擇一）。
輸出 ticker-data.json（僅當日觸發）與 history.json（累積）。
用法：python3 check_highlow.py [--refresh-funds]
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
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


# --- 中信投信官網 API（curl 子程序；urllib 會被 WAF 擋） ---
CTBC_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
           "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CTBC_JAR = str(HERE / ".ctbc_cookies.txt")

class CtbcClient:
    """官網 API：先 GET 首頁存 cookie，POST home/AuthToken 取 token，
    之後 POST API/{path}?token=... 且 body 亦帶 token。token 失效自動重取。"""
    def __init__(self):
        self.token = None
    def _curl(self, args):
        return subprocess.run(["curl", "-s", "-m", "90", "-A", CTBC_UA,
                               "-c", CTBC_JAR, "-b", CTBC_JAR] + args,
                              capture_output=True, text=True, timeout=100).stdout
    def _auth(self):
        # 舊 cookie 會讓新 token 被判無效（2026-12-26 實測）：取 token 前先清 jar
        try:
            os.remove(CTBC_JAR)
        except FileNotFoundError:
            pass
        self._curl(["https://www.ctbcinvestments.com/"])
        time.sleep(2)  # cookie 生效需要一點時間，太快取 token 會被判無效
        r = self._post_raw("home/AuthToken", {}, "www.ctbcinvestments.com")
        self.token = r["Data"]["token"]
    def _post_raw(self, path, body, token):
        out = self._curl(["-X", "POST",
            f"https://www.ctbcinvestments.com.tw/API/{path}?token={token}",
            "-H", "Content-Type: application/json; charset=utf-8",
            "-H", "Origin: https://www.ctbcinvestments.com",
            "-H", "Referer: https://www.ctbcinvestments.com/",
            "-d", json.dumps({**body, "token": token})])
        return json.loads(out)
    def post(self, path, body):
        if not self.token:
            self._auth()
        r = self._post_raw(path, body, self.token)
        for _ in range(3):  # token 失效：清 cookie 重取後重試（官網偶爾連續拒絕）
            if r.get("ResultCode") == 0:
                break
            time.sleep(3)
            self._auth()
            r = self._post_raw(path, body, self.token)
        if r.get("ResultCode") != 0:
            raise RuntimeError(f"{path}: {r.get('ResultMsg')}")
        return r["Data"]

def ctbc_funds(client):
    """官網全部基金級別（FundOri=FUND）。回傳 [{fid,name,nav,date}]。"""
    data = client.post("product/FundList", {"IsWithETF": "Y"})
    out = []
    for x in data["Data"]:
        if x.get("FundOri") != "FUND":
            continue
        name = x["FundName"].replace("證券投資信託基金", "基金")
        out.append({"fid": x["FID"], "name": name})
    return out

def ctbc_nav_history(client, fid):
    """成立以來完整歷史淨值 [(date, nav)] 升冪。"""
    rows = client.post("product/GetNAV",
        {"FundType": "FUND", "FID": fid,
         "StartDate": "1990-01-01", "EndDate": str(date.today())})
    pts = []
    for r in rows or []:
        try:
            pts.append((date.fromisoformat(r["NAV_DT"].replace("/", "-")),
                        float(r["NAV"])))
        except (KeyError, ValueError):
            continue
    return sorted(pts)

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

    # 基金：官網完整歷史淨值判斷歷史/近1年；官網整體失敗退回 MoneyDJ 備援
    ctbc_ok = False
    try:
        client = CtbcClient()
        funds = ctbc_funds(client)
        stats["fund_source"] = "ctbc"
        for f in funds:
            try:
                pts = ctbc_nav_history(client, f["fid"])
            except Exception:
                stats["fund_fail"].append(f["fid"])
                time.sleep(0.2)
                continue
            if len(pts) < 2:
                stats["fund_fail"].append(f["fid"])
                continue
            stats["fund_ok"] += 1
            check_series(f["name"], "淨值", pts, items)
            history.setdefault(f"FUND:{f['fid']}", {})[str(pts[-1][0])] = pts[-1][1]
            time.sleep(0.2)
        ctbc_ok = stats["fund_ok"] > 0
    except Exception as e:
        print("ctbc api fail, fallback moneydj:", e, file=sys.stderr)
    if not ctbc_ok:
        stats["fund_source"] = "moneydj"
        for code in codes:
            try:
                f = fund_page(code)
            except Exception:
                stats["fund_fail"].append(code)
                continue
            if not f:
                stats["fund_fail"].append(code)
                continue
            if "ETF" in f["name"]:
                stats["fund_etf_skipped"] += 1
                continue
            stats["fund_ok"] += 1
            series = history.setdefault(f"FUND:{code}", {})
            series[f["date"]] = f["nav"]
            if f["nav"] >= f["year_high"]:
                items.append({"name": f["name"], "kind": "淨值", "period": "近1年",
                              "direction": "創新高", "value": f["nav"], "date": f["date"]})
            elif f["nav"] <= f["year_low"]:
                items.append({"name": f["name"], "kind": "淨值", "period": "近1年",
                              "direction": "創新低", "value": f["nav"], "date": f["date"]})
            time.sleep(0.2)

    # 同產品同方向只留最長期間；排除貨幣市場基金（幾乎天天創新高）；
    # 同一基金多級別只顯示一個（台幣級別優先）
    import re as _re
    def base(name):
        n = _re.sub(r"[-－][A-Za-z]?類型.*$", "", name)
        n = _re.sub(r"[(（][^)）]*[)）]$", "", n)
        n = _re.sub(r"[-－](新台幣|台幣|臺幣|美元|美金|澳幣|人民幣|日圓|歐元).*$", "", n)
        return n
    items = [it for it in items if "貨幣市場" not in it["name"]]
    items.sort(key=lambda x: (0 if "台幣" in x["name"] or "臺幣" in x["name"] else 1))  # 台幣級別優先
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

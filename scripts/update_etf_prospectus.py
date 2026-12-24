#!/usr/bin/env python3
"""Fetch TWSE + TPEx ETF prospectus/trust-contract revision announcements (current year), build HTML.
Usage: update_etf_prospectus.py <output_dir>
TWSE: https://www.twse.com.tw/zh/ETFortune/announcementList?type=prospectus (10/page, offset)
TPEx: POST https://info.tpex.org.tw/api/etfMaInfo type=value (=修訂公開說明書/信託契約)
"""
import json, sys, os, re, html, datetime, time
import urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"}
ISSUERS = {
    "A00001": "兆豐", "A00005": "元大", "A00008": "玉山", "A00009": "統一",
    "A00010": "富邦", "A00011": "摩根", "A00012": "華南永昌", "A00016": "群益",
    "A00022": "復華", "A00025": "永豐", "A00026": "中國信託", "A00031": "貝萊德",
    "A00032": "野村", "A00036": "安聯", "A00037": "國泰", "A00041": "凱基",
    "A00045": "富蘭克林華美", "A00047": "台新", "A00049": "大華銀",
}
YEAR = datetime.date.today().year

def fetch(url, data=None):
    import subprocess
    last = None
    for i in range(4):
        try:
            cmd = ["curl", "-sL", "-A", "Mozilla/5.0", "--max-time", "60"]
            if data:
                cmd += ["-X", "POST", "-d", data.decode()]
            cmd.append(url)
            out = subprocess.run(cmd, capture_output=True, timeout=90)
            if out.returncode == 0 and out.stdout:
                return out.stdout.decode("utf-8", "ignore")
            last = RuntimeError(f"curl rc={out.returncode}")
        except Exception as e:
            last = e
        time.sleep(3 * (i + 1))
    raise last

def clean(s):
    return re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", s)))

def rows():
    out = []
    offset = 0
    while offset < 2000:
        page = fetch(f"https://www.twse.com.tw/zh/ETFortune/announcementList?type=prospectus&max=10&offset={offset}")
        items = re.findall(
            r'announcement\?company=([^&"]+)&amp;date=(\d{8})&amp;seq=(\d+)&amp;fund=([^&"]+)&amp;type=prospectus"[^>]*>(.*?)</a>',
            page, re.S)
        if not items:
            break
        stop = False
        for company, date, seq, fund, subj in items:
            if int(date[:4]) < YEAR:
                stop = True; continue
            out.append({
                "market": "上市 TWSE", "date": f"{date[:4]}-{date[4:6]}-{date[6:]}",
                "issuer": ISSUERS.get(company, company),
                "fund": fund, "subject": clean(subj),
                "url": f"https://www.twse.com.tw/zh/ETFortune/announcement?company={company}&date={date}&seq={seq}&fund={fund}&type=prospectus",
                "key": f"TWSE|{company}|{date}|{seq}|{fund}",
            })
        if stop:
            break
        offset += 10
    tp = json.loads(fetch("https://info.tpex.org.tw/api/etfMaInfo",
                          data=urllib.parse.urlencode({"type": "value"}).encode()))
    for x in tp:
        d = x["date"].replace(".", "-")
        if int(d[:4]) < YEAR:
            continue
        m = re.search(r"fund=([^&]+)", x["params"])
        cm = re.search(r"company=(A\d+)", x["params"])
        out.append({
            "market": "上櫃 TPEx", "date": d, "fund": m.group(1) if m else "",
            "issuer": ISSUERS.get(cm.group(1), cm.group(1)) if cm else "",
            "subject": clean(x["subject"]),
            "url": f"https://info.tpex.org.tw/ETF/zh/announcement-detail.html?{x['params']}",
            "key": f"TPEx|{x['params']}",
        })
    # 只保留真正的修訂公開說明書/信託契約公告，排除官方同類別內的
    # 追蹤差距、終止信託契約、標的基金更新等公告
    pat = re.compile(r"(修訂|修正).{0,20}(公開說明書|信託契約)|(公開說明書|信託契約).{0,12}(修訂|修正|條文)")
    out = [r for r in out if pat.search(r["subject"])]
    out.sort(key=lambda r: (r["date"], r["market"]), reverse=True)
    return out

def build_html(data):
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    total = len(data)
    tw = sum(1 for r in data if r["market"].startswith("上市"))
    tp = total - tw
    months = {}
    for r in data:
        months[r["date"][:7]] = months.get(r["date"][:7], 0) + 1
    month_rows = "".join(f"<tr><td>{m}</td><td>{months[m]}</td></tr>" for m in sorted(months, reverse=True))
    from collections import Counter
    iss = {}
    prod = {}
    for r in data:
        s = iss.setdefault(r["issuer"], {"n": 0, "funds": set(), "latest": ""})
        s["n"] += 1; s["funds"].add(r["fund"]); s["latest"] = max(s["latest"], r["date"])
        p = prod.setdefault(r["fund"], {"issuer": r["issuer"], "market": r["market"], "n": 0, "latest": ""})
        p["n"] += 1; p["latest"] = max(p["latest"], r["date"])
    issuer_rows = "".join(
        f'<tr><td>{html.escape(c)}</td><td>{s["n"]}</td><td>{len(s["funds"])}</td><td>{s["latest"]}</td></tr>'
        for c, s in sorted(iss.items(), key=lambda kv: -kv[1]["n"]))
    product_rows = "".join(
        f'<tr><td>{html.escape(code)}</td><td>{html.escape(p["issuer"])}</td><td>{html.escape(p["market"])}</td>'
        f'<td>{p["n"]}</td><td>{p["latest"]}</td></tr>'
        for code, p in sorted(prod.items(), key=lambda kv: (-kv[1]["n"], kv[0])))
    issuer_opts = "".join(f"<option>{html.escape(c)}</option>" for c in sorted(iss, key=lambda c: -iss[c]["n"]))
    product_opts = "".join(f"<option>{html.escape(code)}</option>" for code in sorted(prod))
    trs = "".join(
        f'<tr data-market="{html.escape(r["market"])}" data-issuer="{html.escape(r["issuer"])}" data-fund="{html.escape(r["fund"])}"><td>{r["date"]}</td>'
        f'<td>{html.escape(r["market"])}</td><td>{html.escape(r["issuer"])}</td><td>{html.escape(r["fund"])}</td>'
        f'<td><a href="{html.escape(r["url"])}" target="_blank" rel="noopener">{html.escape(r["subject"])}</a></td></tr>'
        for r in data)
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{YEAR} 年 ETF 修訂公開說明書／信託契約公告（上市＋上櫃）</title>
<style>
body{{font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;margin:24px;color:#1c1c1e;background:#fff}}
h1{{font-size:22px;margin:0 0 6px}} h2{{font-size:17px;margin:26px 0 10px}}
.sub{{color:#666;font-size:13px;margin-bottom:16px}}
.cards{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px}}
.card{{border:1px solid #e3e3e3;border-radius:10px;padding:12px 18px;min-width:110px}}
.card b{{font-size:24px;display:block}} .card span{{color:#666;font-size:12px}}
.controls{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}}
select,input{{padding:7px 10px;border:1px solid #ccc;border-radius:8px;font-size:14px}}
.wrap{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;font-size:13.5px}}
th,td{{border-bottom:1px solid #eee;padding:8px 10px;text-align:left;vertical-align:top}}
th{{background:#f6f6f8;position:sticky;top:0}}
a{{color:#0a5cff;text-decoration:none}} td a{{color:#1c1c1e}} td a:hover{{color:#0a5cff}}
.stat{{max-width:320px}} .stat td:nth-child(n+2),.stat th:nth-child(n+2){{text-align:center}}
</style></head><body>
<h1>{YEAR} 年 ETF 修訂公開說明書／信託契約公告（上市＋上櫃）</h1>
<div class="sub">資料來源：<a href="https://www.twse.com.tw/zh/ETFortune/announcementList?type=prospectus">TWSE ETF e添富 重大消息（修訂公開說明書/信託契約）</a>、
<a href="https://info.tpex.org.tw/ETF/zh/announcement-list.html?type=value">TPEx ETF訊息中心 重大訊息（修訂公開說明書/信託契約）</a>；
更新時間 {now:%Y-%m-%d %H:%M}（台北），每日 17:30 更新。僅列修訂公開說明書／信託契約公告，已排除官方同類別內的追蹤差距、終止信託契約等公告。點主旨可開啟官方公告全文。</div>
<div class="cards">
<div class="card"><b>{total}</b><span>今年公告總數</span></div>
<div class="card"><b>{tw}</b><span>上市 TWSE</span></div>
<div class="card"><b>{tp}</b><span>上櫃 TPEx</span></div>
<div class="card"><b>{data[0]["date"] if data else "-"}</b><span>最新公告日期</span></div>
</div>
<h2>每月公告件數</h2>
<div class="wrap"><table class="stat"><thead><tr><th>月份</th><th>件數</th></tr></thead>
<tbody>{month_rows}</tbody></table></div>
<h2>依投信分類</h2>
<div class="wrap"><table class="stat" style="max-width:520px"><thead><tr><th>投信</th><th>公告件數</th><th>涉及產品檔數</th><th>最新公告</th></tr></thead>
<tbody>{issuer_rows}</tbody></table></div>
<h2>全部公告明細</h2>
<div class="controls">
<select id="f-market"><option value="">全部市場</option><option>上市 TWSE</option><option>上櫃 TPEx</option></select>
<select id="f-issuer"><option value="">全部投信</option>{issuer_opts}</select>
<select id="f-fund"><option value="">全部產品</option>{product_opts}</select>
<input id="f-q" placeholder="搜尋主旨關鍵字" size="24">
<span id="count" style="align-self:center;color:#666;font-size:13px"></span>
</div>
<div class="wrap"><table><thead><tr><th>發言日期</th><th>市場</th><th>投信</th><th>ETF 代號</th><th>公告主旨</th></tr></thead>
<tbody>{trs}</tbody></table></div>
<script>
const rows=[...document.querySelectorAll('tbody tr[data-market]')];
function apply(){{
 const m=document.getElementById('f-market').value,i=document.getElementById('f-issuer').value,
 f=document.getElementById('f-fund').value,q=document.getElementById('f-q').value.trim();
 let n=0;
 rows.forEach(r=>{{const ok=(!m||r.dataset.market===m)&&(!i||r.dataset.issuer===i)&&(!f||r.dataset.fund===f)&&(!q||r.textContent.includes(q));
  r.style.display=ok?'':'none'; if(ok)n++;}});
 document.getElementById('count').textContent='顯示 '+n+' / '+rows.length+' 件';
}}
['f-market','f-issuer','f-fund','f-q'].forEach(id=>document.getElementById(id).addEventListener('input',apply));
apply();
</script><script>fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/pro").catch(()=>{{}});</script></body></html>"""

def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    data = rows()
    with open(os.path.join(outdir, "etf-prospectus.html"), "w", encoding="utf-8") as f:
        f.write(build_html(data))
    with open(os.path.join(outdir, "etf-prospectus-data.json"), "w", encoding="utf-8") as f:
        json.dump({"year": YEAR, "updated": datetime.datetime.now().isoformat(), "rows": data}, f, ensure_ascii=False, indent=1)
    print(json.dumps({"year": YEAR, "total": len(data),
                      "twse": sum(1 for r in data if r["market"].startswith("上市")),
                      "tpex": sum(1 for r in data if r["market"].startswith("上櫃")),
                      "latest": data[:3]}, ensure_ascii=False))

if __name__ == "__main__":
    main()

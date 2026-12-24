#!/usr/bin/env python3
"""Fetch TWSE + TPEx ETF registration filings for current year, build HTML page.
Usage: update_etf_registration.py <output_dir>
Writes etf-registration.html and etf-registration-data.json in output_dir,
and prints a JSON summary (counts + rows) to stdout for diffing.
"""
import json, sys, urllib.request, datetime, html, os

UA = {"User-Agent": "Mozilla/5.0"}
YEAR = datetime.date.today().year

def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def roc_to_iso(s):
    s = (s or "").strip()
    if not s:
        return ""
    try:
        y, m, d = s.split("/")
        return f"{int(y)+1911:04d}-{int(m):02d}-{int(d):02d}"
    except Exception:
        return s

def rows():
    out = []
    tw = fetch(f"https://www.twse.com.tw/rwd/zh/etfRegistrationProcessingStatus/etfList?year={YEAR}")
    for r in tw["data"]:
        out.append({
            "market": "上市 TWSE", "received": roc_to_iso(r[0]), "received_roc": r[0],
            "status": r[1] or "審查中", "company": r[2], "name": r[3], "type": r[4],
            "amount": r[5], "price": r[6], "invest": r[8], "custodian": r[9],
            "effective": roc_to_iso(r[13]), "nature": r[14], "code": "",
        })
    tp = fetch(f"https://www.tpex.org.tw/www/zh-tw/announce/processEtf?date={YEAR}")["tables"][0]
    for r in tp["data"]:
        out.append({
            "market": "上櫃 TPEx", "received": roc_to_iso(r[1]), "received_roc": r[1],
            "status": r[2] or "審查中", "company": r[3], "name": r[4], "type": r[5],
            "amount": (r[7] + " " + r[8] + "億").strip(), "price": r[9], "invest": r[11],
            "custodian": r[6], "effective": roc_to_iso(r[15]), "nature": r[16], "code": r[0],
        })
    out.sort(key=lambda x: x["received"], reverse=True)
    return out

def build_html(data):
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    total = len(data)
    first = sum(1 for r in data if r["type"].startswith("首次"))
    add = total - first
    pending = sum(1 for r in data if r["status"] == "審查中")
    tw = sum(1 for r in data if r["market"].startswith("上市"))
    tp = total - tw
    trs = []
    for r in data:
        badge = {"生效": "#1a7f37", "審查中": "#b25e09", "自行撤回": "#8a8a8a"}.get(r["status"], "#555")
        trs.append(
            f'<tr data-market="{html.escape(r["market"])}" data-status="{html.escape(r["status"])}" '
            f'data-type="{"首次" if r["type"].startswith("首次") else "追加"}">'
            f'<td>{r["received"]}<br><small>{html.escape(r["received_roc"])}</small></td>'
            f'<td>{html.escape(r["market"])}</td>'
            f'<td><span style="color:{badge};font-weight:600">{html.escape(r["status"])}</span></td>'
            f'<td>{html.escape(r["company"])}</td>'
            f'<td>{html.escape(r["name"])}{("<br><small>"+html.escape(r["code"])+"</small>") if r["code"] else ""}</td>'
            f'<td>{html.escape(r["type"])}</td><td>{html.escape(r["amount"])}</td>'
            f'<td>{html.escape(r["price"])}</td><td>{html.escape(r["invest"])}</td>'
            f'<td>{r["effective"]}</td><td>{html.escape(r["nature"])}</td></tr>'
        )
    return f"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{YEAR} 年 ETF 送件受理申報案件（上市＋上櫃）</title>
<style>
body{{font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;margin:24px;color:#1c1c1e;background:#fff}}
h1{{font-size:22px;margin:0 0 6px}} .sub{{color:#666;font-size:13px;margin-bottom:16px}}
.cards{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:16px}}
.card{{border:1px solid #e3e3e3;border-radius:10px;padding:12px 18px;min-width:110px}}
.card b{{font-size:24px;display:block}} .card span{{color:#666;font-size:12px}}
.controls{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}}
select,input{{padding:7px 10px;border:1px solid #ccc;border-radius:8px;font-size:14px}}
.wrap{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;font-size:13.5px}}
th,td{{border-bottom:1px solid #eee;padding:8px 10px;text-align:left;vertical-align:top}}
th{{background:#f6f6f8;position:sticky;top:0}} small{{color:#999}}
a{{color:#0a5cff;text-decoration:none}}
</style></head><body>
<h1>{YEAR} 年 ETF 送件受理申報案件（上市＋上櫃）</h1>
<div class="sub">資料來源：<a href="https://www.twse.com.tw/zh/products/etf-registration-processing-status.html">TWSE ETF受理申報案件情形</a>、
<a href="https://www.tpex.org.tw/zh-tw/service/pi/statement/apply/etf.html">TPEx 上櫃ETF受理申報案件情形</a>；
更新時間 {now:%Y-%m-%d %H:%M}（台北），每日 17:30 更新。生效日期為預定/實際生效日，審查中案件以主管機關核准為準。</div>
<div class="cards">
<div class="card"><b>{total}</b><span>今年送件總數</span></div>
<div class="card"><b>{first}</b><span>首次募集</span></div>
<div class="card"><b>{add}</b><span>追加募集</span></div>
<div class="card"><b>{pending}</b><span>審查中</span></div>
<div class="card"><b>{tw} / {tp}</b><span>上市 / 上櫃</span></div>
</div>
<div class="controls">
<select id="f-market"><option value="">全部市場</option><option>上市 TWSE</option><option>上櫃 TPEx</option></select>
<select id="f-status"><option value="">全部狀態</option><option>生效</option><option>審查中</option><option>自行撤回</option></select>
<select id="f-type"><option value="">全部類別</option><option value="首次">首次募集</option><option value="追加">追加募集</option></select>
<input id="f-q" placeholder="搜尋公司 / ETF 名稱" size="26">
<span id="count" style="align-self:center;color:#666;font-size:13px"></span>
</div>
<div class="wrap"><table><thead><tr>
<th>收文日期</th><th>市場</th><th>狀態</th><th>公司</th><th>ETF 名稱</th><th>案件類別</th>
<th>幣別/額度</th><th>發行價格</th><th>投資地</th><th>生效日期</th><th>案件性質</th>
</tr></thead><tbody>
{''.join(trs)}
</tbody></table></div>
<script>
const rows=[...document.querySelectorAll('tbody tr')];
function apply(){{
 const m=document.getElementById('f-market').value,s=document.getElementById('f-status').value,
 t=document.getElementById('f-type').value,q=document.getElementById('f-q').value.trim();
 let n=0;
 rows.forEach(r=>{{const ok=(!m||r.dataset.market===m)&&(!s||r.dataset.status===s)&&(!t||r.dataset.type===t)&&(!q||r.textContent.includes(q));
  r.style.display=ok?'':'none'; if(ok)n++;}});
 document.getElementById('count').textContent='顯示 '+n+' / '+rows.length+' 件';
}}
['f-market','f-status','f-type','f-q'].forEach(id=>document.getElementById(id).addEventListener('input',apply));
apply();
</script></body></html>"""

def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    data = rows()
    with open(os.path.join(outdir, "etf-registration.html"), "w", encoding="utf-8") as f:
        f.write(build_html(data))
    with open(os.path.join(outdir, "etf-registration-data.json"), "w", encoding="utf-8") as f:
        json.dump({"year": YEAR, "updated": datetime.datetime.now().isoformat(), "rows": data}, f, ensure_ascii=False, indent=1)
    print(json.dumps({"year": YEAR, "total": len(data),
                      "twse": sum(1 for r in data if r["market"].startswith("上市")),
                      "tpex": sum(1 for r in data if r["market"].startswith("上櫃")),
                      "latest": data[:3]}, ensure_ascii=False))

if __name__ == "__main__":
    main()

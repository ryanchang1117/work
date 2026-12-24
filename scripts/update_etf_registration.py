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
    import time
    last = None
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            last = e
            time.sleep(3 * (i + 1))
    raise last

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

def short_company(c):
    c = c.replace("證券投資信託股份有限公司", "").replace("投信", "").strip()
    return {"兆豐國際": "兆豐"}.get(c, c)

def build_html(data):
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    total = len(data)
    first = sum(1 for r in data if r["type"].startswith("首次"))
    add = total - first
    pending = sum(1 for r in data if r["status"] == "審查中")
    withdrawn = sum(1 for r in data if r["status"] == "自行撤回")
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
    # 審查中案件詳細揭露
    pending_rows = [r for r in data if r["status"] == "審查中"]
    if pending_rows:
        cards = []
        for r in pending_rows:
            cards.append(
                f'<div class="pending"><h3>{html.escape(r["name"])}</h3><table class="kv">'
                f'<tr><th>市場</th><td>{html.escape(r["market"])}</td><th>投信</th><td>{html.escape(short_company(r["company"]))}</td></tr>'
                f'<tr><th>收文日期</th><td>{r["received"]}（{html.escape(r["received_roc"])}）</td><th>案件類別</th><td>{html.escape(r["type"])}</td></tr>'
                f'<tr><th>幣別/額度</th><td>{html.escape(r["amount"])}</td><th>發行價格</th><td>{html.escape(r["price"])} 元</td></tr>'
                f'<tr><th>投資地</th><td>{html.escape(r["invest"])}</td><th>基金保管機構</th><td>{html.escape(r["custodian"])}</td></tr>'
                f'<tr><th>案件性質</th><td>{html.escape(r["nature"])}</td><th>預定生效日期</th><td>{r["effective"]}</td></tr>'
                + (f'<tr><th>證券代號</th><td>{html.escape(r["code"])}</td><th></th><td></td></tr>' if r["code"] else "")
                + '</table></div>'
            )
        pending_html = "".join(cards)
    else:
        pending_html = '<p style="color:#666">目前無審查中案件。</p>'
    # 各投信首次/追加檔數
    from collections import Counter
    stat = {}
    for r in data:
        c = short_company(r["company"])
        s = stat.setdefault(c, {"first": 0, "add": 0, "pending": 0, "effective": 0, "withdrawn": 0})
        s["first" if r["type"].startswith("首次") else "add"] += 1
        if r["status"] == "審查中":
            s["pending"] += 1
        elif r["status"] == "生效":
            s["effective"] += 1
        elif r["status"] == "自行撤回":
            s["withdrawn"] += 1
    stat_rows = "".join(
        f'<tr><td>{html.escape(c)}</td><td>{s["first"]}</td><td>{s["add"]}</td>'
        f'<td><b>{s["first"]+s["add"]}</b></td><td>{s["effective"]}</td>'
        f'<td>{s["pending"] or ""}</td><td>{s["withdrawn"] or ""}</td></tr>'
        for c, s in sorted(stat.items(), key=lambda kv: (-(kv[1]["first"]+kv[1]["add"]), -kv[1]["first"], kv[0]))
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
h2{{font-size:17px;margin:26px 0 10px}}
.pending{{border:1px solid #f0d9b5;background:#fffaf2;border-radius:10px;padding:14px 18px;margin-bottom:12px}}
.pending h3{{margin:0 0 8px;font-size:15.5px}}
table.kv{{font-size:13.5px}} table.kv th{{background:none;color:#666;width:110px;border-bottom:none;padding:4px 10px 4px 0}}
table.kv td{{border-bottom:none;padding:4px 24px 4px 0}}
.stat{{max-width:560px}} .stat td:nth-child(n+2),.stat th:nth-child(n+2){{text-align:center}}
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
<div class="card"><b>{withdrawn}</b><span>自行撤回</span></div>
</div>
<h2>審查中案件（{pending} 件）</h2>
{pending_html}
<h2>各投信送件檔數（{YEAR} 年）</h2>
<div class="wrap"><table class="stat"><thead><tr><th>投信</th><th>首次募集</th><th>追加募集</th><th>合計</th><th>生效</th><th>送審中</th><th>自行撤回</th></tr></thead>
<tbody>{stat_rows}</tbody></table></div>
<h2>全部送件明細</h2>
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
</script><script>fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/reg").catch(()=>{{}});</script></body></html>"""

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

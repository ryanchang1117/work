import json,sys,html
src=sys.argv[1]; out=sys.argv[2]
d=json.load(open(src)); esc=lambda s: html.escape(str(s or ''))
def items(lst): return ''.join(f'<li>{esc(x)}</li>' for x in lst)
daily=''
for ed in d['daily']:
    secs=''.join(f'<h3>{esc(s["t"])}</h3><ul>{items(s["items"])}</ul>' for s in ed['sections'])
    daily+=f'<article><h2>Daily FI Radar｜{esc(ed["date"])} 收盤</h2>{secs}</article>'
weekly=''
for ed in d['weekly']:
    secs=''.join(f'<h3>{esc(s["t"])}</h3><ul>{items(s["items"])}</ul>' for s in ed['sections'])
    weekly+=f'<article><h2>Weekly FI Strategy｜{esc(ed["date"])}</h2>{secs}</article>'
if not weekly: weekly='<article><p class="none">尚無 Weekly FI Strategy，第一期將於下週一產出。</p></article>'
rows=''
for t in d['tracker']:
    rows+=f'''<tr><td>{esc(t["date"])}</td><td><b>{esc(t["ticker"])}</b></td><td>{esc(t["dir"])}</td>
<td>{esc(t["ref"])}</td><td>{esc(t["target"])}</td><td>{esc(t["exp"])}</td><td>{esc(t["conf"])}</td>
<td>{esc(t["stop"])}</td><td>{esc(t.get("ret","—"))}</td><td>{esc(t.get("alpha","—"))}</td><td>{esc(t["status"])}</td></tr>'''
tracker=f'''<article><h2>Trade Idea Performance Tracker</h2><div class="tblwrap"><table>
<tr><th>日期</th><th>標的</th><th>方向</th><th>參考價</th><th>目標價</th><th>預期報酬</th><th>信心</th><th>停損／失效</th><th>實際報酬</th><th>Alpha vs SPX</th><th>狀態</th></tr>
{rows}</table></div><p class="meta">Alpha＝標的報酬－同期 S&P 500 報酬（Short 反向計）。觸及目標／停損／失效即結案記錄原因。</p></article>'''
page=f'''<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>固定收益雷達 FI Trade Radar｜GoShare</title>
<meta property="og:title" content="固定收益雷達 FI Trade Radar｜GoShare">
<meta property="og:description" content="Daily FI Trade Radar、Weekly FI Strategy 與 Performance Tracker">
<style>
body{{font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;background:#0b1026;color:#e8ecf8;margin:0;padding:20px 16px 48px}}
.wrap{{max-width:860px;margin:0 auto}}h1{{font-size:25px;margin:6px 0 4px}}
.sub{{color:#9aa7c7;font-size:14px;margin-bottom:14px;line-height:1.7}}
.tabs button{{background:#182040;color:#c9d6ff;border:1px solid #33406e;border-radius:999px;padding:8px 16px;font-size:15px;margin-right:8px;cursor:pointer}}
.tabs button.on{{background:#37d67a;color:#06281a;font-weight:700}}
article{{background:#141b36;border:1px solid #26315c;border-radius:14px;padding:18px;margin:16px 0}}
h2{{font-size:20px;margin:0 0 8px;color:#7ee2a8}}h3{{font-size:16px;margin:18px 0 8px;color:#c9d6ff}}
li,p{{line-height:1.8;font-size:15px}}ul{{padding-left:22px}}li{{margin:6px 0}}
.meta,.none{{color:#8b97bb;font-size:13px}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
td,th{{border:1px solid #26315c;padding:7px 8px;text-align:left;vertical-align:top;line-height:1.5;white-space:nowrap}}
th{{background:#182040}}.tblwrap{{overflow-x:auto}}
.foot{{color:#6d7aa3;font-size:12px;margin-top:32px;line-height:1.7}}
</style></head><body><div class="wrap">
<h1>📡 固定收益雷達 FI Trade Radar</h1>
<div class="sub">Daily FI Radar（平日 6:00）｜Weekly FI Strategy（週一 7:45）｜Performance Tracker（全程記帳）<br>最新更新 {d["updated"]}</div>
<div class="tabs"><button data-t="daily" class="on">Daily Radar</button><button data-t="weekly">Weekly Strategy</button><button data-t="tracker">Tracker</button></div>
<div id="tab-daily">{daily}</div><div id="tab-weekly" style="display:none">{weekly}</div><div id="tab-tracker" style="display:none">{tracker}</div>
<div class="foot">數據：Yahoo Finance、FRED OAS、美國財政部殖利率、公開彙整；CDX 與資金流為公開轉述，非即時付費數據。預期報酬為估計，研究彙整非投資建議。</div>
</div><script>
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
 ['daily','weekly','tracker'].forEach(t=>document.getElementById('tab-'+t).style.display=t===b.dataset.t?'block':'none');
}});
fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/firadar").catch(()=>{{}});
</script></body></html>'''
open(f'{out}/fi-radar.html','w').write(page)
json.dump(d,open(f'{out}/fi-radar-data.json','w'),ensure_ascii=False)
print('ok',d['updated'])

import json,sys,html
src=sys.argv[1]; out=sys.argv[2]
d=json.load(open(src)); esc=lambda s: html.escape(s or '')
body=''
for ed in d['editions']:
    body+=f'<section class="edition" data-date="{ed["date"]}">'
    for s in ed['sources']:
        links=' '.join(f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["name"])}</a>' for l in s['links'])
        pts=''.join(f'<li><b>{esc(p["t"])}</b>　{esc(p["b"])}</li>' for p in s['points'])
        pos=''.join(f'<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>' for k,v in s['positions'])
        nums=''.join(f'<li>{esc(n)}</li>' for n in s['numbers'])
        body+=f'''<article><h2>{esc(s["name"])}</h2>
<div class="meta">{esc(s["org"])}｜{esc(s["issue"])}</div>
<div class="meta">原文：{links}</div>
<div class="meta">完整度：{esc(s["completeness"])}</div>
<h3>核心論點</h3><ol>{pts}</ol>
<h3>配置／部位立場</h3><table>{pos}</table>
<h3>關鍵預測數字</h3><ul>{nums}</ul>
<p class="method"><b>方法論</b>　{esc(s["method"])}</p></article>'''
    rows=''.join('<tr><td><b>'+esc(r[0])+'</b></td>'+''.join(f'<td>{esc(c)}</td>' for c in r[1:])+'</tr>' for r in ed['compare']['rows'])
    body+=f'''<article><h2>三家對照表</h2><div class="tblwrap"><table class="cmp">
<tr><th>項目</th><th>JPMorgan</th><th>Goldman Sachs</th><th>PIMCO</th></tr>{rows}</table></div>
<p class="method">{esc(ed["compare"]["summary"])}</p></article></section>'''
opts=''.join(f'<option value="{e["date"]}">{e["date"]} 期</option>' for e in d['editions'])
page=f'''<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>固定收益研究三家彙整｜GoShare</title>
<meta property="og:title" content="固定收益研究三家彙整｜GoShare">
<meta property="og:description" content="JPMorgan Weekly Bond Bulletin、Goldman Sachs Fixed Income Musings、PIMCO Credit Market Lens 論點整理與對照">
<style>
body{{font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;background:#0b1026;color:#e8ecf8;margin:0;padding:20px 16px 48px}}
.wrap{{max-width:820px;margin:0 auto}}h1{{font-size:25px;margin:6px 0 4px}}
.sub{{color:#9aa7c7;font-size:14px;margin-bottom:14px;line-height:1.7}}
select{{background:#182040;color:#fff;border:1px solid #33406e;border-radius:10px;padding:8px 12px;font-size:15px}}
article{{background:#141b36;border:1px solid #26315c;border-radius:14px;padding:18px;margin:16px 0}}
h2{{font-size:20px;margin:0 0 8px;color:#7ee2a8}}h3{{font-size:16px;margin:18px 0 8px;color:#c9d6ff}}
.meta{{color:#8b97bb;font-size:13px;line-height:1.8}}.meta a{{color:#4da3ff;margin-right:10px}}
li,p{{line-height:1.8;font-size:15px}}ol,ul{{padding-left:22px}}li{{margin:8px 0}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
td,th{{border:1px solid #26315c;padding:8px 10px;text-align:left;vertical-align:top;line-height:1.6}}
th{{background:#182040}}.tblwrap{{overflow-x:auto}}.cmp td:first-child{{white-space:nowrap}}
.method{{color:#c9d6ff}}.foot{{color:#6d7aa3;font-size:12px;margin-top:32px;line-height:1.7}}
</style></head><body><div class="wrap">
<h1>🏦 固定收益研究三家彙整</h1>
<div class="sub">JPMorgan Weekly Bond Bulletin｜Goldman Sachs Fixed Income Musings｜PIMCO Credit Market Lens<br>
忠實轉述與近似翻譯，保留原文連結｜最新一期 {d["updated"]}</div>
<select id="sel">{opts}</select>
{body}
<div class="foot">內容為三家機構公開出版物的轉述整理，版權屬原機構；配置立場與預測為各機構當期觀點，非投資建議。查不到原文全文處已標明完整度。</div>
</div><script>
const sel=document.getElementById('sel');
function show(){{document.querySelectorAll('.edition').forEach(e=>e.style.display=e.dataset.date===sel.value?'block':'none')}}
sel.onchange=show;show();
fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/fi").catch(()=>{{}});
</script></body></html>'''
open(f'{out}/fi-research.html','w').write(page)
json.dump(d,open(f'{out}/fi-research-data.json','w'),ensure_ascii=False)
print('ok',d['updated'])

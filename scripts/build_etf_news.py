import json,sys,html
src=sys.argv[1] if len(sys.argv)>1 else 'data.json'
out=sys.argv[2] if len(sys.argv)>2 else '.'
d=json.load(open(src)); eds=d['editions']
def esc(s): return html.escape(s or '')
secs_html=''
for ed in eds:
    secs_html+=f'<section class="edition" data-date="{ed["date"]}"><div class="cov">涵蓋：{esc(ed.get("coverage",""))}</div>'
    for sec in ed['sections']:
        secs_html+=f'<h2>{esc(sec["name"])}</h2>'
        if not sec['items']: secs_html+='<p class="none">今日無重大動態。</p>'
        for it in sec['items']:
            links=' '.join(f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["name"])}</a>' for l in it.get('links',[]))
            secs_html+=f'''<article><h3>{esc(it["title"])}</h3><p>{esc(it["body"])}</p>
<p class="why"><b>為什麼重要</b>　{esc(it.get("why",""))}</p>
<p class="src">來源：{esc(it.get("source",""))}　{links}</p></article>'''
    secs_html+='</section>'
opts=''.join(f'<option value="{e["date"]}">{e["date"]}{"（"+esc(e["label"])+"）" if e.get("label") else ""}</option>' for e in eds)
page=f'''<!DOCTYPE html><html lang="zh-Hant"><head><!--goshare-login--><script>(function(){{try{{if(window.top!==window.self)return;if(["ryan","vivian","sam","brandon","olivia","hank","jeff","rodney","morris","alvin","kevin","adela","gary","weihan","kenneth","mark","wayne","aerine"].indexOf(localStorage.getItem("goshare-login"))>=0)return;}}catch(e){{}}var p=location.pathname.split("/").pop()+location.search;location.replace("index.html?next="+encodeURIComponent(p));}})();</script><script>/*goshare-view*/(function(){{try{{var a=localStorage.getItem("goshare-login");if(["ryan","vivian","sam","brandon","olivia","hank","jeff","rodney","morris","alvin","kevin","adela","gary","weihan","kenneth","mark","wayne","aerine"].indexOf(a)>=0)fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/view-"+a+"-news").catch(function(){{}});}}catch(e){{}}}})();</script><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ETF 每日新聞｜GoShare</title>
<meta property="og:title" content="ETF 每日新聞｜GoShare">
<meta property="og:description" content="台灣 ETF／投信政策、產業、產品、市場交易動態，每日早上 5:00 更新">
<style>
body{{font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;background:#0b1026;color:#e8ecf8;margin:0;padding:20px 16px 48px}}
.wrap{{max-width:760px;margin:0 auto}}h1{{font-size:26px;margin:6px 0 4px}}
.sub{{color:#9aa7c7;font-size:14px;margin-bottom:14px}}
select{{background:#182040;color:#fff;border:1px solid #33406e;border-radius:10px;padding:8px 12px;font-size:15px}}
h2{{font-size:19px;margin:28px 0 10px;padding-left:10px;border-left:4px solid #37d67a}}
article{{background:#141b36;border:1px solid #26315c;border-radius:14px;padding:16px;margin:12px 0}}
h3{{font-size:17px;line-height:1.45;margin:0 0 8px}}p{{line-height:1.75;font-size:15px;margin:6px 0}}
.why{{color:#c9d6ff}}.src{{color:#8b97bb;font-size:13px}}.src a{{color:#4da3ff;margin-right:8px}}
.none{{color:#8b97bb}}.cov{{color:#9aa7c7;font-size:13px;margin-top:14px}}
.foot{{color:#6d7aa3;font-size:12px;margin-top:32px;line-height:1.7}}
</style></head><body><div class="wrap">
<h1>📰 ETF 每日新聞</h1>
<div class="sub">台灣 ETF／投信　政策・產業・產品・市場交易動態｜每日早上 5:00 更新｜最新一期 {d["updated"]}</div>
<select id="sel">{opts}</select>
{secs_html}
<div class="foot">來源僅限當地主要財經媒體（經濟日報、工商時報、鉅亨網、MoneyDJ、自由財經、中央社、ETtoday財經雲、風傳媒等）與官方公告；部落格、內容農場、聚合站、綜合媒體、第三方數據站排除。同事件多家報導合併為一則，廣告業配已排除。內容為新聞彙整，非投資建議。</div>
</div><script>
const sel=document.getElementById('sel');
function show(){{document.querySelectorAll('.edition').forEach(e=>e.style.display=e.dataset.date===sel.value?'block':'none')}}
sel.onchange=show;show();
fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/news").catch(()=>{{}});
</script></body></html>'''
open(f'{out}/etf-news.html','w').write(page)
json.dump(d,open(f'{out}/etf-news-data.json','w'),ensure_ascii=False)
print('ok',d['updated'],len(eds))

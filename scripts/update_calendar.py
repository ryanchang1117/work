#!/usr/bin/env python3
"""Build coSHARE market calendar page: Forex Factory weekly macro/Fed events + curated FOMC/summits/earnings."""
import json, sys, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
HERE = Path(__file__).resolve().parent
TPE = timezone(timedelta(hours=8))
KEEP = {"USD", "EUR", "GBP", "JPY", "CNY", "TWD", "AUD"}

def fetch_ff():
    req = urllib.request.Request("https://nfs.faireconomy.media/ff_calendar_thisweek.json",
                                 headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=30).read())
    events = []
    for e in data:
        if e["impact"] not in ("High", "Medium") or e["country"] not in KEEP:
            continue
        dt = datetime.fromisoformat(e["date"]).astimezone(TPE)
        cat = "fed" if ("Fed " in e["title"] or "FOMC" in e["title"]) else "macro"
        detail = " ".join(x for x in [f"預期 {e['forecast']}" if e.get("forecast") else "",
                                      f"前值 {e['previous']}" if e.get("previous") else ""] if x)
        events.append({"date": dt.strftime("%Y-%m-%d"), "time": dt.strftime("%H:%M"),
                       "cat": cat, "title": f"{e['country']} {e['title']}",
                       "detail": detail, "impact": e["impact"], "source": "Forex Factory"})
    return events

def main():
    curated = json.loads((HERE / "curated.json").read_text())
    try:
        ff = fetch_ff()
    except Exception as ex:
        print(f"FF fetch failed: {ex}", file=sys.stderr); ff = []
    events = sorted(curated + ff, key=lambda e: (e["date"], e.get("time", "")))
    now = datetime.now(TPE)
    payload = {"updated": now.strftime("%Y-%m-%d %H:%M"), "events": events}
    (OUT / "calendar-data.json").write_text(json.dumps(payload, ensure_ascii=False))
    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
    (OUT / "calendar.html").write_text(html)
    print(json.dumps({"updated": payload["updated"], "total": len(events), "ff": len(ff),
                      "curated": len(curated)}, ensure_ascii=False))

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>財經行事曆｜coSHARE</title>
<meta property="og:title" content="財經行事曆｜coSHARE">
<meta property="og:description" content="總經數據、聯準會、財報與國際峰會行事曆">
<style>
:root{--bg:#0f1420;--card:#171e2e;--text:#e8ecf4;--muted:#93a0b8;--border:#26314a;
--macro:#4da3ff;--fed:#ff6b6b;--earn:#ffb340;--pol:#b07fe8}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;padding:20px 14px 44px}
.wrap{max-width:860px;margin:0 auto}
h1{font-size:23px;margin-bottom:4px}.sub{color:var(--muted);font-size:13px;line-height:1.65;margin-bottom:14px}
.sub a{color:#8fb8ff}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.filters button{background:transparent;color:var(--muted);border:1px solid var(--border);border-radius:999px;padding:6px 14px;font-size:13.5px;cursor:pointer}
.filters button.on{color:#fff;border-color:transparent}
button[data-cat=all].on{background:#3a4a6b}button[data-cat=macro].on{background:var(--macro)}
button[data-cat=fed].on{background:var(--fed)}button[data-cat=earnings].on{background:var(--earn);color:#231600}
button[data-cat=political].on{background:var(--pol)}
.monthnav{display:flex;align-items:center;gap:14px;margin:6px 0 10px}
.monthnav h2{font-size:18px;min-width:130px;text-align:center}
.monthnav button{background:var(--card);color:var(--text);border:1px solid var(--border);border-radius:10px;padding:6px 14px;font-size:15px;cursor:pointer}
.cal{display:grid;grid-template-columns:repeat(7,1fr);gap:5px;margin-bottom:22px}
.dow{text-align:center;color:var(--muted);font-size:12px;padding:4px 0}
.cell{background:var(--card);border:1px solid var(--border);border-radius:10px;min-height:74px;padding:5px 6px;font-size:11px;overflow:hidden}
.cell.dim{opacity:.32}.cell.today{border-color:#4da3ff;box-shadow:0 0 0 1px #4da3ff inset}
.cell .d{font-weight:700;font-size:12.5px;margin-bottom:3px}
.ev{border-radius:5px;padding:2px 5px;margin-bottom:3px;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ev.macro{background:rgba(77,163,255,.18);color:#bcd9ff}.ev.fed{background:rgba(255,107,107,.2);color:#ffc4c4}
.ev.earnings{background:rgba(255,179,64,.2);color:#ffe0ae}.ev.political{background:rgba(176,127,232,.22);color:#e2ccff}
.more{color:var(--muted)}
h2.sec{font-size:17px;margin:20px 0 10px}
.item{display:flex;gap:12px;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:12px 14px;margin-bottom:9px}
.item .when{min-width:86px;color:var(--muted);font-size:13px;line-height:1.5}
.item .when b{color:var(--text);font-size:14.5px}
.item .t{font-weight:600;font-size:15px;line-height:1.45}
.item .x{color:var(--muted);font-size:13px;margin-top:2px;line-height:1.5}
.tag{display:inline-block;font-size:11px;border-radius:5px;padding:1px 7px;margin-left:7px;vertical-align:2px}
.tag.macro{background:rgba(77,163,255,.2);color:#bcd9ff}.tag.fed{background:rgba(255,107,107,.22);color:#ffc4c4}
.tag.earnings{background:rgba(255,179,64,.22);color:#ffe0ae}.tag.political{background:rgba(176,127,232,.25);color:#e2ccff}
.imp{color:#ff8a8a;font-weight:700}
@media(max-width:560px){.cell{min-height:58px;font-size:10px}.item .when{min-width:70px}}
</style></head><body><div class="wrap">
<h1>財經行事曆</h1>
<p class="sub" id="sub"></p>
<div class="filters">
<button data-cat="all" class="on">全部</button>
<button data-cat="macro">總經數據</button>
<button data-cat="fed">聯準會</button>
<button data-cat="earnings">財報法說</button>
<button data-cat="political">政治峰會</button>
</div>
<div class="monthnav"><button id="prev">‹</button><h2 id="mtitle"></h2><button id="next">›</button></div>
<div class="cal" id="cal"></div>
<h2 class="sec">即將到來</h2>
<div id="list"></div>
<p class="sub" style="margin-top:18px">來源：
<a href="https://www.forexfactory.com/calendar" target="_blank" rel="noopener">Forex Factory</a>、
<a href="https://www.investing.com/economic-calendar/" target="_blank" rel="noopener">Investing.com</a>、
<a href="https://www.federalreserve.gov/newsevents/calendar.htm" target="_blank" rel="noopener">Federal Reserve</a>、
<a href="https://www.earningswhispers.com/calendar" target="_blank" rel="noopener">Earnings Whispers</a>、
<a href="https://www.tradingview.com/markets/stocks-usa/earnings-calendar/" target="_blank" rel="noopener">TradingView</a>、
<a href="https://tradingeconomics.com/calendar" target="_blank" rel="noopener">Trading Economics</a>、
<a href="https://www.cfr.org" target="_blank" rel="noopener">CFR</a>。
每週一早上 5:00 更新；總經事件僅列高／中重要性（紅／橘標），時間為台北時間。</p>
</div>
<script>
const DATA=__DATA__;
const CAT={macro:"總經",fed:"聯準會",earnings:"財報",political:"峰會"};
let cat="all";
const now=new Date();let vy=now.getFullYear(),vm=now.getMonth();
const pad=n=>String(n).padStart(2,"0");
const key=(y,m,d)=>`${y}-${pad(m+1)}-${pad(d)}`;
const todayK=key(now.getFullYear(),now.getMonth(),now.getDate());
document.getElementById("sub").textContent=`總經數據、聯準會官員談話、主要企業財報與國際政治峰會，整合於一頁。更新時間 ${DATA.updated}（台北）。`;
function visible(){return DATA.events.filter(e=>cat==="all"||e.cat===cat)}
function onDay(k){return visible().filter(e=>e.date<=k&&(e.end||e.date)>=k)}
function render(){
 document.getElementById("mtitle").textContent=`${vy} 年 ${vm+1} 月`;
 const first=new Date(vy,vm,1),start=(first.getDay()+6)%7,days=new Date(vy,vm+1,0).getDate();
 const prevDays=new Date(vy,vm,0).getDate();
 let h=["一","二","三","四","五","六","日"].map(d=>`<div class="dow">${d}</div>`).join("");
 for(let i=0;i<42;i++){
  let d=i-start+1,dim=false,y=vy,m=vm;
  if(d<1){d=prevDays+d;dim=true;m=vm-1;if(m<0){m=11;y--}}
  if(d>days){d=d-days;dim=true;m=vm+1;if(m>11){m=0;y++}}
  const k=key(y,m,d),evs=onDay(k);
  h+=`<div class="cell${dim?" dim":""}${k===todayK?" today":""}"><div class="d">${d}</div>`+
   evs.slice(0,3).map(e=>`<div class="ev ${e.cat}" title="${e.title}">${e.time?e.time+" ":""}${e.title}</div>`).join("")+
   (evs.length>3?`<div class="more">+${evs.length-3} 更多</div>`:"")+"</div>";
 }
 document.getElementById("cal").innerHTML=h;
 const up=visible().filter(e=>(e.end||e.date)>=todayK).slice(0,60);
 document.getElementById("list").innerHTML=up.map(e=>{
  const range=e.end&&e.end!==e.date?` – ${e.end.slice(5).replace("-","/")}`:"";
  return `<div class="item"><div class="when"><b>${e.date.slice(5).replace("-","/")}${range}</b><br>${e.time||"全天"}</div>
  <div><div class="t">${e.impact==="High"?'<span class="imp">●</span> ':""}${e.title}<span class="tag ${e.cat}">${CAT[e.cat]}</span></div>
  ${e.detail?`<div class="x">${e.detail}</div>`:""}<div class="x">${e.source||""}</div></div></div>`}).join("")
  ||'<p class="sub">此分類目前沒有即將到來的事件。</p>';
}
document.querySelectorAll(".filters button").forEach(b=>b.onclick=()=>{
 document.querySelectorAll(".filters button").forEach(x=>x.classList.remove("on"));
 b.classList.add("on");cat=b.dataset.cat;render();});
document.getElementById("prev").onclick=()=>{vm--;if(vm<0){vm=11;vy--}render()};
document.getElementById("next").onclick=()=>{vm++;if(vm>11){vm=0;vy++}render()};
render();
</script>
<script>fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/cal").catch(()=>{});</script>
</body></html>
"""

if __name__ == "__main__":
    main()

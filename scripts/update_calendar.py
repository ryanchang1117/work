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
    hp = HERE / "holidays.json"
    holidays = json.loads(hp.read_text()) if hp.exists() else []
    try:
        ff = fetch_ff()
    except Exception as ex:
        print(f"FF fetch failed: {ex}", file=sys.stderr); ff = []
    # Merge: drop FF rows that duplicate a curated same-day/same-time event
    # (curated carries the Chinese title and merged forecast/previous values).
    def dup(f):
        keys = [("FOMC", "FOMC"), ("Unemployment Claims", "初領失業金"),
                ("Manufacturing PMI", "製造業 PMI")]
        return any(f["date"] == c["date"] and f.get("time") == c.get("time")
                   and any(a in f["title"] and b in c["title"] for a, b in keys)
                   for c in curated)
    ff = [f for f in ff if not dup(f)]
    events = sorted(curated + ff, key=lambda e: (e["date"], e.get("time", "")))
    now = datetime.now(TPE)
    payload = {"updated": now.strftime("%Y-%m-%d %H:%M"), "events": events, "holidays": holidays}
    (OUT / "calendar-data.json").write_text(json.dumps(payload, ensure_ascii=False))
    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
    (OUT / "calendar.html").write_text(html)
    print(json.dumps({"updated": payload["updated"], "total": len(events), "ff": len(ff),
                      "curated": len(curated)}, ensure_ascii=False))

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>財經行事曆｜GoShare</title>
<meta property="og:title" content="財經行事曆｜GoShare">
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
.tabs{display:flex;gap:8px;margin:16px 0 12px}
.tabs button{flex:1;background:var(--card);color:var(--muted);border:1px solid var(--border);border-radius:12px;padding:10px 0;font-size:15px;font-weight:600;cursor:pointer}
.tabs button.on{background:#3a4a6b;color:#fff;border-color:transparent}
.item{display:grid;grid-template-columns:86px 64px 1fr;gap:12px;align-items:center;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:12px 14px;margin-bottom:9px}
.item .when{min-width:0;overflow:hidden;color:var(--muted);font-size:13px;line-height:1.55;text-align:center}
.item .when b{color:var(--text);font-size:14.5px}
.item .when .d1,.item .when .d2{display:inline-block;white-space:nowrap;max-width:100%}
.item .t{font-weight:600;font-size:15px;line-height:1.45}
.item .x{color:var(--muted);font-size:13px;margin-top:2px;line-height:1.5}
.tag{display:inline-block;font-size:11px;border-radius:5px;padding:1px 7px;margin-left:7px;vertical-align:2px}
.tag.macro{background:rgba(77,163,255,.2);color:#bcd9ff}.tag.fed{background:rgba(255,107,107,.22);color:#ffc4c4}
.tag.earnings{background:rgba(255,179,64,.22);color:#ffe0ae}.tag.political{background:rgba(176,127,232,.25);color:#e2ccff}
.imp{color:#ff8a8a;font-weight:700}
.item .bull{display:flex;align-items:center;justify-content:center;text-align:center;font-size:15px;letter-spacing:2px;padding-top:2px;color:#ffd27a}
@media(max-width:560px){.item .bull{min-width:52px;font-size:13px}}
.holiday{background:linear-gradient(135deg,#3a2a12,#2a1f3a);border:1px solid #8a6a2a;border-radius:12px;padding:12px 14px;margin-bottom:14px;font-size:14px;line-height:1.65}
.holiday b{color:#ffd27a}
@media(max-width:560px){.cell{min-height:58px;font-size:10px}.item{grid-template-columns:76px 58px 1fr;gap:8px}}
</style></head><body><div class="wrap">
<div id="holidayBanner"></div>
<h1>財經行事曆</h1>
<p class="sub" id="sub"></p>
<div class="filters">
<button data-cat="all" class="on">全部</button>
<button data-cat="macro">總經數據</button>
<button data-cat="fed">聯準會</button>
<button data-cat="earnings">財報法說</button>
<button data-cat="political">政治峰會</button>
</div>
<div class="tabs" id="tabs"></div>
<div id="list"></div>
<p class="sub" style="margin-top:18px">來源：
<a href="https://www.bloomberg.com/markets/economic-calendar" target="_blank" rel="noopener">Bloomberg 經濟日曆</a>、<a href="https://www.forexfactory.com/calendar" target="_blank" rel="noopener">Forex Factory</a>、
<a href="https://www.investing.com/economic-calendar/" target="_blank" rel="noopener">Investing.com</a>、
<a href="https://www.federalreserve.gov/newsevents/calendar.htm" target="_blank" rel="noopener">Federal Reserve</a>、
<a href="https://www.earningswhispers.com/calendar" target="_blank" rel="noopener">Earnings Whispers</a>、
<a href="https://www.tradingview.com/markets/stocks-usa/earnings-calendar/" target="_blank" rel="noopener">TradingView</a>、
<a href="https://tradingeconomics.com/calendar" target="_blank" rel="noopener">Trading Economics</a>、
<a href="https://www.cfr.org" target="_blank" rel="noopener">CFR</a>。
每週一早上 5:00 更新；★★★／★★／★ 為重要程度（★★★ 對應 Bloomberg 經濟日曆三牛等級，讀不到時以 Forex Factory High impact 等價替代並非 Bloomberg 原始評級；★★ 中等、★ 一般），總經事件僅列高／中重要性，時間為台北時間。休市日橫幅依瀏覽裝置日期顯示。</p>
</div>
<script>
const DATA=__DATA__;
const CAT={macro:"總經",fed:"聯準會",earnings:"財報",political:"峰會"};
let cat="all",tab=null;
const now=new Date();let vy=now.getFullYear(),vm=now.getMonth();
const pad=n=>String(n).padStart(2,"0");
const WD=["日","一","二","三","四","五","六"];
const wd=ds=>"（週"+WD[new Date(ds+"T00:00:00Z").getUTCDay()]+"）";
const key=(y,m,d)=>`${y}-${pad(m+1)}-${pad(d)}`;
const todayK=key(now.getFullYear(),now.getMonth(),now.getDate());
document.getElementById("sub").textContent=`總經數據、聯準會官員談話、主要企業財報與國際政治峰會，整合於一頁。更新時間 ${DATA.updated}（台北）。`;
(function(){const hs=(DATA.holidays||[]).filter(h=>h.date===todayK);
 const up=(DATA.holidays||[]).filter(h=>h.date>todayK).slice(0,8);
 const el=document.getElementById("holidayBanner");
 if(hs.length){el.innerHTML=`<div class="holiday">🏖️ <b>今日休市日（${todayK.slice(5).replace("-","/")}${wd(todayK)}）</b>：`+hs.map(h=>`${h.country} — ${h.name}`).join("；")+"</div>";}
 else if(up.length){const nd=up[0].date;const same=up.filter(h=>h.date===nd);
  el.innerHTML=`<div class="holiday">🏖️ 今日主要市場無休市；下一個休市日 <b>${nd.slice(5).replace("-","/")}${wd(nd)}</b>：`+same.map(h=>`${h.country} — ${h.name}`).join("；")+"</div>";}})();
function visible(){return DATA.events.filter(e=>cat==="all"||e.cat===cat)}
function render(){
 const up=visible().filter(e=>(e.end||e.date)>=todayK);
 const dow=(now.getDay()+6)%7,mon=new Date(now.getFullYear(),now.getMonth(),now.getDate()-dow);
 const fmt=d=>key(d.getFullYear(),d.getMonth(),d.getDate());
 const add=(d,n)=>{const x=new Date(d);x.setDate(x.getDate()+n);return x};
 const groups=[["本週",fmt(mon),fmt(add(mon,6))],["下週",fmt(add(mon,7)),fmt(add(mon,13))],["即將到來",fmt(add(mon,14)),"9999-12-31"]];
 const item=e=>{
  const range=e.end&&e.end!==e.date?`<br><span class="d2">– ${e.end.slice(5).replace("-","/")}</span><br><span class="d2">${wd(e.end)}</span>`:"";
  return `<div class="item"><div class="when"><b><span class="d1">${e.date.slice(5).replace("-","/")}</span><br><span class="d2">${wd(e.date)}</span>${range}</b><br>${e.time||"全天"}</div>
  <div class="bull" title="重要程度">${e.impact==="High"?"★★★":e.impact==="Medium"?"★★":"★"}</div>
  <div><div class="t">${e.title}<span class="tag ${e.cat}">${CAT[e.cat]}</span></div>
  ${e.detail?`<div class="x">${e.detail}</div>`:""}<div class="x">${e.source||""}</div></div></div>`};
 const counts=groups.map(([label,a,b])=>up.filter(e=>e.date>=a&&e.date<=b).length);
 if(tab===null)tab=counts[0]>0?0:1;
 document.getElementById("tabs").innerHTML=groups.map(([label],i)=>
  `<button data-tab="${i}" class="${i===tab?"on":""}">${label}</button>`).join("");
 document.querySelectorAll("#tabs button").forEach(b=>b.onclick=()=>{tab=+b.dataset.tab;render();});
 const [label,a,b]=groups[tab];
 const evs=up.filter(e=>e.date>=a&&e.date<=b).slice(0,60);
 document.getElementById("list").innerHTML=evs.length?evs.map(item).join("")
  :`<p class="sub">${label}目前沒有事件。</p>`;
}
document.querySelectorAll(".filters button").forEach(b=>b.onclick=()=>{
 document.querySelectorAll(".filters button").forEach(x=>x.classList.remove("on"));
 b.classList.add("on");cat=b.dataset.cat;render();});
render();
</script>
<script>fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/cal").catch(()=>{});</script>
</body></html>
"""

if __name__ == "__main__":
    main()

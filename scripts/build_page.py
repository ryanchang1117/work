#!/usr/bin/env python3
"""Build CTBC ETF Facebook voice index page from data JSON."""
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
def main():
    data = json.loads((HERE / "data-2026-12-25.json").read_text())
    weeks = data["weeks"]

    def raw(w):  # weekly raw voice = posts*100 + engagement
        return (w["posts"]+w.get("ig_posts",0)+w.get("th_posts",0))*100 + w["engagement"]+w.get("ig_eng",0)+w.get("th_eng",0)

    etfs = data["etfs"]
    for e in etfs:
        e["raw"] = [raw(w) for w in e["weekly"]]
    # statistics window: trailing past month (latest 4 weekly buckets)
    for e in etfs:
        e["mraw"] = [sum(e["raw"][max(0, wi - 3):wi + 1]) for wi in range(len(weeks))]
    for wi in range(len(weeks)):
        mx = max((e["mraw"][wi] for e in etfs), default=0)
        for e in etfs:
            cur = e["mraw"][wi]
            rel = 100 * math.sqrt(cur / mx) if mx > 0 and cur > 0 else 0
            prior = e["raw"][max(0, wi - 7):max(0, wi - 3)]
            if not prior:
                growth_score, growth_pct = 50.0, None
            else:
                cur_avg = cur / len(e["raw"][max(0, wi - 3):wi + 1])
                prior_avg = sum(prior) / len(prior)
                if prior_avg == 0:
                    growth_score, growth_pct = (80.0 if cur > 0 else 50.0), None
                else:
                    growth_pct = (cur_avg / prior_avg - 1) * 100
                    growth_score = max(0.0, min(100.0, 50 + growth_pct / 4))
            e.setdefault("rel", []).append(round(rel, 1))
            e.setdefault("growth", []).append(round(growth_score, 1))
            e.setdefault("growth_pct", []).append(None if growth_pct is None else round(growth_pct))
            damp = min(1.0, math.log1p(cur) / math.log1p(8000)) if cur > 0 else 0
            eff_growth = (50 + (growth_score - 50) * damp) if cur > 0 else 0
            e.setdefault("index", []).append(round(0.6 * rel + 0.4 * eff_growth, 1))
    for e in etfs:
        month = e["weekly"][-4:]  # past month only
        e["posts_total"] = sum(w["posts"]+w.get("ig_posts",0)+w.get("th_posts",0) for w in month)
        e["fb_posts"] = sum(w["posts"] for w in month)
        e["ig_posts"] = sum(w.get("ig_posts",0) for w in month)
        e["th_posts"] = sum(w.get("th_posts",0) for w in month)
        e["eng_total"] = sum(w["engagement"]+w.get("ig_eng",0)+w.get("th_eng",0) for w in month)
    for e in etfs:
        e.pop("sent_score", None)
        for key in ("pos_sources", "neg_sources"):
            for src in e.get(key, []):
                src.pop("score", None)
                src.pop("reason", None)
    etfs.sort(key=lambda e: -e["index"][-1])
    for i, e in enumerate(etfs):
        e["rank"] = i + 1
    payload = {"updated": data["updated"], "weeks": weeks, "etfs": etfs}
    (OUT / "ctbc-etf-voice-data.json").write_text(json.dumps(payload, ensure_ascii=False))
    html = TEMPLATE.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
    (OUT / "ctbc-etf-voice.html").write_text(html)
    print(json.dumps({"etfs": len(etfs), "top": [(e["code"], e["index"]) for e in etfs[:5]]}, ensure_ascii=False))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant"><head><!--goshare-login--><script>(function(){try{if(window.top!==window.self)return;if(["ryan","vivian","sam","brandon","olivia","hank","jeff","rodney","morris","alvin","kevin","adela","gary","weihan","kenneth","mark","wayne","aerine"].indexOf(localStorage.getItem("goshare-login"))>=0)return;}catch(e){}var p=location.pathname.split("/").pop()+location.search;location.replace("index.html?next="+encodeURIComponent(p));})();</script><script>/*goshare-view*/(function(){try{var a=localStorage.getItem("goshare-login");if(["ryan","vivian","sam","brandon","olivia","hank","jeff","rodney","morris","alvin","kevin","adela","gary","weihan","kenneth","mark","wayne","aerine"].indexOf(a)>=0)fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/view-"+a+"-voice").catch(function(){});}catch(e){}})();</script><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>中信ETF聲量指數｜GoShare</title>
<meta property="og:title" content="中信ETF聲量指數｜GoShare">
<meta property="og:description" content="中信投信全部ETF的FB／IG／Threads 社群聲量趨勢、排名與正負聲量來源，每日早上 6:00 更新">
<style>
:root{--bg:#0f1420;--card:#171e2e;--text:#e8ecf4;--muted:#93a0b8;--border:#26314a;--pos:#37d67a;--neg:#ff6b6b}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;padding:20px 14px 48px}
.wrap{max-width:920px;margin:0 auto}
h1{font-size:23px;margin-bottom:4px}.sub{color:var(--muted);font-size:13px;line-height:1.7;margin-bottom:16px}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:16px;margin-bottom:16px}
h2{font-size:17px;margin-bottom:12px}
canvas{width:100%;height:320px}
.legend{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:10px;font-size:13px}
.legend span{display:flex;align-items:center;gap:6px;cursor:pointer}
.legend i{width:18px;height:4px;border-radius:2px;display:inline-block}
select{background:#0f1420;color:var(--text);border:1px solid var(--border);border-radius:10px;padding:9px 12px;font-size:15px;margin-bottom:10px;max-width:100%}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{padding:9px 7px;text-align:right;border-bottom:1px solid var(--border);white-space:nowrap}
th{color:var(--muted);font-weight:600;font-size:12.5px}
td.l,th.l{text-align:left}
tr{cursor:pointer}tr:hover td{background:rgba(255,255,255,.04)}
.idx{font-weight:900;font-size:17px}
.bar{height:8px;background:#0f1420;border-radius:99px;overflow:hidden;min-width:70px}
.bar i{display:block;height:100%;background:linear-gradient(90deg,#4da3ff,#37d67a)}
.up{color:var(--pos);font-weight:800}.down{color:var(--neg);font-weight:800}.flat{color:var(--muted)}
.sent{display:flex;height:10px;border-radius:99px;overflow:hidden;min-width:76px;background:#0f1420}
.sent .p{background:var(--pos)}.sent .n{background:var(--neg)}.sent .u{background:#5a6a86}
.src{border-left:4px solid var(--pos);padding:8px 12px;margin-bottom:10px;background:rgba(255,255,255,.03);border-radius:0 10px 10px 0;font-size:14px;line-height:1.6}
.src.neg{border-color:var(--neg)}
.src a{color:#8fb8ff;text-decoration:none}
.src .meta{color:var(--muted);font-size:12.5px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:680px){.grid2{grid-template-columns:1fr}canvas{height:260px}.hideS{display:none}}
</style></head><body><div class="wrap">
<h1>中信 ETF 聲量指數</h1>
<p class="sub" id="sub"></p>

<div class="card"><h2>聲量趨勢線（指數 0–100）</h2>
<select id="pick"></select>
<canvas id="chart"></canvas>
<div class="legend" id="legend"></div>
<p class="sub" style="margin:12px 0 0">統計期間為過去一個月（最近四個週桶合計，FB＋IG＋Threads 三平台合併）。聲量指數＝60% 相對聲量（過去一個月與最高者比，平方根轉換，避免單篇爆文壟斷）＋40% 成長分（過去一個月週均與再前一個月週均比）。點圖例或下拉選單可切換顯示的 ETF。</p>
</div>

<div class="card"><h2>聲量排名（過去一個月）</h2>
<div style="overflow-x:auto"><table id="rankTable"></table></div></div>

<div class="grid2">
<div class="card"><h2>🟢 正面聲量來源（熱議買進）</h2><div id="posSrc"></div></div>
<div class="card"><h2>🔴 負面聲量來源（熱議抱怨）</h2><div id="negSrc"></div></div>
</div>

<p class="sub">方法：每日早上 6:00 在 Facebook、Instagram、Threads 逐檔搜尋代碼＋名稱，只計上次更新後新發的貼文並累加進當前週桶（週五起算），統計抽樣貼文數與互動量（讚＋留言），三平台合併、以過去一個月（最近四個週桶合計）為統計期間計算聲量指數，逐篇判斷正面／負面／中性，排名表列平台別貼文數。各平台不公開全站總量，本指數為抽樣相對聲量，適合看排名與趨勢；零聲量代表抽樣未找到相關討論。圖片型貼文會點開確認內容再判斷是否相關。搜尋限流時未完成的檔不會以 0 計入新貼文，當日回報會註明，待下次補齊。ETF 清單依中信投信官網 ETF 總覽。以上為社群聲量研究整理，不構成投資建議。</p>
</div>
<script>
const DATA=__DATA__;
const COLORS=["#4da3ff","#37d67a","#ffb340","#ff6b6b","#b07fe8","#2fd4b6","#ff8ac2","#ffd400","#7ee787","#ffa657"];
let shown=new Set(DATA.etfs.slice(0,6).map(e=>e.code));
document.getElementById("sub").textContent=`中信投信 ${DATA.etfs.length} 檔 ETF｜更新 ${DATA.updated}｜每日早上 6:00 更新｜週桶起始：${DATA.weeks.join("、")}`;
const pick=document.getElementById("pick");
pick.innerHTML='<option value="">＋ 加入一檔到趨勢圖…</option>'+DATA.etfs.map(e=>`<option value="${e.code}">${e.code} ${e.name}（指數 ${e.index.at(-1)}）</option>`).join("");
pick.onchange=()=>{if(pick.value){shown.add(pick.value);draw()}pick.value=""};

function draw(){
 const cv=document.getElementById("chart"),dpr=devicePixelRatio||1;
 const W=cv.clientWidth,H=cv.clientHeight;cv.width=W*dpr;cv.height=H*dpr;
 const c=cv.getContext("2d");c.scale(dpr,dpr);
 const L=36,R=14,T=14,B=30,pw=W-L-R,ph=H-T-B;
 c.strokeStyle="#26314a";c.fillStyle="#93a0b8";c.font="11px sans-serif";c.lineWidth=1;
 for(let v=0;v<=100;v+=25){const y=T+ph*(1-v/100);
  c.beginPath();c.moveTo(L,y);c.lineTo(L+pw,y);c.stroke();c.fillText(v,8,y+4)}
 DATA.weeks.forEach((w,i)=>{const x=L+pw*(DATA.weeks.length===1?.5:i/(DATA.weeks.length-1));
  c.fillText(w.slice(5).replace("-","/"),x-14,H-10)});
 const list=DATA.etfs.filter(e=>shown.has(e.code));
 list.forEach((e,li)=>{const col=COLORS[DATA.etfs.indexOf(e)%COLORS.length];
  c.strokeStyle=col;c.lineWidth=2.6;c.beginPath();
  e.index.forEach((v,i)=>{const x=L+pw*(e.index.length===1?.5:i/(e.index.length-1)),y=T+ph*(1-v/100);
   i?c.lineTo(x,y):c.moveTo(x,y)});c.stroke();
  e.index.forEach((v,i)=>{const x=L+pw*(e.index.length===1?.5:i/(e.index.length-1)),y=T+ph*(1-v/100);
   c.fillStyle=col;c.beginPath();c.arc(x,y,4,0,7);c.fill()});
  const last=e.index.at(-1),lx=L+pw,ly=T+ph*(1-last/100);
  c.fillStyle=col;c.font="bold 12px sans-serif";c.fillText(e.code,lx-52,ly-8)});
 document.getElementById("legend").innerHTML=list.map(e=>{
  const col=COLORS[DATA.etfs.indexOf(e)%COLORS.length];
  return `<span data-code="${e.code}"><i style="background:${col}"></i>${e.code} ${e.name} ${e.index.at(-1)}</span>`}).join("");
 document.querySelectorAll("#legend span").forEach(s=>s.onclick=()=>{
  shown.delete(s.dataset.code);draw()});
}
addEventListener("resize",draw);

const gp=e=>e.growth_pct.at(-1);
document.getElementById("rankTable").innerHTML=
`<tr><th class="l">排名</th><th class="l">ETF</th><th>聲量指數</th><th class="hideS"></th><th>相對聲量</th><th>成長</th><th class="hideS">貼文/互動</th><th>正/負/中</th></tr>`+
DATA.etfs.map(e=>{const g=gp(e),s=e.sentiment,tot=Math.max(1,s.pos+s.neg+s.neu);
 return `<tr data-code="${e.code}"><td class="l">${e.rank}</td>
 <td class="l"><b>${e.code}</b> ${e.name}<br><span style="color:var(--muted);font-size:12px">${e.type}</span></td>
 <td class="idx">${e.index.at(-1)}</td>
 <td class="hideS"><div class="bar"><i style="width:${e.index.at(-1)}%"></i></div></td>
 <td>${e.rel.at(-1)}</td>
 <td class="${g===null?"flat":g>0?"up":g<0?"down":"flat"}">${g===null?"—":(g>0?"+":"")+g+"%"}</td>
 <td class="hideS">${e.posts_total}（FB ${e.fb_posts}／IG ${e.ig_posts}／Th ${e.th_posts}）/ ${e.eng_total.toLocaleString()}</td>
 <td><div class="sent"><span class="p" style="width:${s.pos/tot*100}%"></span><span class="n" style="width:${s.neg/tot*100}%"></span><span class="u" style="width:${s.neu/tot*100}%"></span></div>
 <span style="font-size:12px;color:var(--muted)">${s.pos}/${s.neg}/${s.neu}</span></td></tr>`}).join("");
document.querySelectorAll("#rankTable tr[data-code]").forEach(tr=>tr.onclick=()=>{
 shown=new Set([tr.dataset.code]);draw();scrollTo({top:0,behavior:"smooth"})});

function sources(key,cls){
 const items=[];
 DATA.etfs.forEach(e=>(e[key]||[]).forEach(s=>items.push({e,s})));
 items.sort((a,b)=>(b.s.date||"").localeCompare(a.s.date||""));
 return items.slice(0,12).map(({e,s})=>`<div class="src ${cls}">
  <b>${e.code} ${e.name}</b>｜${s.summary}<br>
  <span class="meta">${s.author}・${s.date}${s.url?`・<a href="${s.url}" target="_blank" rel="noopener">看貼文</a>`:""}</span></div>`).join("")
  ||'<p class="sub">本期無明顯來源。</p>'}
document.getElementById("posSrc").innerHTML=sources("pos_sources","");
document.getElementById("negSrc").innerHTML=sources("neg_sources","neg");
draw();
</script>
<script>fetch("https://abacus.jasoncameron.dev/hit/coshare-ryanchang1117/voice").catch(()=>{});</script>
</body></html>
"""

if __name__ == "__main__":
    main()

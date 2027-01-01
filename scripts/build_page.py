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
    # --- sentiment score (-1..+1), separate from voice index (formula unchanged) ---
    # LLM per-post scores on representative sources; intensity = engagement-weighted
    # mean of scored pos (score>0) / neg (score<0) sources, weight=1+engagement
    # (engagement unknown in backfill -> weight 1, i.e. per-post equal weight).
    # score = (pos*pos_intensity + neg*neg_intensity) / (pos+neg+neu), neu = 0.
    # Counts are cumulative classified sampled posts (not past-month only).
    def intensity(sources, sign, default):
        pts = [(x["score"], 1 + x.get("engagement", 0)) for x in sources
               if isinstance(x.get("score"), (int, float)) and x["score"] * sign > 0]
        if not pts:
            return default, 0
        return sum(v * w for v, w in pts) / sum(w for _, w in pts), len(pts)
    for e in etfs:
        c = e.get("sentiment", {"pos": 0, "neg": 0, "neu": 0})
        n = c.get("pos", 0) + c.get("neg", 0) + c.get("neu", 0)
        pos_i, pos_scored = intensity(e.get("pos_sources", []), 1, 0.5)
        neg_i, neg_scored = intensity(e.get("neg_sources", []), -1, -0.5)
        score = None if n == 0 else round(
            (c.get("pos", 0) * pos_i + c.get("neg", 0) * neg_i) / n, 2)
        if score is None:
            label = "無樣本"
        elif c.get("pos", 0) and c.get("neg", 0) and \
                min(c["pos"], c["neg"]) / max(c["pos"], c["neg"]) >= 0.4 and n >= 10:
            label = "熱議分歧"
        elif score >= 0.25:
            label = "熱議買進"
        elif score > 0.1:
            label = "偏多"
        elif score <= -0.25:
            label = "熱議抱怨"
        elif score < -0.1:
            label = "偏空"
        else:
            label = "中性"
        e["sent_score"] = {"score": score, "label": label, "n": n,
                           "pos": c.get("pos", 0), "neg": c.get("neg", 0),
                           "neu": c.get("neu", 0),
                           "scored_sources": pos_scored + neg_scored}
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
<meta property="og:description" content="中信投信全部ETF的FB／IG／Threads 社群聲量趨勢、排名、情緒分數（-1~+1）與正負聲量來源，每日早上 6:00 更新">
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
.sscore{font-weight:900;font-size:16px}
.spos{color:var(--pos)}.sneg{color:var(--neg)}.sneu{color:var(--muted)}
.slabel{font-size:11.5px;font-weight:700}
.dbar{position:relative;height:7px;background:#0f1420;border-radius:99px;min-width:64px;margin-top:4px}
.dbar:before{content:"";position:absolute;left:50%;top:-2px;bottom:-2px;width:1px;background:#5a6a86}
.dbar i{position:absolute;top:0;height:100%;border-radius:99px}
.badge{display:inline-block;padding:0 7px;border-radius:99px;font-size:12px;font-weight:800;background:rgba(55,214,122,.15);color:var(--pos)}
.badge.neg{background:rgba(255,107,107,.15);color:var(--neg)}
.badge.neu{background:rgba(147,160,184,.15);color:var(--muted)}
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

<div class="card"><h2>情緒速覽（-1 抱怨 ～ +1 買進，與聲量分開看）</h2>
<p class="sub" id="sentSummary" style="margin:0"></p></div>

<div class="card"><h2>聲量排名（過去一個月）＋情緒分數</h2>
<div style="overflow-x:auto"><table id="rankTable"></table></div></div>

<div class="grid2">
<div class="card"><h2>🟢 正面聲量來源（熱議買進）</h2><div id="posSrc"></div></div>
<div class="card"><h2>🔴 負面聲量來源（熱議抱怨）</h2><div id="negSrc"></div></div>
</div>

<p class="sub">方法：每日早上 6:00 在 Facebook、Instagram、Threads 逐檔搜尋代碼＋名稱，只計上次更新後新發的貼文並累加進當前週桶（週五起算），統計抽樣貼文數與互動量（讚＋留言），三平台合併、以過去一個月（最近四個週桶合計）為統計期間計算聲量指數，逐篇判斷正面／負面／中性，排名表列平台別貼文數。各平台不公開全站總量，本指數為抽樣相對聲量，適合看排名與趨勢；零聲量代表抽樣未找到相關討論。圖片型貼文會點開確認內容再判斷是否相關。搜尋限流時未完成的檔不會以 0 計入新貼文，當日回報會註明，待下次補齊。ETF 清單依中信投信官網 ETF 總覽。以上為社群聲量研究整理，不構成投資建議。</p>
<p class="sub">情緒分數（2027-01-02 新增，與聲量指數分開呈現、不混入指數公式）：LLM 逐篇評分 -1.0～+1.0（&gt;0.1 正面、&lt;-0.1 負面、其間中性；反諷、業配、單純轉貼配息資訊判中性或依文意，不因出現「買」字就判正面；圖片型貼文點開確認）。聚合＝（正面篇數×正面代表貼文互動加權平均分＋負面篇數×負面代表貼文互動加權平均分）÷已分類總篇數，中性以 0 計；權重＝1＋互動量（讚＋留言），既有貼文回評時逐篇互動多未保存、未知者權重 1（即篇數加權），僅巴逆逆 00955 貼文有已知互動約 4,900 而主導該檔分數。情緒樣本為累計已分類抽樣貼文（欄位標 n），與聲量指數的過去一個月期間不同；採樣非站台總量、LLM 評分主觀、樣本小（n&lt;10）或單篇高互動主導時慎讀。聲量高但情緒近 0 或負（熱議分歧／抱怨）通常是事件訊號，請看下方正負來源具名內容。</p>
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
function sentCell(e){
 const ss=e.sent_score||{score:null,label:"無樣本",n:0};
 if(ss.score===null)return `<span class="sneu">—</span><br><span class="slabel sneu">無樣本</span>`;
 const v=ss.score,cls=v>0.1?"spos":v<-0.1?"sneg":"sneu";
 const w=Math.min(50,Math.abs(v)*50),left=v>=0?50:50-w;
 const col=v>0.1?"var(--pos)":v<-0.1?"var(--neg)":"#5a6a86";
 return `<span class="sscore ${cls}">${v>0?"+":""}${v.toFixed(2)}</span> <span class="slabel ${cls}">${ss.label}</span>`+
  `<div class="dbar"><i style="left:${left}%;width:${w}%;background:${col}"></i></div>`+
  `<span style="font-size:11.5px;color:var(--muted)">n=${ss.n}${ss.n<10?"・樣本小":""}</span>`}
(function(){
 const big=DATA.etfs.filter(e=>e.sent_score&&e.sent_score.n>=10);
 const byScore=[...big].sort((a,b)=>b.sent_score.score-a.sent_score.score);
 const top=DATA.etfs[0],fmt=e=>`${e.code} ${e.name} <b class="${e.sent_score.score>0.1?"spos":e.sent_score.score<-0.1?"sneg":"sneu"}">${e.sent_score.score>0?"+":""}${e.sent_score.score.toFixed(2)}</b>（${e.sent_score.label}，n=${e.sent_score.n}）`;
 document.getElementById("sentSummary").innerHTML=big.length?
  `樣本 n≥10 中最偏多：${fmt(byScore[0])}；最偏空：${fmt(byScore.at(-1))}。`+
  `聲量第一 ${top.code} ${top.name}（指數 ${top.index.at(-1)}）情緒 <b class="sneu">${top.sent_score.score>0?"+":""}${top.sent_score.score.toFixed(2)}</b>（${top.sent_score.label}，n=${top.sent_score.n}）`+
  (Math.abs(top.sent_score.score)<=0.1?"——聲量熱但情緒分歧，買進與抱怨同時存在，勿只看聲量。":"。")+
  `情緒為累計抽樣貼文 LLM 評分（主觀、非站台總量），不混入聲量指數公式。`
  :"情緒樣本累積中。";
})();
document.getElementById("rankTable").innerHTML=
`<tr><th class="l">排名</th><th class="l">ETF</th><th>聲量指數</th><th>情緒分數</th><th class="hideS"></th><th>相對聲量</th><th>成長</th><th class="hideS">貼文/互動</th><th>正/負/中</th></tr>`+
DATA.etfs.map(e=>{const g=gp(e),s=e.sentiment,tot=Math.max(1,s.pos+s.neg+s.neu);
 return `<tr data-code="${e.code}"><td class="l">${e.rank}</td>
 <td class="l"><b>${e.code}</b> ${e.name}<br><span style="color:var(--muted);font-size:12px">${e.type}</span></td>
 <td class="idx">${e.index.at(-1)}</td>
 <td>${sentCell(e)}</td>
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
  <b>${e.code} ${e.name}</b>${typeof s.score==="number"?` <span class="badge ${s.score>0.1?"":s.score<-0.1?"neg":"neu"}">${s.score>0?"+":""}${s.score.toFixed(2)}</span>`:""}｜${s.summary}${s.reason?`<br><span class="meta">評分理由：${s.reason}</span>`:""}<br>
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

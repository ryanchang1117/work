/* GoShare 資料新鮮度標記（分頁內頁首小字）
   讀輕量 freshness.json（scripts/update_freshness.py 產生），
   在頁首顯示本頁資料日期，過期變黃、明顯過期變紅。
   首頁不顯示（2027-01-02 Chang：首頁保持視覺乾淨，標記放分頁內）。 */
(function () {
  if (document.getElementById("freshness-badge")) return;
  var page = location.pathname.split("/").pop() || "index.html";
  fetch("freshness.json", { cache: "no-cache" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var p = (d.pages || {})[page];
      if (!p || !p.date) return;
      var th = (d.thresholds || {})[p.freq];
      var now = new Date();
      var today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
      var age = Math.round((today - Date.parse(p.date + "T00:00:00Z")) / 864e5);
      var state = "";
      if (th && age > th[1]) state = "stale";
      else if (th && age > th[0]) state = "warn";
      var FREQ = { daily: "每日更新", weekday: "交易日更新", weekly: "每週更新",
                   monthly: "每月更新", event: "活動日期" };
      var label = p.freq === "event" ? "活動日期 " + p.date.replace(/-/g, "/")
                : p.freq === "monthly" ? "資料期間 " + (p.label || p.date)
                : "資料日期 " + p.date.replace(/-/g, "/");
      if (state === "warn") label += "・該更新了";
      if (state === "stale") label += "・明顯過期";
      var bar = document.createElement("div");
      bar.id = "freshness-badge";
      bar.title = label + (FREQ[p.freq] ? "（" + FREQ[p.freq] + "）" : "") +
                  (age >= 0 && p.freq !== "event" ? "，已 " + age + " 天" : "");
      bar.style.cssText = "text-align:right;padding:6px 12px 0;font-size:11px;" +
        "line-height:1.4;font-variant-numeric:tabular-nums;position:relative;z-index:5";
      var pill = document.createElement("span");
      pill.textContent = label;
      pill.style.cssText = "display:inline-block;padding:1px 8px;border-radius:99px;" +
        (state === "warn" ? "background:#ffd60a;color:#1a1400;font-weight:700"
         : state === "stale" ? "background:#d92b2b;color:#fff;font-weight:700"
         : "color:inherit;opacity:.55");
      bar.appendChild(pill);
      document.body.insertBefore(bar, document.body.firstChild);
    })
    .catch(function () {});
})();

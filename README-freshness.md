# GoShare 資料新鮮度標記

**首頁不顯示**（2027-01-02 Chang：首頁保持視覺乾淨）。
標記加在**各分頁內頁首小字**：顯示該頁**資料日期**（月資料顯示資料期間 `2026/11`），
過期自動變色：黃底＝該更新了，紅底＝明顯過期。活動頁顯示活動日期不變色，
熱血搶答王不標日期。共用腳本 `freshness-badge.js` 讀 `freshness.json` 注入頁首。

## 門檻（依更新頻率，age 為資料日期距今天數）

| 頻率 | 意義 | 黃 | 紅 |
|---|---|---|---|
| `daily` | 每日更新 | >2 天 | >4 天 |
| `weekday` | 交易日更新（雷達、外資、借貸、債券行情） | >3 天 | >5 天 |
| `weekly` | 每週更新／每週檢查（行事曆、基金持股、Level UP） | >9 天 | >16 天 |
| `monthly` | 月資料（公會規模／下單／全權委託、PCE、市場規模、績效風險） | >45 天 | >75 天 |
| `event` | 活動日期（聚餐邀請） | 不變色 | 不變色 |
| `static` | 不標日期（熱血搶答王） | — | — |

`weekday` 比 `daily` 寬一天，是為了週五資料到週一已 3 天不誤報；
`monthly` 用 45/75 天，是因為月資料本身就落後約一個月
（例：2026/11 期資料 12 月底才齊，1 月中前不該亮黃燈）。
Level UP 的日期是**最新一篇的發佈日**，假期沒出刊就會變黃／紅，這是刻意的誠實呈現。

## 資料來源：freshness.json（輕量 manifest）

各分頁只抓一份 `freshness.json`（約 2.6KB，`cache:"no-cache"`），
**不抓各頁的重檔**。門檻表也放在 `freshness.json` 裡，
`freshness-badge.js` 直接讀，不會和產生腳本脫節。
`update_freshness.py` 會順便檢查每頁有沒有掛 `freshness-badge.js`，
被重建洗掉的自動補回（補了的頁面要連同 freshness.json 一起推）。

`freshness.json` 由 `scripts/update_freshness.py` 產生：
它讀各頁 data 檔的 `updated` 欄（只讀檔頭 16KB）、清單型資料的最新 `date`、
或頁面內嵌日期，統一正規化成 ISO 日期＋顯示標籤。

## 每個 cron／建置更新頁面時要做的事

1. 更新該頁的 html／data 檔（照原本流程）。
2. 跑 `python3 scripts/update_freshness.py`（在 repo 根目錄 checkout 內）。
3. 推送時把 `freshness.json` 一起推（只推自己這次的檔案＋freshness.json；
   推送前先對齊 remote head，併發任務可能已更新其他頁的日期，
   若 freshness.json 衝突，重跑腳本以最新 checkout 為準再推）。

忘了跑也不會壞：分頁照樣顯示舊日期並變黃／紅，正好提醒該補更新；
但日期會停在上次產生 manifest 的那天，所以請養成一起推的習慣。

## 新增一頁時

1. 在 `scripts/update_freshness.py` 的 `PAGES` 加一列：
   頁面檔名 →（頻率，日期來源）。來源種類見腳本開頭註解
   （`updated`／`listdate`／`csvperiod`／`htmlmax`／`htmlre`／`manual`／`none`）。
   新頁的 data 檔請盡量在檔頭放 `"updated":"YYYY-MM-DD"`，就能直接用 `updated` 來源。
2. 跑 `python3 scripts/update_freshness.py`，確認輸出有新頁且日期正確。
3. 首頁 `index.html` 的 `APPS` 加圖示時不用改新鮮度程式碼；
   分頁頁首標記以頁面檔名自動對應 `freshness.json` 的 key，
   腳本標籤由 `update_freshness.py` 自動注入新頁。
4. 連同其他 plumbing（圖示、未讀徽章、點擊計數、登入、17:00 點擊報告清單）
   一起推送 `index.html`＋`freshness.json`，並更新首頁連結版本號 `?v=` 讓手機拿到新版。

## 改門檻

改 `scripts/update_freshness.py` 的 `THRESHOLDS`，重跑腳本、推 `freshness.json` 即可，
頁面不用改版。

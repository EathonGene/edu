# edu.hawkvents.com 網站維護說明

國小數學練習卷網站。所有網頁共用左側選單，並自動產生 sitemap 給 Google 收錄。

- 網址：https://edu.hawkvents.com/
- 託管：Cloudflare Workers（靜態資源，Worker 名稱 `mute-smoke-d736`）
- 網域：`hawkvents.com`（在 Cloudflare 購買與管理）
- 程式碼備份：https://github.com/EathonGene/edu

---

## 一、資料夾結構

```
edu\
├─ update-site.bat        ← 雙擊執行：自動整理網頁、產生選單與 sitemap
├─ note.md                ← 本說明
├─ index.html             ← 首頁（網頁清單自動填入，不用手動改）
├─ robots.txt             ← 自動產生
├─ sitemap.xml            ← 自動產生
├─ assets\
│   ├─ nav.js             ← 左側選單的樣式與功能
│   └─ nav-data.js        ← 選單資料（自動產生，不要手動改）
├─ tools\
│   └─ build_site.py      ← 掃描網頁的程式
└─ math\                  ← 數學網頁放這裡
    ├─ g1-add-sub-20.html
    └─ g2-times-compare.html
```

`CNAME`、`.nojekyll`、`.github\` 是原本給 GitHub Pages 用的，目前用不到，留著也不影響。

---

## 二、新增或修改網頁（日常流程）

1. 把新網頁放進 `math` 資料夾。檔名建議用英文小寫與連字號，例如 `g3-fraction.html`，網址會是 `https://edu.hawkvents.com/math/g3-fraction`。
2. 雙擊 `update-site.bat`，看到「完成：N 個網頁」後按任意鍵關閉。
3. 到 Cloudflare 上傳（見第四節）。
4. （建議）打開新網頁，把自動填入的 description 改成一句介紹。

`update-site.bat` 會自動幫每個網頁補上缺少的設定，已經寫好的不會被改動：

| 項目 | 自動補上的內容 |
|---|---|
| 選單 script | 在 `</body>` 前加入 `nav-data.js` 與 `nav.js` |
| 分類 `edu:category` | 依標題判斷年級，例如「三年級數學」；沒有年級就用「數學」 |
| 排序 `edu:order` | 排在目前所有網頁的最後面 |
| canonical 網址 | 依檔名產生，網址不帶 `.html`；舊的錯誤網址會自動更正 |
| description | 暫時用網頁標題代替 |

---

## 三、網頁 `<head>` 可用的設定

放在 `<title>` 下面，全部都是選填。

```html
<meta name="description" content="一句話介紹，會顯示在 Google 搜尋結果">
<meta name="edu:menu" content="選單上顯示的短名稱">
<meta name="edu:category" content="一年級數學">
<meta name="edu:order" content="10">
<meta name="robots" content="noindex">
```

- `edu:menu`：沒寫的話，選單會顯示完整的 `<title>`。
- `edu:category`：同分類的網頁會在選單中排在一起。
- `edu:order`：數字小的排前面。想把網頁插在兩頁之間，例如 10 和 20 之間，就填 15。
- `robots noindex`：這個網頁不會出現在選單、首頁和 sitemap（適合測試中的網頁）。

**新增其他科目資料夾**：打開 `tools\build_site.py`，找到這一行並加上新的資料夾：

```python
FOLDER_CATEGORY = {"math": "數學", "chinese": "國語"}
```

---

## 四、上傳到 Cloudflare

1. 登入 https://dash.cloudflare.com
2. 左側「運算」→「Workers 和 Pages」→ 點 `mute-smoke-d736`
3. 右上角「新部署」→ 上傳整個 `edu` 資料夾
4. 等一兩分鐘後打開 https://edu.hawkvents.com/ 確認

如果電腦有安裝 Node.js，也可以在 `edu` 資料夾用指令上傳（第一次會要求登入 Cloudflare）：

```
npx wrangler deploy --assets . --name mute-smoke-d736 --compatibility-date 2026-12-01
```

用指令上傳時，`.assetsignore` 裡列出的檔案（`tools`、`update-site.bat`、`note.md` 等）不會被放上網站。用網頁拖曳上傳則會全部上傳，這些檔案雖然不影響網站運作，但別人知道網址就能看到，不想公開的話上傳前可以先把它們移出資料夾。

---

## 五、網域與 Google 設定（已完成或只需做一次）

**自訂網域**：Worker 概觀頁 →「網域」卡片 →「自訂網域」→ 新增 `edu.hawkvents.com`。Cloudflare 會自動建立 DNS 與 HTTPS。

**Google Search Console**：

1. https://search.google.com/search-console → 新增資源 →「網域」→ `hawkvents.com`
2. 用 Cloudflare 自動驗證，或把 TXT 記錄貼到 Cloudflare DNS
3. 左側「Sitemap」→ 提交 `https://edu.hawkvents.com/sitemap.xml`

之後不用再重新提交，Google 會定期讀取 sitemap。網頁有更新時，sitemap 的日期會自動跟著更新。

---

## 六、第一次在新電腦上使用

1. 到 https://www.python.org/downloads/ 下載並安裝 Python
2. 安裝第一個畫面**一定要勾選「Add python.exe to PATH」**
3. 之後雙擊 `update-site.bat` 即可

---

## 七、常見問題

**雙擊 bat 出現「'python' 不是內部或外部命令」**
安裝 Python 時沒勾選 Add to PATH。重新執行安裝檔，選 Modify 或解除安裝後重裝並勾選。

**Windows 跳出「Windows 已保護您的電腦」**
點「其他資訊」→「仍要執行」。

**新網頁沒出現在選單**
確認有先執行 `update-site.bat`，而且上傳的是整個資料夾（包含 `assets\nav-data.js`）。瀏覽器可按 Ctrl + F5 強制重新整理。

**網址的 `.html` 不見了**
這是 Cloudflare 的正常行為，`/math/xxx.html` 會自動轉到 `/math/xxx`，sitemap 也用不帶 `.html` 的網址。

**列印時會不會印到選單？**
不會，列印時選單會自動隱藏。

---
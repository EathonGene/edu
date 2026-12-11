#!/usr/bin/env python3
"""
掃描網站內所有 .html，自動產生：
  1. sitemap.xml          給 Google 爬蟲
  2. robots.txt           指向 sitemap
  3. assets/nav-data.js   左側共用選單的資料
  4. index.html 首頁清單  （取代 <!--PAGES-START--> 與 <!--PAGES-END--> 之間的內容）

每個網頁在 <head> 內可用這些 meta 控制選單：
  <title>…</title>                               選單預設名稱
  <meta name="edu:menu" content="短名稱">         選單顯示名稱（選填，優先於 title）
  <meta name="edu:category" content="一年級數學">  選單分類（選填，預設「其他」）
  <meta name="edu:order" content="10">            排序，數字小的在前（選填）
  <meta name="description" content="…">           首頁卡片說明與 Google 摘要
  <meta name="robots" content="noindex">          不放進 sitemap 與選單

用法：python tools/build_site.py [網站根目錄]
"""
import json, re, subprocess, sys
from datetime import datetime, timezone
from html import escape as h, unescape
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape as x

SITE = "https://edu.hawkvents.com"
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", "assets", "tools", "node_modules"}
SKIP_FILES = {"404.html"}


def get_meta(html, name):
    for tag in re.findall(r"<meta\b[^>]*>", html, re.I):
        if re.search(rf"""name\s*=\s*["']{re.escape(name)}["']""", tag, re.I):
            m = re.search(r"""content\s*=\s*["']([^"']*)["']""", tag, re.I)
            if m:
                return unescape(m.group(1)).strip()
    return None


def get_title(html, fallback):
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    return unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else fallback


def lastmod(f):
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(f)],
                             cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if out:
            return out
    except FileNotFoundError:
        pass
    return datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d")


def url_path(rel):
    p = rel.as_posix()
    if p == "index.html":
        return "/"
    if rel.name == "index.html":
        return "/" + rel.parent.as_posix() + "/"
    # Cloudflare 會把 /xxx.html 自動轉址到 /xxx，所以網址一律不帶 .html
    return "/" + p[:-len(".html")]


# ---------- 自動補齊每個網頁需要的 meta 與 script ----------
FOLDER_CATEGORY = {"math": "數學"}   # 資料夾 → 預設分類（可自行增加，例如 "chinese": "國語"）
NAV_SCRIPTS = ('<script src="/assets/nav-data.js" defer></script>\n'
               '<script src="/assets/nav.js" defer></script>\n')


def guess_category(rel, title):
    base = FOLDER_CATEGORY.get(rel.parts[0], "其他") if len(rel.parts) > 1 else "其他"
    m = re.search(r"([一二三四五六])年級", title)
    return f"{m.group(1)}年級{base}" if m and base != "其他" else base


def prepare_page(f, rel, html, next_order):
    """回傳 (新 html, 做了哪些修改, 是否用掉一個排序號碼)"""
    nl = "\r\n" if "\r\n" in html else "\n"
    changes, used_order = [], False
    title = get_title(html, rel.stem)
    add = []
    if get_meta(html, "description") is None:
        add.append(f'<meta name="description" content="{h(title)}">')
        changes.append("description（暫用標題，建議改成一句介紹）")
    if get_meta(html, "edu:category") is None:
        cat = guess_category(rel, title)
        add.append(f'<meta name="edu:category" content="{h(cat)}">')
        changes.append(f"分類：{cat}")
    if get_meta(html, "edu:order") is None:
        add.append(f'<meta name="edu:order" content="{next_order}">')
        changes.append(f"排序：{next_order}")
        used_order = True

    canonical = f'<link rel="canonical" href="{SITE}{quote(url_path(rel))}">'
    m = re.search(r"<link\b[^>]*rel\s*=\s*[\"']canonical[\"'][^>]*>", html, re.I)
    if m is None:
        add.append(canonical)
        changes.append("canonical")
    elif m.group(0) != canonical:
        html = html[:m.start()] + canonical + html[m.end():]
        changes.append("canonical 已更正")

    if add:
        t = re.search(r"</title>", html, re.I)          # 第一個 </title> 才是 <head> 裡的
        pos = t.end() if t else html.lower().find("<head>") + len("<head>")
        html = html[:pos] + nl + nl.join("  " + a for a in add) + html[pos:]

    if "/assets/nav.js" not in html:
        i = html.lower().rfind("</body>")              # 最後一個 </body> 才是真的（前面可能在 JS 字串裡）
        if i != -1:
            html = html[:i] + NAV_SCRIPTS.replace("\n", nl) + html[i:]
            changes.append("選單 script")
    return html, changes, used_order


files = []
for f in sorted(ROOT.rglob("*.html")):
    rel = f.relative_to(ROOT)
    if rel.name in SKIP_FILES or any(part in SKIP_DIRS for part in rel.parts[:-1]):
        continue
    html = f.read_text(encoding="utf-8", errors="ignore")
    if "noindex" in (get_meta(html, "robots") or "").lower():
        continue
    files.append((f, rel, html))

orders = [int(o) for _, _, x in files if (o := get_meta(x, "edu:order")) and o.lstrip("-").isdigit()]
next_order = (max(orders) // 10 + 1) * 10 if orders else 10

pages = []
for f, rel, html in files:
    if rel.as_posix() != "index.html":
        html, changes, used = prepare_page(f, rel, html, next_order)
        if changes:
            f.write_text(html, encoding="utf-8", newline="")
            print(f"已自動補上 {rel.as_posix()}：" + "、".join(changes))
        if used:
            next_order += 10
    order = get_meta(html, "edu:order")
    pages.append({
        "path": url_path(rel),
        "title": get_meta(html, "edu:menu") or get_title(html, rel.stem),
        "category": get_meta(html, "edu:category") or "其他",
        "description": get_meta(html, "description") or "",
        "order": int(order) if order and order.lstrip("-").isdigit() else 999,
        "lastmod": lastmod(f),
    })

pages.sort(key=lambda p: (p["order"], p["path"]))

# 1. sitemap.xml
entries = "\n".join(
    f"  <url>\n    <loc>{x(SITE + quote(p['path']))}</loc>\n    <lastmod>{p['lastmod']}</lastmod>\n  </url>"
    for p in pages)
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    f"{entries}\n</urlset>\n", encoding="utf-8")

# 2. robots.txt
(ROOT / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")

# 3. 選單資料
menu = [{k: p[k] for k in ("path", "title", "category")} for p in pages]
(ROOT / "assets").mkdir(exist_ok=True)
(ROOT / "assets" / "nav-data.js").write_text(
    "/* 自動產生，請勿手動修改：python tools/build_site.py */\n"
    f"window.EDU_PAGES = {json.dumps(menu, ensure_ascii=False, indent=2)};\n", encoding="utf-8")

# 4. 首頁靜態清單（純 HTML 連結，爬蟲不必執行 JS 也看得到）
index = ROOT / "index.html"
if index.exists():
    groups = {}
    for p in pages:
        if p["path"] != "/":
            groups.setdefault(p["category"], []).append(p)
    parts = []
    for cat, items in groups.items():
        parts.append(f'<section>\n<h2>{h(cat)}</h2>\n<ul class="page-list">')
        for p in items:
            parts.append(f'<li><a href="{h(p["path"])}"><strong>{h(p["title"])}</strong>'
                         f'<span>{h(p["description"])}</span></a></li>')
        parts.append("</ul>\n</section>")
    block = "<!--PAGES-START-->\n" + "\n".join(parts) + "\n<!--PAGES-END-->"
    text = index.read_text(encoding="utf-8")
    index.write_text(re.sub(r"<!--PAGES-START-->.*?<!--PAGES-END-->", lambda _: block, text, flags=re.S),
                     encoding="utf-8")

print(f"完成：{len(pages)} 個網頁")
for p in pages:
    print(f"  [{p['category']}] {p['title']}  ->  {SITE}{p['path']}  ({p['lastmod']})")

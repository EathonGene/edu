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
    return "/" + p


pages = []
for f in sorted(ROOT.rglob("*.html")):
    rel = f.relative_to(ROOT)
    if rel.name in SKIP_FILES or any(part in SKIP_DIRS for part in rel.parts[:-1]):
        continue
    html = f.read_text(encoding="utf-8", errors="ignore")
    if "noindex" in (get_meta(html, "robots") or "").lower():
        continue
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

"""把 site/ 组装成可发布的静态站点，输出目录不入库。
用法：python scripts/build_site.py _site                   # GitHub Pages（主地址）
      SITE_MIRROR=1 python scripts/build_site.py <目录>      # 自有域名镜像，给百度收录

主地址是 GitHub Pages。GitHub 屏蔽百度爬虫，所以在 sysuppt.gaden1nd.cn 另放一份：
镜像每页声明自己为正式地址（百度只认它），并对 Google、必应声明 noindex，避免和主地址抢。

- index.html：直接写入统计和全部卡片，搜索引擎不执行 JS 也能读到；app.js 加载后接管筛选。
- t/<编号>/index.html：每个模板一个静态页，带独立标题、描述、分享卡片和结构化数据。
- sitemap.xml：首页加全部模板页。
数据来自 site/data.json（先运行 build_index.py）。"""
import html, json, pathlib, re, shutil, sys
from common import ROOT

import os
MIRROR = os.environ.get("SITE_MIRROR") == "1"
BASE = "https://sysuppt.gaden1nd.cn/" if MIRROR else "https://gad-en1nd.github.io/sysu-slide-templates/"
REPO = "https://github.com/gad-en1nd/sysu-slide-templates"
SITE = "中山大学演示模板库"
# 搜索引擎站长工具的所有权验证标记，只写在首页；删掉会导致验证失效
VERIFY = {
    "baidu-site-verification": "",  # 百度搜索资源平台
} if MIRROR else {
    "google-site-verification": "x2XmZN69IVKYLPVO2P2kLBHQ53_sLmg8YOWzwOfGC6U",
    "msvalidate.01": "9EEC0C9A2D82FE4D61A0036E08D1D9C1",  # 必应
}
# 镜像不让 Google、必应收录（它们收主地址）
ROBOTS = '\n<meta name="googlebot" content="noindex">\n<meta name="bingbot" content="noindex">' if MIRROR else ""
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def date_of(m):
    hit = re.search(r"\d{4}-\d{2}-\d{2}", str(m.get("verified") or ""))
    return hit.group(0) if hit else str(m["added"])


def head(title, desc, url, image, ld, prefix="", extra=""):
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE}">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(image)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{prefix}style.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>""" + ROBOTS + extra


def main(out):
    out = pathlib.Path(out).resolve()
    data = json.loads((ROOT / "site/data.json").read_text(encoding="utf-8"))
    L, items = data["labels"], data["items"]
    groups = L["groups"]
    rank = list(L["official"])
    gidx = lambda m: next(i for i, g in enumerate(groups) if m["unit_type"] in g["types"])
    items.sort(key=lambda m: (gidx(m), rank.index(m["official"]), -(m.get("stars") or 0)))
    cats = lambda m: "、".join(L["category"][c] for c in m["category"])

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for f in ("app.js", "style.css", "data.json"):
        shutil.copy(ROOT / "site" / f, out / f)
    for m in items:
        for p in m["preview"].values():
            (out / p).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / p, out / p)

    # ---------- 首页 ----------
    units = len({m["unit"] for m in items})
    n_off = sum(m["official"] == "official" for m in items)
    updated = max(date_of(m) for m in items)
    stats = "".join(f"<li><b>{e(v)}</b><span>{k}</span></li>"
                    for v, k in [(len(items), "模板"), (units, "单位"), (n_off, "官方发布"), (updated, "最近更新")])

    def card(m):
        tags = [f'<span class="tag"><span class="dot o-{e(m["official"])}">{e(L["official"][m["official"]])}</span></span>']
        tags += [f'<span class="tag">{e(L["category"][c])}</span>' for c in m["category"]]
        tags.append(f'<span class="tag">{e(L["format"][m["format"]])}</span>')
        if m.get("archive"):
            tags.append('<span class="tag">可下载</span>')
        star = f" · ★{m['stars']}" if m.get("stars") is not None else ""
        return f"""
      <a class="card" href="t/{e(m['id'])}/" data-id="{e(m['id'])}">
        <div class="thumb"><img loading="lazy" src="{e(m['preview']['thumb'])}" alt="{e(m['name'])} 封面"></div>
        <div class="meta">
          <h3 title="{e(m['name'])}">{e(m['name'])}</h3>
          <div class="unit">{e(m['unit'])}{star}</div>
          <div class="tags">{''.join(tags)}</div>
        </div>
      </a>"""

    title = "中山大学 PPT 模板 · 答辩、开题、校庆、Beamer 模板索引 | " + SITE
    desc = (f"收录中山大学及所属学院、附属医院的 PPT、Beamer、Typst 演示模板 {len(items)} 套，"
            f"覆盖毕业答辩、开题、学术汇报、课程与校庆，可按单位、来源、用途、格式筛选，标注来源与获取方式。")
    cover0 = next((m for m in items if m["id"] == "sysu-newterm-2026"), items[0])["preview"]["cover"]
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": SITE, "url": BASE,
          "description": desc, "inLanguage": "zh-CN",
          "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE},
          "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
              {"@type": "ListItem", "position": i + 1, "url": f"{BASE}t/{m['id']}/", "name": m["name"]}
              for i, m in enumerate(items)]}}
    page = (ROOT / "site/index.html").read_text(encoding="utf-8")
    page = re.sub(r"<head>.*?</head>", lambda _: "<head>\n" + head(title, desc, BASE, BASE + cover0, ld, extra="".join(f'\n<meta name="{k}" content="{e(v)}">' for k, v in VERIFY.items() if v)) + "\n</head>",
                  page, count=1, flags=re.S)
    page = page.replace('<ul class="stats" id="stats"></ul>', f'<ul class="stats" id="stats">{stats}</ul>', 1)
    page = page.replace('<span id="count"></span>', f'<span id="count">共 {len(items)} 个模板</span>', 1)
    page = page.replace('aria-live="polite"></section>',
                        'aria-live="polite">' + "".join(card(m) for m in items) + "\n  </section>", 1)
    assert page.count('class="card"') == len(items), "site/index.html 结构变了，卡片没写进去"
    (out / "index.html").write_text(page, encoding="utf-8")

    # ---------- 每个模板一页 ----------
    for m in items:
        url = f"{BASE}t/{m['id']}/"
        pub = f"（{m['publisher']}）" if m.get("publisher") else ""
        desc = (f"{m['name']}：{m['unit']}的{cats(m)} {L['format'][m['format']]} 模板，来源为{L['official'][m['official']]}"
                + (f"，发布方为{m['publisher']}" if m.get("publisher") else "")
                + f"，获取方式为{L['get'][m['get']]}" + (f"：{m['get_note']}" if m.get("get_note") else "") + "。")
        if m.get("archive"):
            desc += "本站存档了原始文件，可直接下载。"
        if len(desc) > 150:
            desc = desc[:149] + "…"
        title = f"{m['name']} · {m['unit']} {cats(m)} {L['format'][m['format']]} 模板 | {SITE}"
        img = BASE + m["preview"]["cover"]
        ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": m["name"], "url": url,
               "description": desc, "inLanguage": "zh-CN", "image": img,
               "creator": {"@type": "Organization", "name": m.get("publisher") or m["unit"]},
               "genre": cats(m), "encodingFormat": L["format"][m["format"]],
               **({"datePublished": str(m["published"])} if m.get("published") else {}),
               "dateModified": date_of(m), "sameAs": m["links"]["page"]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": SITE, "item": BASE},
                  {"@type": "ListItem", "position": 2, "name": m["name"], "item": url}]}]
        Lk = m["links"]
        links = [f'<a href="{e(Lk["page"])}" rel="noopener">来源页面</a>']
        if Lk.get("download"):
            links.append(f'<a href="{e(Lk["download"])}" rel="noopener">直接下载</a>')
        links += [f'<a href="{e(u)}" rel="noopener">镜像 {i + 1}</a>' for i, u in enumerate(Lk.get("mirrors") or [])]
        links.append(f'<a href="{REPO}/tree/main/templates/{e(m["id"])}">记录页</a>')
        rows = [("编号", f"<code>{e(m['id'])}</code>"), ("单位", e(m["unit"])),
                ("来源", f'<span class="dot o-{e(m["official"])}">{e(L["official"][m["official"]])}</span>{e(pub)}'),
                ("用途", e(cats(m))),
                ("格式", e(L["format"][m["format"]]) + (f" · {e(m['aspect'])}" if m.get("aspect") not in (None, "unknown") else ""))]
        if m.get("colors"):
            rows.append(("配色", e("、".join(m["colors"]))))
        rows.append(("获取", e(L["get"][m["get"]]) + (f"：{e(m['get_note'])}" if m.get("get_note") else "")))
        rows.append(("许可", e("未声明" if m["license"] == "unknown" else m["license"])
                     + (f"（{e(m['license_note'])}）" if m.get("license_note") else "")))
        if m.get("published"):
            rows.append(("发布", e(m["published"])))
        if m.get("notes"):
            rows.append(("备注", e(m["notes"])))
        rows.append(("链接", f'<span class="links">{"".join(links)}</span>'))
        if m.get("archive"):
            rows.append(("存档", "<br>".join(f'<a href="{e(a["url"])}">{e(a["label"])}</a><span class="size">{round(a["bytes"] / 1048576)} MB</span>'
                                             for a in m["archive"])))
        imgs = f'<h2>封面</h2><img src="../../{e(m["preview"]["cover"])}" alt="{e(m["name"])} 封面">'
        if m["preview"].get("pages"):
            imgs += f'<h2>内页</h2><img loading="lazy" src="../../{e(m["preview"]["pages"])}" alt="{e(m["name"])} 内页">'
        dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
        doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
{head(title, desc, url, img, ld, "../../")}
</head>
<body>
<header class="slim">
  <div class="wrap">
    <a class="home" href="../../">{SITE}</a>
  </div>
</header>
<main class="wrap detail-page">
  <nav class="crumb"><a href="../../">全部模板</a> / {e(m['unit'])}</nav>
  <h1>{e(m['name'])}</h1>
  <dl class="facts">{dl}</dl>
  {imgs}
</main>
<footer class="wrap">
  模板版权归原作者或原单位所有，预览图仅用于检索。权利人如不希望被收录，请<a href="{REPO}/issues/new">提交 issue</a>，核实后下架。
</footer>
</body>
</html>
"""
        p = out / "t" / m["id"] / "index.html"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(doc, encoding="utf-8")

    # ---------- sitemap ----------
    urls = [(BASE, updated)] + [(f"{BASE}t/{m['id']}/", date_of(m)) for m in items]
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{e(u)}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n",
        encoding="utf-8")
    if MIRROR:  # 镜像在域名根目录，robots.txt 才有效
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    print(f"站点已输出到 {out}：首页 + {len(items)} 个模板页 + sitemap.xml")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_site")

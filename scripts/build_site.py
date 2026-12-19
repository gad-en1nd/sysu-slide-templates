"""把 site/ 组装成可发布的静态站点，输出目录不入库。
用法：python scripts/build_site.py _site                   # GitHub Pages（主地址）
      SITE_MIRROR=1 python scripts/build_site.py <目录>      # 自有域名镜像，给百度收录

主地址是 GitHub Pages。GitHub 屏蔽百度爬虫，所以在 sysuppt.gaden1nd.cn 另放一份：
镜像每页声明自己为正式地址（百度只认它），并对 Google、必应声明 noindex，避免和主地址抢。

- index.html：直接写入统计和全部卡片，搜索引擎不执行 JS 也能读到；app.js 加载后接管筛选。
- t/<编号>/index.html：每个模板一个静态页，带独立标题、描述、分享卡片和结构化数据。
- sitemap.xml：首页加全部模板页。
- llms.txt / llms-full.txt：给 AI 搜索读的纯文本目录和全量说明（GEO）。
- 首页“常见问题”与英文简介、模板页导语和同类模板：答案直接写在页面上，方便 AI 引用。
- 主地址另放 IndexNow 密钥文件，部署后由 indexnow.py 通知必应等搜索引擎。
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
    "baidu-site-verification": "codeva-1r0DvoSd2n",  # 百度搜索资源平台
} if MIRROR else {
    "google-site-verification": "x2XmZN69IVKYLPVO2P2kLBHQ53_sLmg8YOWzwOfGC6U",
    "msvalidate.01": "9EEC0C9A2D82FE4D61A0036E08D1D9C1",  # 必应
}
# 镜像不让 Google、必应收录（它们收主地址）
ROBOTS = '\n<meta name="googlebot" content="noindex">\n<meta name="bingbot" content="noindex">' if MIRROR else ""
EN = "Sun Yat-sen University (SYSU) Presentation Templates"
INDEXNOW_KEY = "" if MIRROR else "52318036a16508bd5dc6ff3bb576ec8f"  # 改了要同步 scripts/indexnow.py
SYSU = {"@type": "CollegeOrUniversity", "name": "中山大学", "alternateName": ["Sun Yat-sen University", "SYSU", "中大"],
        "url": "https://www.sysu.edu.cn/",
        "sameAs": ["https://zh.wikipedia.org/wiki/%E4%B8%AD%E5%B1%B1%E5%A4%A7%E5%AD%A6",
                   "https://en.wikipedia.org/wiki/Sun_Yat-sen_University"]}
SPDX = {"MIT", "CC-BY-4.0", "CC0-1.0", "Apache-2.0", "GPL-3.0", "LPPL-1.3c"}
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


def describe(m, L, cats):
    """一句话说明，模板页导语、meta description、llms 文本共用（不截断）。"""
    d = (f"{m['name']}是{m['unit']}的{cats(m)}类 {L['format'][m['format']]} 演示模板，来源为{L['official'][m['official']]}"
         + (f"，发布渠道为{m['publisher']}" if m.get("publisher") else "")
         + (f"，发布于 {m['published']}" if m.get("published") else "")
         + f"，获取方式为{L['get'][m['get']]}" + (f"：{m['get_note']}" if m.get("get_note") else "") + "。")
    if m.get("archive"):
        d += "本站存档了原始文件，可直接下载。"
    return d


def faq(items, L, link):
    """常见问题：答案从数据生成，数据变了答案跟着变。link(ms) 把模板列表写成链接或纯文本。"""
    by = lambda pred: [m for m in items if pred(m)]
    off = by(lambda m: m["official"] in ("official", "semi-official") and m["unit_type"] in ("university", "organization"))
    n_follow = sum(m["get"] == "follow-to-get" for m in off)
    n_arch = sum(bool(m.get("archive")) for m in off)
    defense = by(lambda m: {"defense", "proposal"} & set(m["category"]))
    beamer = sorted(by(lambda m: m["format"] == "beamer"), key=lambda m: -(m.get("stars") or 0))
    other = by(lambda m: m["format"] in ("typst", "html"))
    units = {}
    for m in by(lambda m: m["unit_type"] in ("school", "institute", "hospital")):
        units.setdefault(m["unit"], []).append(m)
    qa = [
        ("中山大学官方 PPT 模板在哪里下载？",
         f"本站收录了 {len(off)} 套学校层面的官方或半官方模板：{link(off)}。"
         f"其中 {n_follow} 套原始渠道是公众号领取，本站已存档 {n_arch} 套的原始文件，在对应模板页的“存档”一栏可以直接下载。"),
        ("中大毕业答辩、开题用什么 PPT 模板？",
         (f"本站收录的答辩、开题专用模板有 {link(defense)}。" if defense else "")
         + "学校官方通用模板和学术汇报类模板同样可以用于答辩，在首页按“用途”或“来源”筛选即可。"),
        ("中山大学有哪些 Beamer（LaTeX）模板？",
         f"共收录 {len(beamer)} 套" + ("，均为社区作者制作" if all(m["official"] == "community" for m in beamer) else "") + f"，按 GitHub 星标排前五的是 {link(beamer[:5])}。"
         "全部 Beamer 模板可在首页按“格式”筛选。"),
        ("有 Typst 或网页格式的中大模板吗？",
         f"有 {len(other)} 套：{link(other)}。" if other else "暂未收录。"),
        ("学院和附属医院有自己的模板吗？",
         "本站收录了" + "；".join(f"{u} {len(ms)} 套（{link(ms)}）" for u, ms in units.items()) + "。"),
        ("这些模板可以随便用、随便转发吗？",
         "模板版权归原作者或原单位所有，本站只做索引。存档的原始文件都来自官方公开发放渠道；"
         "社区模板请按各自仓库标注的许可证使用，未声明许可的，转发或改作前请先联系作者。"),
        ("怎么推荐新模板，或要求下架？",
         "在 GitHub 仓库提交 issue 即可：推荐模板用“提交模板”表单，权利人要求下架的，核实后处理。"),
    ]
    return qa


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
    link_html = lambda ms: "、".join(f'<a href="t/{e(m["id"])}/">{e(m["name"])}</a>' for m in ms)
    link_text = lambda ms: "、".join(m["name"] for m in ms)
    qa_html, qa_text = faq(items, L, link_html), faq(items, L, link_text)
    en = (f"An index of {len(items)} presentation templates from Sun Yat-sen University (SYSU, 中山大学), "
          f"its schools and affiliated hospitals: PowerPoint (PPTX), Beamer (LaTeX) and Typst, for thesis defense, "
          f"academic reports, courses and the university's centennial. Each entry records the publisher, whether it is "
          f"official, the license and how to get it; {sum(m['official'] == 'official' for m in items)} are official, and files "
          f"released through official channels are archived for direct download. Last updated {updated}.")
    about = ('\n  <section class="about" id="faq">\n    <h2>常见问题</h2>'
             + "".join(f'\n    <div class="qa"><h3>{e(q)}</h3><p>{a}</p></div>' for q, a in qa_html)
             + f'\n    <h2 lang="en">About this site</h2>\n    <p lang="en">{e(en)}</p>\n  </section>\n')
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": BASE + "#site", "name": SITE, "alternateName": [EN, "中大 PPT 模板库"],
         "url": BASE, "inLanguage": "zh-CN", "description": desc},
        {"@type": "CollectionPage", "name": title, "url": BASE, "description": desc, "inLanguage": "zh-CN",
         "isPartOf": {"@id": BASE + "#site"}, "about": SYSU, "dateModified": updated,
         "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": f"{BASE}t/{m['id']}/", "name": m["name"]}
             for i, m in enumerate(items)]}},
        {"@type": "FAQPage", "url": BASE + "#faq", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa_text]}]}
    page = (ROOT / "site/index.html").read_text(encoding="utf-8")
    page = re.sub(r"<head>.*?</head>", lambda _: "<head>\n" + head(title, desc, BASE, BASE + cover0, ld, extra="".join(f'\n<meta name="{k}" content="{e(v)}">' for k, v in VERIFY.items() if v)) + "\n</head>",
                  page, count=1, flags=re.S)
    page = page.replace('<ul class="stats" id="stats"></ul>', f'<ul class="stats" id="stats">{stats}</ul>', 1)
    page = page.replace('<span id="count"></span>', f'<span id="count">共 {len(items)} 个模板</span>', 1)
    page = page.replace('aria-live="polite"></section>',
                        'aria-live="polite">' + "".join(card(m) for m in items) + "\n  </section>", 1)
    page = page.replace("</main>", about + "</main>", 1)
    assert page.count('class="card"') == len(items), "site/index.html 结构变了，卡片没写进去"
    assert 'id="faq"' in page, "site/index.html 结构变了，常见问题没写进去"
    (out / "index.html").write_text(page, encoding="utf-8")

    # ---------- 每个模板一页 ----------
    for m in items:
        url = f"{BASE}t/{m['id']}/"
        pub = f"（{m['publisher']}）" if m.get("publisher") else ""
        lead = desc = describe(m, L, cats)
        if len(desc) > 150:
            desc = desc[:149] + "…"
        title = f"{m['name']} · {m['unit']} {cats(m)} {L['format'][m['format']]} 模板 | {SITE}"
        img = BASE + m["preview"]["cover"]
        ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": m["name"], "url": url,
               "description": desc, "inLanguage": "zh-CN", "image": img,
               **({"creator": {"@type": "Organization", "name": m["unit"]}} if m["official"] != "community" else {}),
               "genre": cats(m), "encodingFormat": L["format"][m["format"]],
               **({"datePublished": str(m["published"])} if m.get("published") else {}),
               "dateModified": date_of(m), "sameAs": m["links"]["page"], "about": SYSU,
               "isPartOf": {"@type": "WebSite", "name": SITE, "url": BASE},
               "isAccessibleForFree": m["get"] != "paid",
               "keywords": ["中山大学", "中大", "SYSU", "PPT 模板", L["format"][m["format"]], *cats(m).split("、")],
               **({"license": f"https://spdx.org/licenses/{m['license']}.html"} if m["license"] in SPDX else {})},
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
        if re.search(r"\d{4}-\d{2}-\d{2}", str(m.get("verified") or "")):
            rows.append(("核实", e(date_of(m)) + " 核对过链接与获取方式"))
        rows.append(("链接", f'<span class="links">{"".join(links)}</span>'))
        if m.get("archive"):
            rows.append(("存档", "<br>".join(f'<a href="{e(a["url"])}">{e(a["label"])}</a><span class="size">{round(a["bytes"] / 1048576)} MB</span>'
                                             for a in m["archive"])))
        imgs = f'<h2>封面</h2><img src="../../{e(m["preview"]["cover"])}" alt="{e(m["name"])} 封面">'
        if m["preview"].get("pages"):
            imgs += f'<h2>内页</h2><img loading="lazy" src="../../{e(m["preview"]["pages"])}" alt="{e(m["name"])} 内页">'
        dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
        # 同类模板：格式相同或用途重叠，同组优先，再按来源与星标
        near = sorted((o for o in items if o is not m and (o["format"] == m["format"] or set(o["category"]) & set(m["category"]) - {"general"})),
                      key=lambda o: (gidx(o) != gidx(m), o["format"] != m["format"], rank.index(o["official"]), -(o.get("stars") or 0)))[:6]
        related = ("<h2>同类模板</h2><ul class=\"related\">" + "".join(
            f'<li><a href="../{e(o["id"])}/">{e(o["name"])}</a><span>{e(o["unit"])} · {e(L["format"][o["format"]])}</span></li>' for o in near)
            + "</ul>") if near else ""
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
  <p class="lead">{e(lead)}</p>
  <dl class="facts">{dl}</dl>
  {imgs}
  {related}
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
    # ---------- llms.txt：给 AI 搜索的纯文本目录 ----------
    def entry(m):
        return (f"- [{m['name']}]({BASE}t/{m['id']}/): {m['unit']}；{L['official'][m['official']]}；"
                f"{cats(m)}；{L['format'][m['format']]}；{L['get'][m['get']]}" + ("；可下载存档" if m.get("archive") else ""))
    intro = [f"# {SITE}", "",
             f"> 中山大学及所属学院、附属医院的 PPT（PPTX）、Beamer（LaTeX）、Typst 演示模板索引，共 {len(items)} 套，"
             f"其中官方发布 {n_off} 套；逐条标注单位、来源、用途、格式、获取方式与许可，最近更新 {updated}。", "",
             en, "",
             "本站只做索引，模板版权归原作者或原单位所有。官方渠道发放的模板存档了原始文件，可在模板页直接下载；"
             f"元数据以 CC0 发布，源数据在 GitHub 仓库 {REPO} 。", ""]
    llms = intro[:]
    for g in groups:
        ms = [m for m in items if m["unit_type"] in g["types"]]
        if ms:
            llms += [f"## {g['title']}", ""] + [entry(m) for m in ms] + [""]
    llms += ["## 数据", "",
             f"- [llms-full.txt]({BASE}llms-full.txt): 每个模板的完整说明与常见问题",
             f"- [data.json]({BASE}data.json): 全部记录的结构化数据（JSON）",
             f"- [GitHub 仓库]({REPO}): 每条记录的 meta.yaml 与提交方式", ""]
    (out / "llms.txt").write_text("\n".join(llms), encoding="utf-8")
    full = intro + ["## 常见问题", ""]
    for q, a in qa_text:
        full += [f"### {q}", "", a, ""]
    full += ["## 全部模板", ""]
    for m in items:
        Lk = m["links"]
        full += [f"### {m['name']}", "", describe(m, L, cats), "",
                 f"- 本站页面：{BASE}t/{m['id']}/", f"- 编号：{m['id']}", f"- 单位：{m['unit']}",
                 f"- 来源：{L['official'][m['official']]}", f"- 用途：{cats(m)}", f"- 格式：{L['format'][m['format']]}"
                 + (f"，{m['aspect']}" if m.get("aspect") not in (None, "unknown") else ""),
                 f"- 许可：{'未声明' if m['license'] == 'unknown' else m['license']}",
                 f"- 原始页面：{Lk['page']}"]
        if Lk.get("download"):
            full.append(f"- 直接下载：{Lk['download']}")
        if m.get("stars") is not None:
            full.append(f"- GitHub 星标：{m['stars']}")
        if m.get("colors"):
            full.append(f"- 配色：{'、'.join(m['colors'])}")
        if m.get("notes"):
            full.append(f"- 备注：{m['notes']}")
        for a in m.get("archive") or []:
            full.append(f"- 存档：{a['label']}（{round(a['bytes'] / 1048576)} MB）{a['url']}")
        full.append(f"- 最近核实：{date_of(m)}")
        full.append("")
    (out / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")
    if INDEXNOW_KEY:  # IndexNow 密钥文件：放在站点目录下，只能提交本目录下的网址
        (out / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")

    if MIRROR:  # 镜像在域名根目录，robots.txt 才有效
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    print(f"站点已输出到 {out}：首页 + {len(items)} 个模板页 + sitemap.xml + llms.txt")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_site")

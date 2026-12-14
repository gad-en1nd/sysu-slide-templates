"""根据 templates/*/meta.yaml 生成 README.md、每个模板的 templates/<id>/README.md 和 site/data.json。
用法：python scripts/build_index.py
这些文件都由本脚本生成，请改脚本或 meta.yaml，不要直接改。"""
import json, collections, re, urllib.parse
from common import ROOT, load_all, has_preview

PAGES_URL = "https://gad-en1nd.github.io/sysu-slide-templates/"
REPO_URL = "https://github.com/gad-en1nd/sysu-slide-templates"
SUBMIT_URL = REPO_URL + "/issues/new?template=submit-template.yml"

OFFICIAL = {"official": "官方", "semi-official": "半官方", "community": "社区", "commercial": "商业"}
OFFICIAL_DEF = {
    "official": "学校、学院、附属医院的官网或官方公众号发布",
    "semi-official": "经官方渠道转发但作者声明非官方，或由团委等校内组织整理",
    "community": "学生、校友等个人的开源或分享",
    "commercial": "模板网站上的免费模板（付费模板不收录）",
}
CATEGORY = {"general": "通用", "defense": "答辩", "proposal": "开题", "academic-report": "学术汇报", "course": "课程",
            "party": "党建", "anniversary": "校庆", "institutional": "业务"}
FORMAT = {"pptx": "PPTX", "potx": "POTX", "keynote": "Keynote", "beamer": "Beamer", "typst": "Typst", "html": "HTML", "archive": "压缩包"}
GET = {"direct": "直接下载", "repo": "代码仓库", "online": "在线页面", "follow-to-get": "公众号领取", "netdisk": "网盘", "paid": "付费"}
GROUPS = [("全校", ("university", "organization")), ("学院", ("school", "institute")), ("附属医院", ("hospital",))]
RANK = {k: i for i, k in enumerate(OFFICIAL)}
GREEN = "005826"


def badge(label, value, color=GREEN):
    q = lambda s: urllib.parse.quote(str(s).replace("-", "--"))
    return f"![{label} {value}](https://img.shields.io/badge/{q(label)}-{q(value)}-{color}?style=flat-square)"


def group_of(m):
    return next(t for t, ts in GROUPS if m["unit_type"] in ts)


def date_of(m):
    hit = re.search(r"\d{4}-\d{2}-\d{2}", str(m.get("verified", "")))
    return hit.group(0) if hit else ""


def link_list(m, sep=" · "):
    l = m["links"]
    parts = [f"[来源]({l['page']})"]
    if "download" in l:
        parts.append(f"[下载]({l['download']})")
    parts += [f"[镜像 {i + 1}]({u})" for i, u in enumerate(l.get("mirrors", []))]
    return sep.join(parts)


def size(n):
    return f"{n / 1024 / 1024:.0f} MB"


def archive_list(m, sep=" · "):
    return sep.join(f"[{a['label']}]({a['url']})（{size(a['bytes'])}）" for a in m.get("archive", []))


def sort_key(x):
    m = x[1]
    return (RANK[m["official"]], -(m.get("stars") or 0), m.get("published") or "", m["id"])


def row(d, m):
    rel = d.relative_to(ROOT).as_posix()
    img = f"[<img src=\"{rel}/preview/thumb.webp\" width=\"128\">]({rel}/)"
    stars = f" ★{m['stars']}" if m.get("stars") is not None else ""
    arc = f" · [存档]({rel}/#下载)" if m.get("archive") else ""
    return (f"| {img} | [{m['name']}]({rel}/){stars}<br><sub>{m['unit']} · <code>{m['id']}</code>{arc}</sub> | "
            f"{OFFICIAL[m['official']]} | {'<br>'.join(CATEGORY[c] for c in m['category'])} | {FORMAT[m['format']]} |")


def record(d, m):
    """单个模板的记录页：templates/<id>/README.md"""
    fmt = FORMAT[m["format"]] + (f" · {m['aspect']}" if m.get("aspect") and m["aspect"] != "unknown" else "")
    lic = "未声明" if m["license"] == "unknown" else m["license"]
    if m.get("license_note"):
        lic += f"（{m['license_note']}）"
    get = GET[m["get"]] + (f"：{m['get_note']}" if m.get("get_note") else "")
    rows = [("编号", f"`{m['id']}`"), ("单位", m["unit"]),
            ("来源", OFFICIAL[m["official"]] + (f"（{m['publisher']}）" if m.get("publisher") else "")),
            ("用途", "、".join(CATEGORY[c] for c in m["category"])), ("格式", fmt)]
    if m.get("colors"):
        rows.append(("配色", "、".join(m["colors"])))
    if m.get("stars") is not None:
        rows.append(("星标", str(m["stars"])))
    rows += [("获取", get), ("许可", lic)]
    if m.get("published"):
        rows.append(("发布", str(m["published"])))
    rows.append(("收录", str(m["added"])))
    if date_of(m):
        rows.append(("核实", date_of(m)))
    rows.append(("链接", link_list(m)))
    if m.get("archive"):
        rows.append(("存档", f"{len(m['archive'])} 个文件，见下方“下载”"))
    if m.get("notes"):
        rows.append(("备注", str(m["notes"]).replace("\n", " ")))
    g = group_of(m)
    out = [f"# {m['name']}", "", f"[模板库](../../README.md) / [{g}](../../README.md#{g}) / `{m['id']}`", "",
           "| 字段 | 内容 |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in rows]
    if m.get("archive"):
        out += ["", "## 下载", "",
                "以下文件为官方渠道发放的原始文件，存档在本仓库 [Releases](" + REPO_URL + "/releases/tag/files)，未做修改。", "",
                "| 文件 | 大小 |", "|---|---|"]
        out += [f"| [{a['label']}]({a['url']}) | {size(a['bytes'])} |" for a in m["archive"]]
    out += ["", "## 预览", "", "**封面**", "", "![封面](preview/cover.webp)", ""]
    if (d / "preview" / "pages.webp").exists():
        out += ["**内页**", "", "![内页](preview/pages.webp)", ""]
    out += ["---", "", "<sub>本页由 <code>scripts/build_index.py</code> 根据 <code>meta.yaml</code> 生成。"
            "模板版权归原作者或原单位所有。</sub>", ""]
    (d / "README.md").write_text("\n".join(out), encoding="utf-8")


def main():
    alive = [(d, m) for d, m in load_all() if m["status"] != "dead"]
    # 没有预览图的模板暂不上架：保留 meta.yaml，补齐预览图后自动出现在 README 和图库
    items = [(d, m) for d, m in alive if has_preview(d)]
    live = {m["id"] for _, m in items}
    for d, m in load_all():
        if m["id"] in live:
            record(d, m)
        elif (d / "README.md").exists():
            (d / "README.md").unlink()
    pending = len(alive) - len(items)
    n = len(items)
    c_off = collections.Counter(m["official"] for _, m in items)
    c_cat = collections.Counter(c for _, m in items for c in m["category"])
    c_fmt = collections.Counter(m["format"] for _, m in items)
    c_grp = collections.Counter(group_of(m) for _, m in items)
    units = len({m["unit"] for _, m in items})
    updated = max((date_of(m) or str(m["added"])) for _, m in items)

    out = [
        "# 中山大学演示模板库", "",
        "中山大学及所属学院、附属医院的 PPT 模板索引，同时收录 Beamer、Typst 等格式，覆盖毕业答辩、开题、学术汇报、课程与校庆等用途。", "",
        f"*English:* an index of Sun Yat-sen University (SYSU) presentation templates (PowerPoint, Beamer/LaTeX, Typst) "
        f"from the university, its schools and affiliated hospitals, with source, license and previews. "
        f"Browse the [gallery]({PAGES_URL}) or read [llms.txt]({PAGES_URL}llms.txt).", "",
        " ".join([badge("模板", n), badge("单位", units), badge("官方", c_off["official"]),
                  badge("更新", updated, "555555"), badge("元数据", "CC0", "555555")]), "",
        f"[图库检索]({PAGES_URL}) · [提交模板]({SUBMIT_URL}) · [字段说明](#字段说明) · [数据](#数据) · [贡献指南](CONTRIBUTING.md)", "",
        "## 概览", "",
        "| 维度 | 分布 |", "|---|---|",
        "| 单位 | " + " · ".join(f"[{t}](#{t}) {c_grp[t]}" for t, _ in GROUPS if c_grp[t]) + " |",
        "| 来源 | " + " · ".join(f"{OFFICIAL[k]} {c_off[k]}" for k in OFFICIAL if c_off[k]) + " |",
        "| 用途 | " + " · ".join(f"{CATEGORY[k]} {v}" for k, v in c_cat.most_common()) + " |",
        "| 格式 | " + " · ".join(f"{FORMAT[k]} {v}" for k, v in c_fmt.most_common()) + " |",
        f"| 存档 | {sum(1 for _, m in items if m.get('archive'))} 条记录、{len({a['url'] for _, m in items for a in m.get('archive', [])})} 个文件可在本仓库直接下载 |", "",
        "## 索引", "",
        "点击名称或缩略图进入记录页，查看获取方式、许可、封面与内页预览。各组内按来源、星标排序。", "",
    ]
    for title, types in GROUPS:
        g = sorted(((d, m) for d, m in items if m["unit_type"] in types), key=sort_key)
        if not g:
            continue
        out += [f"### {title}", "", f"共 {len(g)} 条", "",
                "| 预览 | 名称 · 单位 · 编号 | 来源 | 用途 | 格式 |",
                "|:---:|---|:---:|:---:|:---:|"]
        out += [row(d, m) for d, m in g]
        out.append("")
    out += ["## 字段说明", "", "| 字段 | 取值 | 含义 |", "|---|---|---|"]
    out += [f"| 来源 | {OFFICIAL[k]} | {OFFICIAL_DEF[k]} |" for k in OFFICIAL]
    out += [
        "| 用途 | " + " / ".join(CATEGORY.values()) + " | 可多选；“业务”指医院伦理审查等工作汇报 |",
        "| 格式 | " + " / ".join(FORMAT.values()) + " | 模板文件格式；压缩包内一般为 PPTX |",
        "| 获取 | " + " / ".join(GET.values()) + " | 拿到模板文件的方式 |", "",
        "完整字段定义见 [`schema/meta.schema.json`](schema/meta.schema.json)。", "",
        "## 收录规则", "",
        "- 收录中山大学及所属单位的演示模板，不收录其他院校、独立学院的模板。",
        "- 每条记录须附预览图，暂无预览图的不进入索引。" + (f"目前有 {pending} 条待补预览。" if pending else ""),
        "- 许可证允许再分发的，或学校、学院官方渠道免费发放的模板，在 [Releases](" + REPO_URL + "/releases/tag/files) 存档原始文件；其余只记录来源链接。",
        "- 不收录付费模板。", "",
        "## 数据", "",
        "| 内容 | 位置 |", "|---|---|",
        "| 单条记录 | `templates/<编号>/meta.yaml` |",
        "| 预览图 | `templates/<编号>/preview/`：cover（封面）、thumb（缩略图）、pages（内页拼图），WebP 格式 |",
        f"| 模板文件存档 | [Releases]({REPO_URL}/releases/tag/files)，记录中的 `archive` 字段列出对应文件 |",
        f"| 全量 JSON | [`data.json`]({PAGES_URL}data.json) |",
        "| 字段定义 | `schema/meta.schema.json` |", "",
        f"新增模板请用[提交表单]({SUBMIT_URL})，或按 [CONTRIBUTING.md](CONTRIBUTING.md) 提交 PR。"
        "合并后由 GitHub Actions 校验元数据、生成预览图并更新本页。", "",
        "## 版权", "",
        "模板版权归原作者或原单位所有，预览图仅用于检索，存档文件仅供学习、工作使用。"
        f"权利人如不希望被收录或存档，请[提交 issue]({REPO_URL}/issues/new)，核实后下架。"
        "本仓库代码以 MIT 许可发布，元数据以 CC0 发布，详见 [LICENSE](LICENSE)。", "",
        "## 相关资源", "",
        "- [中山大学视觉形象识别系统（VI）手册](http://home3.sysu.edu.cn/sysuvi/index.html)：校徽、标准色等官方素材，校外访问可能返回 403。",
        "- [管理学院“兰园6号建筑图与院庆视觉素材包”](https://bus.sysu.edu.cn/Download/qt)：可用于自制模板。", "",
        "---", "", "<sub>本页由 <code>scripts/build_index.py</code> 根据 <code>templates/*/meta.yaml</code> 生成，请勿直接修改。</sub>", "",
    ]
    (ROOT / "README.md").write_text("\n".join(out), encoding="utf-8")

    data = []
    for d, m in items:
        rel = d.relative_to(ROOT).as_posix()
        pv = d / "preview"
        data.append({**{k: v for k, v in m.items() if k != "preview_source"},
                     "preview": {k: f"{rel}/preview/{k}.webp" for k in ("cover", "thumb", "pages") if (pv / f"{k}.webp").exists()}})
    labels = {"official": OFFICIAL, "category": CATEGORY, "format": FORMAT, "get": GET,
              "groups": [{"title": t, "types": list(ts)} for t, ts in GROUPS]}
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site/data.json").write_text(json.dumps({"labels": labels, "items": data}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"README.md、记录页与 site/data.json 已生成：上架 {n} 个，{pending} 个缺预览图暂不上架")


if __name__ == "__main__":
    main()

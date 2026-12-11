"""根据 templates/*/meta.yaml 生成 README.md 和 site/data.json。
用法：python scripts/build_index.py
README.md 由本脚本生成，请改脚本或 meta.yaml，不要直接改 README。"""
import json, collections
from common import ROOT, load_all, has_preview

PAGES_URL = "https://gad-en1nd.github.io/sysu-slide-templates/"
REPO_URL = "https://github.com/gad-en1nd/sysu-slide-templates"

OFFICIAL = {"official": "🟢 官方", "semi-official": "🟡 半官方", "community": "🔵 社区", "commercial": "⚪ 商业"}
CATEGORY = {"general": "通用", "defense": "答辩", "proposal": "开题", "academic-report": "学术汇报", "course": "课程",
            "party": "党建", "anniversary": "校庆", "institutional": "业务"}
FORMAT = {"pptx": "PPTX", "potx": "POTX", "keynote": "Keynote", "beamer": "Beamer", "typst": "Typst", "html": "HTML", "archive": "压缩包"}
GET = {"direct": "直接下载", "repo": "代码仓库", "online": "在线页面", "follow-to-get": "公众号领取", "netdisk": "网盘", "paid": "付费"}
GROUPS = [("全校", ("university", "organization")), ("学院", ("school", "institute")), ("附属医院", ("hospital",))]
RANK = {k: i for i, k in enumerate(OFFICIAL)}


def link_cell(m):
    l = m["links"]
    parts = [f"[来源]({l['page']})"]
    if "download" in l:
        parts.append(f"[下载]({l['download']})")
    parts += [f"[镜像{i + 1}]({u})" for i, u in enumerate(l.get("mirrors", []))]
    return " · ".join(parts)


def row(d, m):
    rel = d.relative_to(ROOT).as_posix()
    img = f"[<img src=\"{rel}/preview/thumb.webp\" width=\"200\">]({rel}/preview/cover.webp)"
    stars = f" ⭐{m['stars']}" if m.get("stars") is not None else ""
    get = GET[m["get"]] + (f"：{m['get_note']}" if m.get("get_note") else "")
    return (f"| {img} | **{m['name']}**{stars}<br><sub>`{m['id']}`</sub> | {m['unit']} | {OFFICIAL[m['official']]} | "
            f"{' / '.join(CATEGORY[c] for c in m['category'])} | {FORMAT[m['format']]} | {get} | {link_cell(m)} |")


def main():
    alive = [(d, m) for d, m in load_all() if m["status"] != "dead"]
    # 没有预览图的模板暂不上架：保留 meta.yaml，补齐预览图后自动出现在 README 和图库
    items = [(d, m) for d, m in alive if has_preview(d)]
    pending = len(alive) - len(items)
    n = len(items)
    c_off = collections.Counter(m["official"] for _, m in items)
    c_cat = collections.Counter(c for _, m in items for c in m["category"])
    c_fmt = collections.Counter(m["format"] for _, m in items)

    out = [
        "# 中山大学演示模板库", "",
        "> 收集中山大学及各学院、附属医院的 PPT / Beamer / Typst 演示模板：答辩、开题、学术汇报、课程展示、校庆……",
        "> 每个模板标注来源和官方程度，并附预览图。", "",
        f"**[🖼 打开图库（可筛选）]({PAGES_URL})** · [提交新模板]({REPO_URL}/issues/new?template=submit-template.yml) · [贡献指南](CONTRIBUTING.md)", "",
        f"共 **{n}** 个模板，均附预览图。"
        + "；".join(f"{OFFICIAL[k]} {c_off[k]}" for k in OFFICIAL if c_off[k]) + "。", "",
        "用途：" + "、".join(f"{CATEGORY[k]} {v}" for k, v in c_cat.most_common()) + "。"
        + " 格式：" + "、".join(f"{FORMAT[k]} {v}" for k, v in c_fmt.most_common()) + "。", "",
        "**来源标注**：🟢 官方＝学校、学院、附属医院官网或官方公众号发布；🟡 半官方＝经官方渠道转发但作者声明非官方，或由团委等校内组织整理；"
        "🔵 社区＝学生、校友的开源或个人分享；⚪ 商业＝模板站上的免费模板（付费模板不收录）。", "",
        "> [!NOTE]",
        "> 本仓库只做索引：模板版权归原作者或原单位所有，除许可证明确允许再分发的以外，不转存模板文件。",
        "> 预览图仅用于检索展示。权利人如不希望被收录，请[开 issue](" + REPO_URL + "/issues/new) 说明，我们会尽快下架。", "",
    ]
    for title, types in GROUPS:
        g = [(d, m) for d, m in items if m["unit_type"] in types]
        if not g:
            continue
        g.sort(key=lambda x: (RANK[x[1]["official"]], -(x[1].get("stars") or 0), x[1].get("published") or "", x[1]["id"]))
        out += [f"## {title}（{len(g)}）", "",
                "| 预览 | 名称 | 单位 | 来源 | 用途 | 格式 | 获取方式 | 链接 |",
                "|---|---|---|---|---|---|---|---|"]
        out += [row(d, m) for d, m in g]
        out.append("")
    out += ["## 相关资源", "",
            "- [中山大学视觉形象识别系统（VI）手册](http://home3.sysu.edu.cn/sysuvi/index.html)：校徽、标准色等官方素材，校外访问可能返回 403。",
            "- [管理学院“兰园6号建筑图与院庆视觉素材包”](https://bus.sysu.edu.cn/Download/qt)：可用于自制模板。", "",
            "---", "", "README 由 `scripts/build_index.py` 根据 `templates/*/meta.yaml` 自动生成，请勿直接修改。", ""]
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
    print(f"README.md 与 site/data.json 已生成：上架 {n} 个，{pending} 个缺预览图暂不上架")


if __name__ == "__main__":
    main()

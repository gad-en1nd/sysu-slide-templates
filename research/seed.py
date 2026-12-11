"""一次性脚本：把 research/inventory.json 中通过审核的条目写成 templates/<id>/meta.yaml。
用法：uv run --with pyyaml python research/seed.py
"""
import json, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
INV = json.load(open(ROOT / "research/inventory.json"))
TODAY = "2026-12-11"
GH = "https://github.com/"
BUS = "https://bus.sysu.edu.cn/Download/qt"
SYSU100 = "https://sysu100.sysu.edu.cn"

# 索引 -> 覆盖字段。没列出的条目不入库（未核实、付费商业、镜像、VI 入口）。
PLAN = {
 0: dict(id="bus-green-2024", unit="中山大学管理学院", unit_type="school", category=["general"], format="pptx", colors=["绿"], get="direct", license="unknown", preview=dict(type="pptx")),
 1: dict(id="bus-orange-2024", unit="中山大学管理学院", unit_type="school", category=["general"], format="pptx", colors=["橙"], get="direct", license="unknown", preview=dict(type="pptx")),
 2: dict(id="bus-red-2023", unit="中山大学管理学院", unit_type="school", category=["general"], format="archive", colors=["红"], get="direct", license="unknown", preview=dict(type="archive")),
 3: dict(id="bus-bluegreen-2020", unit="中山大学管理学院", unit_type="school", category=["general"], format="pptx", colors=["蓝绿"], get="direct", license="unknown", preview=dict(type="pptx")),
 4: dict(id="bus-blue-2020", unit="中山大学管理学院", unit_type="school", category=["general"], format="archive", colors=["蓝"], get="direct", license="unknown", preview=dict(type="archive")),
 5: dict(id="sysuexam-pptx", category=["general"], format="pptx", colors=["中大绿"], get="repo", license="MIT", redistributable=True, preview=dict(type="pptx", repo="sysuexam/SYSU-PPT", path="中山大学PPT模板.pptx")),
 6: dict(id="verywhite-html-defense", category=["defense"], format="html", colors=["中大绿"], get="repo", license="unknown", preview=dict(type="html", repo="Very-White/sysu_ppt_template", path="index.html")),
 7: dict(id="rudykon-verona-beamer", category=["general", "academic-report"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="rudykon/SYSU-PPT", path="main-zh.pdf")),
 8: dict(id="yxnchen-beamer", category=["general", "academic-report"], format="beamer", get="repo", license="CC0-1.0", redistributable=True, mirrors=["https://gitee.com/threshholden/sysu-beamer-template", "https://gitee.com/xiehui1573/sysu-beamer-template"], preview=dict(type="pdf", repo="yxnchen/sysu-beamer-template", path="main.pdf")),
 9: dict(id="lovelyxpp-pre-defense", category=["defense"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="Lovely-XPP/SYSU-PRE", path="pre.pdf")),
 10: dict(id="nelsoncheung-beamer", category=["general", "academic-report"], format="beamer", get="repo", license="custom", preview=dict(type="pdf", repo="Nelson-Cheung/SYSU-beamer-template", path="document.pdf")),
 11: dict(id="spa-destiny-beamer", unit_type="school", category=["general", "academic-report"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="Destiny200424/Beamer_sysu_spa_models", path="SPA_beamer/Beamer_SYSU_SPA_entire_model/main.pdf")),
 12: dict(id="spa-yanghw8-beamer", unit_type="school", category=["general", "academic-report"], format="beamer", get="repo", license="CC-BY-4.0", license_note="README 声明 CC BY 4.0，仓库未附 LICENSE 文件", preview=dict(type="pdf", repo="yanghw8/sysubeamer-unofficial", paths=["figure/tpage1.pdf", "figure/tpage2.pdf", "figure/tpage3.pdf"])),
 13: dict(id="qitianyu-beamer", category=["general"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="QiTianyu-0403/Beamer-Temlate-for-SYSU", path="main.pdf")),
 14: dict(id="lulietlyan-beamer", category=["general", "academic-report"], format="beamer", get="repo", license="MIT", redistributable=True, preview=dict(type="pdf", repo="LulietLyan/SYSU-Beamer", path="Template-1/SYSU-Beamer.pdf")),
 15: dict(id="terrylee-beamer", category=["general"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="TerryLee77/SYSU-beamer-template", path="main.pdf")),
 16: dict(id="yuanmk-beamer", category=["general"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="yuanmk25/SYSU-beammer-theme", path="example.pdf")),
 17: dict(id="84debugger-beamer", category=["general"], format="beamer", get="repo", license="unknown", preview=dict(type="images", repo="84Debugger/SYSU-Beamer", paths=["pic/pdfview.png"])),
 18: dict(id="kaito-beamer-course", category=["course"], format="beamer", get="repo", license="unknown", preview=dict(type="latex", repo="kaito387/SYSU-Beamer-Theme", path="main.tex", engine="xelatex")),
 19: dict(id="yuanlx-beamer", category=["general"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="yuanlx27/sysu-beamer-template", path="pre.pdf")),
 20: dict(id="amazingumi-beamer-report", category=["academic-report"], format="beamer", get="repo", license="unknown", preview=dict(type="pdf", repo="AmazingUmi/beamerthemeSYSU", path="examples/SYSU-template.pdf")),
 21: dict(id="predatorq-beamer", category=["general"], format="beamer", get="repo", license="unknown", preview=dict(type="latex", repo="predatorq/sysu-beamer-theme", path="slide.tex", engine="xelatex")),
 22: dict(id="modern-sysu-touying", category=["general"], format="typst", get="repo", license="MIT", redistributable=True, preview=dict(type="images", repo="sysu/modern-sysu-touying", paths=["thumbnail.png"])),
 23: dict(id="overleaf-sysu-beamer-unofficial", unit_type="school", category=["general"], format="beamer", get="online", license="CC-BY-4.0", notes="Overleaf 在线模板，与 yanghw8/sysubeamer-unofficial 同源", preview=dict(type="pdf", url="https://www.overleaf.com/latex/templates/sysu-beamer-unofficial-template/zqbdzvrgkwvw.pdf")),
 24: dict(id="overleaf-sysu-beamer", category=["general"], format="beamer", get="online", license="unknown", preview=dict(type="pdf", url="https://www.overleaf.com/latex/templates/sysu-beamer-template/mjfndzzfcfhn.pdf")),
 25: dict(id="overleaf-spa-simple", unit_type="school", category=["general"], format="beamer", get="online", license="unknown", notes="与 Destiny200424/Beamer_sysu_spa_models 的 simple 版同源", preview=dict(type="pdf", url="https://www.overleaf.com/latex/templates/beamer-sysu-spa-simple-model/jdfzvbxxsdcs.pdf")),
 28: dict(id="sysu-newterm-2026", unit="中山大学党委宣传部", unit_type="university", category=["general", "academic-report", "party"], format="pptx", colors=["中大绿", "蓝", "红"], get="follow-to-get", get_note="关注“中山大学”或“中大晓萱”公众号，后台回复“2026PPT”", license="unknown"),
 29: dict(id="sysu-newterm-2025", unit="中山大学党委宣传部", unit_type="university", category=["general"], format="pptx", colors=["中大红", "中大绿", "蓝"], get="follow-to-get", get_note="关注“中山大学”公众号，发送“中山大学2025年ppt模版”", license="unknown"),
 30: dict(id="sysu-league-collection-2025", unit="共青团中山大学委员会", unit_type="organization", category=["general"], format="pptx", get="follow-to-get", get_note="关注“中山大学团委”公众号，发送“PPT”", license="unknown", notes="整理往年“中山大学”公众号发布的模板：康乐剪影、百年中大时代坐标、逸仙魔法学院"),
 31: dict(id="sysu-centennial-4", unit_type="university", category=["anniversary"], format="pptx", colors=["深绿", "白金"], get="follow-to-get", get_note="关注“中大学工”公众号，后台回复“山高水长”", license="unknown"),
 32: dict(id="sysucc-ethics-review", unit_type="hospital", category=["institutional"], format="archive", get="direct", license="unknown", preview=dict(type="archive")),
 33: dict(id="sysucc-ethics-progress", unit_type="hospital", category=["institutional"], format="archive", get="direct", license="unknown", preview=dict(type="archive")),
 34: dict(id="fah-ethics-review", unit_type="hospital", category=["institutional"], format="archive", get="direct", license="unknown", preview=dict(type="archive")),
 37: dict(id="csdn-beamer-timer", category=["academic-report"], format="beamer", get="paid", license="unknown"),
 39: dict(id="csdn-final-defense", category=["defense"], format="pptx", get="paid", license="unknown"),
 40: dict(id="yunjun-netdisk-2026", category=["academic-report", "defense", "proposal"], format="pptx", get="netdisk", license="unknown", notes="个人公众号转发的网盘合集，原作者不明"),
 47: dict(id="pptku-proposal-defense", category=["proposal", "defense"], format="pptx", get="online", license="unknown"),
 49: dict(id="pptland-intro", category=["general"], format="archive", get="online", license="unknown", notes="2026-12-11 直链返回 404，需在页面内下载"),
 50: dict(id="pptx-cn-academic-defense", category=["defense"], format="pptx", get="online", license="unknown"),
}

OFFICIAL_RENAME = {
 0: "管理学院 PPT 模板（绿色）", 1: "管理学院 PPT 模板（橙色）", 2: "管理学院 PPT 模板（红色系）",
 3: "管理学院 PPT 模板（蓝绿系）", 4: "管理学院 PPT 模板（蓝色系）",
 28: "2026 年中大专属 PPT 模板（绿 / 蓝 / 红）", 29: "2025 年中大新学期 PPT 模板（红 / 绿 / 蓝 / 逸仙魔法学院）",
 30: "中山大学官方 PPT 模板合集（团委整理）", 31: "百年校庆 PPT 模板 4.0",
}


def clean(d):
    return {k: v for k, v in d.items() if v not in (None, "", [])}


def build(i, x, p):
    unit = p.get("unit", x["unit"])
    m = dict(
        id=p["id"], name=OFFICIAL_RENAME.get(i, x["name"]), unit=unit,
        unit_type=p.get("unit_type", "university" if unit == "中山大学" else "school"),
        official=x["official"], category=p["category"], format=p["format"],
        aspect="unknown", colors=p.get("colors", []), publisher=x["source_platform"],
        get=p["get"], get_note=p.get("get_note"),
        links=clean(dict(page=x["page_url"], download=x["download_url"] if p["get"] == "direct" else None, mirrors=p.get("mirrors"))),
        license=p["license"], license_note=p.get("license_note") or x.get("license_note"),
        redistributable=p.get("redistributable", False), stars=x.get("stars"),
        published=x.get("published"), added=TODAY, status="active",
        verified=("Claude " if x["channel"] == "external" else "WorkBuddy ") + TODAY,
        notes=p.get("notes") or (x["notes"].split(" [Claude]")[0] if x["channel"] == "domestic" else x["notes"]),
    )
    pv = p.get("preview")
    if pv:
        pv = dict(pv)
        if pv["type"] in ("pptx", "archive") and "repo" not in pv:
            pv["url"] = x["download_url"]
        m["preview_source"] = pv
    out = clean(m)
    out["redistributable"] = m["redistributable"]  # False 也要保留
    return out


def write(m):
    d = ROOT / "templates" / m["id"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.yaml").write_text(yaml.safe_dump(m, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")


n = 0
for i, p in PLAN.items():
    write(build(i, INV[i], p)); n += 1

# 校庆网站两套：清单里是一条，拆成两条
base = INV[26]
for color, fid in (("绿色", "13260395"), ("红色", "13260396")):
    url = f"{SYSU100}/system/_content/download.jsp?urltype=news.DownloadAttachUrl&owner=1996655435&wbfileid={fid}"
    write(dict(
        id=f"sysu-centennial-{'green' if color == '绿色' else 'red'}", name=f"百年校庆主题 PPT 模板（{color}）",
        unit="中山大学", unit_type="university", official="official", category=["anniversary", "general"], format="pptx",
        aspect="unknown", colors=[color[0]], publisher="中山大学百年校庆网站", get="direct",
        links=dict(page=base["page_url"], download=url), license="unknown", redistributable=False,
        published="2024-09", added=TODAY, status="active", verified="Claude " + TODAY,
        preview_source=dict(type="pptx", url=url)))
    n += 1
print("written", n)

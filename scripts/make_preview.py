"""根据 meta.yaml 的 preview_source 生成预览图：
  templates/<id>/preview/cover.webp  封面，1600 px 宽
  templates/<id>/preview/thumb.webp  缩略图，480 px 宽（README 用）
  templates/<id>/preview/pages.webp  第 2–7 页拼图（3 列 × 2 行）

用法：
  python scripts/make_preview.py --missing        只处理还没有预览图的
  python scripts/make_preview.py ID [ID ...]      指定模板（会覆盖）

依赖的命令行工具（CI 里用 apt 装）：soffice、pdftoppm、unar、git、latexmk、google-chrome。
"""
import argparse, glob, os, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request
from PIL import Image
from common import ROOT, load_all, save_meta, has_preview

UA = "Mozilla/5.0 (sysu-slide-templates preview bot)"
COVER_W, THUMB_W, CELL_W, GAP, COLS, ROWS = 1600, 480, 520, 12, 3, 2
BG = (243, 244, 246)


def run(cmd, cwd=None, timeout=600):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True, timeout=timeout)


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    return dest


def raw_url(repo, path):
    return f"https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path)}"


def pptx_to_pdf(src, work):
    run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", work, src], timeout=300)
    return os.path.join(work, os.path.splitext(os.path.basename(src))[0] + ".pdf")


def pdf_pages(pdf, work, first=1, last=7, tag="p"):
    prefix = os.path.join(work, tag)
    run(["pdftoppm", "-r", "110", "-png", "-f", str(first), "-l", str(last), pdf, prefix])
    return sorted(glob.glob(prefix + "*.png"))


def pick_slides(root):
    cands = [p for ext in ("pptx", "ppt", "potx", "pdf") for p in glob.glob(f"{root}/**/*.{ext}", recursive=True)]
    cands = [p for p in cands if "__MACOSX" not in p]
    if not cands:
        raise RuntimeError("压缩包里没有找到 pptx/ppt/pdf")
    return max(cands, key=os.path.getsize)  # 取最大的一个，通常是完整模板


def collect_images(meta, work):
    """返回按顺序排列的页面图片路径列表。"""
    s = meta["preview_source"]
    t = s["type"]
    fetch = lambda path, name: download(raw_url(s["repo"], path) if "repo" in s else s["url"], os.path.join(work, name))

    if t == "pptx":
        src = fetch(s.get("path", ""), "slides.pptx")
        return pdf_pages(pptx_to_pdf(src, work), work)
    if t == "archive":
        arc = download(s["url"], os.path.join(work, "pkg" + os.path.splitext(urllib.parse.urlparse(s["url"]).path)[1]))
        out = os.path.join(work, "x")
        run(["unar", "-q", "-f", "-o", out, arc])
        f = pick_slides(out)
        return pdf_pages(f if f.endswith(".pdf") else pptx_to_pdf(f, work), work)
    if t == "pdf":
        if "paths" in s:  # 多个单页 PDF，各取第 1 页
            imgs = []
            for i, p in enumerate(s["paths"]):
                pdf = download(raw_url(s["repo"], p), os.path.join(work, f"in{i}.pdf"))
                imgs += pdf_pages(pdf, work, 1, 1, tag=f"m{i}-")
            return imgs
        return pdf_pages(fetch(s.get("path", ""), "in.pdf"), work)
    if t == "images":
        return [download(raw_url(s["repo"], p), os.path.join(work, f"img{i}{os.path.splitext(p)[1]}")) for i, p in enumerate(s["paths"])]
    if t in ("latex", "typst", "html"):
        repo_dir = os.path.join(work, "repo")
        run(["git", "clone", "--depth", "1", f"https://github.com/{s['repo']}.git", repo_dir])
        main = os.path.join(repo_dir, s["path"])
        cwd = os.path.dirname(main)
        if t == "latex":
            run(["latexmk", f"-{s.get('engine', 'xelatex')}", "-interaction=nonstopmode", "-f", os.path.basename(main)], cwd=cwd, timeout=900)
            pdf = os.path.splitext(main)[0] + ".pdf"
        elif t == "typst":
            pdf = os.path.join(work, "out.pdf")
            run(["typst", "compile", main, pdf])
        else:
            pdf = os.path.join(work, "out.pdf")
            run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=8000",
                 "--no-pdf-header-footer", f"--print-to-pdf={pdf}", "file://" + main])
        return pdf_pages(pdf, work)
    raise ValueError(f"未知类型 {t}")


def fit(img, w):
    img = img.convert("RGB")
    return img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)


def compose(imgs, outdir, meta):
    os.makedirs(outdir, exist_ok=True)
    pages = [Image.open(p) for p in imgs]
    cover = pages[0]
    r = cover.width / cover.height
    meta["aspect"] = "16:9" if abs(r - 16 / 9) < 0.08 else "4:3" if abs(r - 4 / 3) < 0.08 else meta.get("aspect", "unknown")
    fit(cover, min(COVER_W, max(cover.width, 800))).save(f"{outdir}/cover.webp", quality=82)
    fit(cover, THUMB_W).save(f"{outdir}/thumb.webp", quality=80)
    rest = pages[1:1 + COLS * ROWS]
    grid = f"{outdir}/pages.webp"
    if not rest:
        if os.path.exists(grid):
            os.remove(grid)
        return
    cells = [fit(p, CELL_W) for p in rest]
    ch = max(c.height for c in cells)
    rows = (len(cells) + COLS - 1) // COLS
    cols = min(COLS, len(cells))
    sheet = Image.new("RGB", (cols * CELL_W + (cols + 1) * GAP, rows * ch + (rows + 1) * GAP), BG)
    for i, c in enumerate(cells):
        sheet.paste(c, (GAP + (i % COLS) * (CELL_W + GAP), GAP + (i // COLS) * (ch + GAP)))
    sheet.save(grid, quality=80)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--missing", action="store_true")
    a = ap.parse_args()
    todo = [(d, m) for d, m in load_all() if m.get("preview_source")
            and ((a.ids and m["id"] in a.ids) or (a.missing and not has_preview(d)))]
    failed = []
    for d, m in todo:
        print(f"[{m['id']}]")
        with tempfile.TemporaryDirectory() as work:
            try:
                imgs = collect_images(m, work)
                if not imgs:
                    raise RuntimeError("没有得到任何页面图片")
                compose(imgs, d / "preview", m)
                save_meta(d, m)
                print(f"  ok：{len(imgs)} 页")
            except Exception as e:  # 单个失败不影响其他模板
                print(f"  失败：{e}")
                failed.append(m["id"])
    print(f"完成 {len(todo) - len(failed)}/{len(todo)}；失败：{failed or '无'}")
    if failed and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("预览生成失败：" + ", ".join(failed) + "\n")


if __name__ == "__main__":
    sys.exit(main())

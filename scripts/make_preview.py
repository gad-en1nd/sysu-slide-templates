"""根据 meta.yaml 的 preview_source 生成预览图：
  templates/<id>/preview/cover.webp  封面，1600 px 宽
  templates/<id>/preview/thumb.webp  缩略图，480 px 宽（README 用）
  templates/<id>/preview/pages.webp  第 2–7 页拼图（3 列 × 2 行）

用法：
  python scripts/make_preview.py --missing        只处理还没有预览图的
  python scripts/make_preview.py ID [ID ...]      指定模板（会覆盖）

依赖的命令行工具（CI 里用 apt 装）：soffice、pdftoppm、unar、git、latexmk、google-chrome。
"""
import argparse, glob, http.cookiejar, os, shutil, subprocess, sys, tempfile, urllib.parse, urllib.request
from PIL import Image
from common import ROOT, load_all, save_meta, has_preview

UA = "Mozilla/5.0 (sysu-slide-templates preview bot)"
COVER_W, THUMB_W, CELL_W, GAP, COLS, ROWS = 1600, 480, 520, 12, 3, 2
BG = (243, 244, 246)


def run(cmd, cwd=None, timeout=600):
    print("  $", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True, timeout=timeout)


MAGIC = {".pptx": b"PK", ".zip": b"PK", ".rar": b"Rar!", ".pdf": b"%PDF"}


def download(url, dest, referer=None):
    """带 Cookie 的下载（部分学校站点的附件要先拿到会话 Cookie 才能下），并检查文件头。"""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    headers = {"User-Agent": UA}
    if referer:
        headers["Referer"] = referer
    with opener.open(urllib.request.Request(url, headers=headers), timeout=300) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    want = MAGIC.get(os.path.splitext(dest)[1].lower())
    with open(dest, "rb") as f:
        head = f.read(8)
    if want and not head.startswith(want):
        raise RuntimeError(f"下载到的不是 {os.path.splitext(dest)[1]} 文件（开头是 {head!r}），可能被站点拦截")
    return dest


def raw_url(repo, path):
    return f"https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path)}"


def pptx_to_pdf(src, work):
    out = os.path.join(work, os.path.splitext(os.path.basename(src))[0] + ".pdf")
    if shutil.which("soffice"):
        run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", work, src], timeout=600)
    elif sys.platform == "darwin" and os.path.exists("/Applications/Microsoft PowerPoint.app"):
        # 本机没有 LibreOffice 时用 PowerPoint 导出（渲染比 LibreOffice 更准）
        # PowerPoint 不能同时打开两个同名文件，且失败后可能留下弹窗：先关掉所有文稿，用唯一文件名
        import uuid
        uniq = os.path.join(work, f"pv-{uuid.uuid4().hex[:8]}.pptx")
        shutil.copy(src, uniq)
        out = uniq[:-5] + ".pdf"  # 输出用 ASCII 文件名
        # 大文件（100 MB 以上）导出会超过 AppleEvent 默认的 2 分钟，放宽到 15 分钟
        script = f'''with timeout of 900 seconds
tell application "Microsoft PowerPoint"
  close every presentation saving no
  open POSIX file "{uniq}"
  delay 3
  set p to presentation 1
  save p in POSIX file "{os.path.abspath(out)}" as save as PDF
  close p saving no
end tell
end timeout'''
        run(["osascript", "-e", script], timeout=1000)
        os.remove(uniq)
    else:
        raise RuntimeError("没有 soffice，也没有 PowerPoint，无法转换 pptx")
    return out


def pdf_pages(pdf, work, first=1, last=7, tag="p"):
    prefix = os.path.join(work, tag)
    if shutil.which("pdftoppm"):
        run(["pdftoppm", "-r", "110", "-png", "-f", str(first), "-l", str(last), pdf, prefix])
        return sorted(glob.glob(prefix + "*.png"))
    import fitz  # 本机没有 poppler 时用 PyMuPDF
    doc, out = fitz.open(pdf), []
    for i in range(first - 1, min(last, doc.page_count)):
        f = f"{prefix}-{i + 1:03d}.png"
        doc[i].get_pixmap(dpi=110).save(f)
        out.append(f)
    return out


def pick_slides(root):
    # 有的压缩包里装的是解开的 pptx 内部结构（[Content_Types].xml + ppt/），重新打包成 pptx
    for ct in glob.glob(f"{root}/**/[[]Content_Types[]].xml", recursive=True):
        base = os.path.dirname(ct)
        if os.path.isdir(os.path.join(base, "ppt")):
            out = shutil.make_archive(os.path.join(os.path.dirname(root), "repacked"), "zip", base)
            os.rename(out, out[:-4] + ".pptx")
            return out[:-4] + ".pptx"
    cands = [p for ext in ("pptx", "ppt", "potx", "pdf") for p in glob.glob(f"{root}/**/*.{ext}", recursive=True)]
    cands = [p for p in cands if "__MACOSX" not in p]
    if not cands:
        raise RuntimeError("压缩包里没有找到 pptx/ppt/pdf")
    return max(cands, key=os.path.getsize)  # 取最大的一个，通常是完整模板


def collect_images(meta, work):
    """返回按顺序排列的页面图片路径列表。"""
    s = meta["preview_source"]
    t = s["type"]
    page = meta["links"]["page"]
    fetch = lambda path, name: download(raw_url(s["repo"], path) if "repo" in s else s["url"], os.path.join(work, name), page)

    if t == "pptx":
        src = fetch(s.get("path", ""), "slides.pptx")
        return pdf_pages(pptx_to_pdf(src, work), work)
    if t == "archive":
        arc = download(s["url"], os.path.join(work, "pkg" + os.path.splitext(urllib.parse.urlparse(s["url"]).path)[1]), page)
        out = os.path.join(work, "x")
        if shutil.which("unar"):
            run(["unar", "-q", "-f", "-o", out, arc])
        else:  # macOS 自带 bsdtar，能解 zip 和多数 rar
            os.makedirs(out); run(["tar", "-xf", arc, "-C", out])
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
            pdf = os.path.splitext(main)[0] + ".pdf"
            try:
                run(["latexmk", f"-{s.get('engine', 'xelatex')}", "-interaction=nonstopmode", "-f", os.path.basename(main)], cwd=cwd, timeout=900)
            except subprocess.CalledProcessError:
                with open(pdf, "rb") if os.path.exists(pdf) else open(os.devnull, "rb") as fh:
                    data = fh.read()
                if not (data.startswith(b"%PDF") and b"%%EOF" in data[-2048:]):
                    raise  # 没有生成 PDF，或 PDF 不完整
                print("  latexmk 报错，但已生成 PDF，继续")
        elif t == "typst":
            pdf = os.path.join(work, "out.pdf")
            run(["typst", "compile", main, pdf])
        else:
            # 网页幻灯片多半要用 fetch 加载分页，file:// 打不开，所以先起一个本地服务器
            pdf = os.path.join(work, "out.pdf")
            chrome = shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            srv = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "--bind", "127.0.0.1"], cwd=repo_dir,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                import time; time.sleep(1.5)
                run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=15000",
                     "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                     "http://127.0.0.1:8765/" + urllib.parse.quote(s["path"])])
            finally:
                srv.terminate()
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

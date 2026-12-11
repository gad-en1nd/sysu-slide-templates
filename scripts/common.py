"""共用：读取 templates/*/meta.yaml。"""
import pathlib
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"


def load_all():
    """返回 [(目录, meta 字典)]，按 id 排序。"""
    out = []
    for f in sorted(TEMPLATES.glob("*/meta.yaml")):
        with open(f, encoding="utf-8") as fh:
            out.append((f.parent, yaml.safe_load(fh)))
    return out


def save_meta(d, meta):
    (d / "meta.yaml").write_text(
        yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")


def has_preview(d):
    return (d / "preview" / "cover.webp").exists()

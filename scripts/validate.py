"""校验所有模板元数据。用法：python scripts/validate.py
退出码非 0 表示有错误。"""
import json, sys
from jsonschema import Draft202012Validator
from common import ROOT, load_all, has_preview

schema = json.load(open(ROOT / "schema/meta.schema.json", encoding="utf-8"))
validator = Draft202012Validator(schema)
errors, warnings, seen = [], [], set()

for d, m in load_all():
    where = d.relative_to(ROOT)
    if not isinstance(m, dict):
        errors.append(f"{where}: meta.yaml 不是映射"); continue
    for e in validator.iter_errors(m):
        path = "/".join(map(str, e.path)) or "(根)"
        errors.append(f"{where}: {path}: {e.message}")
    if m.get("id") != d.name:
        errors.append(f"{where}: id 「{m.get('id')}」与目录名不一致")
    if m.get("id") in seen:
        errors.append(f"{where}: id 重复")
    seen.add(m.get("id"))
    if ((d / "files").exists() or m.get("archive")) and not m.get("redistributable"):
        errors.append(f"{where}: 存有模板文件（files/ 或 archive），但 redistributable 不是 true")
    if not has_preview(d):
        warnings.append(f"{where}: 还没有预览图" + ("" if m.get("preview_source") else "（无 preview_source，需人工补）"))

for w in warnings:
    print("WARN ", w)
for e in errors:
    print("ERROR", e)
print(f"{len(seen)} 个模板，{len(errors)} 个错误，{len(warnings)} 个提醒")
sys.exit(1 if errors else 0)

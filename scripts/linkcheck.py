"""检查所有模板的来源页、下载链接和镜像，把疑似失效的输出成 Markdown 列表。
国内站点可能屏蔽境外 IP，报出来的只是“疑似”，需要人工确认后再把 status 改成 dead。"""
import urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from common import load_all

UA = "Mozilla/5.0 (sysu-slide-templates link checker)"


def check(url):
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 501):
                continue  # 有些站点不支持 HEAD
            return e.code
        except Exception as e:
            if method == "GET":
                return type(e).__name__
    return "?"


jobs = []
for _, m in load_all():
    if m["status"] == "dead":
        continue
    L = m["links"]
    for kind, url in [("来源", L["page"]), ("下载", L.get("download"))] + [("镜像", u) for u in L.get("mirrors", [])]:
        if url:
            jobs.append((m["id"], kind, url))

with ThreadPoolExecutor(8) as ex:
    results = list(ex.map(lambda j: (j, check(j[2])), jobs))

bad = [(j, s) for j, s in results if not (isinstance(s, int) and s < 400)]
print(f"共检查 {len(jobs)} 个链接，疑似失效 {len(bad)} 个。国内站点可能屏蔽境外访问，请人工复核。\n")
for (tid, kind, url), s in bad:
    print(f"- `{tid}` {kind}：{url} → {s}")

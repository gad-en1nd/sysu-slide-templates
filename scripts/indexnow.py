"""部署后用 IndexNow 通知必应等搜索引擎（必应的数据也供 ChatGPT 搜索、Copilot 使用）。
用法：python scripts/indexnow.py _site/sitemap.xml
密钥文件由 build_site.py 写到站点目录下，密钥要和那边的 INDEXNOW_KEY 一致。"""
import json, re, sys, urllib.error, urllib.request

KEY = "52318036a16508bd5dc6ff3bb576ec8f"
BASE = "https://gad-en1nd.github.io/sysu-slide-templates/"

urls = re.findall(r"<loc>([^<]+)</loc>", open(sys.argv[1], encoding="utf-8").read())
body = json.dumps({"host": "gad-en1nd.github.io", "key": KEY, "keyLocation": f"{BASE}{KEY}.txt",
                   "urlList": [u for u in urls if u.startswith(BASE)]}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", body,
                             {"Content-Type": "application/json; charset=utf-8"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(f"IndexNow 已提交 {len(urls)} 个网址：HTTP {r.status}")
except urllib.error.HTTPError as err:  # 202 表示已收到、待验证密钥；422/403 多半是密钥文件还没生效
    print(f"IndexNow 返回 HTTP {err.code}：{err.read()[:200]!r}")

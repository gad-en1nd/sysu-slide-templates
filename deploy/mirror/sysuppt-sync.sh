#!/bin/bash
# 拉 GitHub 上的最新 main，有新提交就用镜像模式重建站点，原子切换 current。
# 由 sysuppt-sync.timer 以 sysuppt 用户定时运行；手动：sudo systemctl start sysuppt-sync
set -euo pipefail
REPO=/var/lib/sysuppt/repo
WWW=/srv/sysuppt-www
URL=https://github.com/gad-en1nd/sysu-slide-templates.git

if [ ! -d "$REPO/.git" ]; then
  git clone -q --depth 1 --branch main "$URL" "$REPO"
else
  git -C "$REPO" fetch -q --depth 1 origin main
  git -C "$REPO" reset -q --hard FETCH_HEAD
fi
SHA=$(git -C "$REPO" rev-parse --short=12 HEAD)
[ "$(readlink "$WWW/current" 2>/dev/null)" = "releases/$SHA" ] && exit 0

OUT="$WWW/releases/$SHA"
rm -rf "$OUT.tmp"
( cd "$REPO/scripts" && SITE_MIRROR=1 python3 -E -s build_site.py "$OUT.tmp" )
rm -rf "$OUT" && mv "$OUT.tmp" "$OUT"
ln -sfn "releases/$SHA" "$WWW/current.new" && mv -T "$WWW/current.new" "$WWW/current"
echo "已发布 $SHA"
# 只留最近 3 个版本
ls -1dt "$WWW"/releases/*/ | tail -n +4 | xargs -r rm -rf

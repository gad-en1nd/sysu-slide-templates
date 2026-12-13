#!/bin/bash
# 在服务器上以 root 运行一次（幂等）：sudo bash setup.sh   （--no-tls：只装同步，先不配证书和 Nginx）
# 前提：sysuppt.gaden1nd.cn 已解析到本机；阿里云解析子账号（/etc/nanshan/dns.env）有 gaden1nd.cn 权限。
# 不碰其他站点：只新增 sysuppt 用户、/var/lib/sysuppt、/srv/sysuppt-www、30-sysuppt.conf 和自己的证书。
set -euo pipefail
cd "$(dirname "$0")"
D=sysuppt.gaden1nd.cn

rpm -q git >/dev/null || dnf -y -q install git
rpm -q python3-pyyaml >/dev/null || dnf -y -q install python3-pyyaml
id sysuppt >/dev/null 2>&1 || useradd --system --no-create-home --shell /sbin/nologin sysuppt
install -d -o sysuppt -g sysuppt -m 755 /var/lib/sysuppt /srv/sysuppt-www /srv/sysuppt-www/releases
semanage fcontext -l | grep '^/srv/sysuppt-www' >/dev/null || semanage fcontext -a -t httpd_sys_content_t '/srv/sysuppt-www(/.*)?'
restorecon -R /srv/sysuppt-www

install -m 755 sysuppt-sync.sh /usr/local/bin/sysuppt-sync
install -m 644 sysuppt-sync.service sysuppt-sync.timer /etc/systemd/system/
systemctl daemon-reload
systemctl start sysuppt-sync
systemctl enable --now sysuppt-sync.timer
[ "${1:-}" = "--no-tls" ] && { echo "已装同步（未配证书和 Nginx）"; exit 0; }

if [ ! -s /etc/nginx/ssl/$D.crt ]; then
  /root/.acme.sh/acme.sh --issue --dns dns_ali -d $D --keylength ec-256 >/root/sysuppt-acme.log 2>&1 || { tail -20 /root/sysuppt-acme.log; exit 1; }
  /root/.acme.sh/acme.sh --install-cert --ecc -d $D \
    --key-file /etc/nginx/ssl/$D.key --fullchain-file /etc/nginx/ssl/$D.crt \
    --reloadcmd "systemctl reload nginx" >>/root/sysuppt-acme.log 2>&1
  chmod 600 /etc/nginx/ssl/$D.key
fi
install -m 644 nginx-sysuppt.conf /etc/nginx/conf.d/30-sysuppt.conf
nginx -t && systemctl reload nginx
echo "完成：https://$D/"

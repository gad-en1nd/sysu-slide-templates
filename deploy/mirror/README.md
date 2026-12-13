# 自有域名镜像（给百度收录）

主地址是 GitHub Pages。GitHub 屏蔽百度爬虫，所以在 https://sysuppt.gaden1nd.cn/ 放一份镜像：

- 服务器每 15 分钟拉一次 main，有新提交就运行 `SITE_MIRROR=1 python scripts/build_site.py`，原子切换到新版本。仓库不需要存任何服务器密钥。
- 镜像每页 canonical 指向自己（百度只认它），同时对 Google、必应声明 `noindex`，免得和主地址抢。
- 首次部署：把本目录传到服务器，`sudo bash setup.sh`。手动同步：`sudo systemctl start sysuppt-sync`。

## 现状（2026-12-13 上线）
- 服务器：腾讯云香港 43.132.188.71；Nginx `/etc/nginx/conf.d/30-sysuppt.conf`，目录 `/srv/sysuppt-www`，同步用户 `sysuppt`，定时器 `sysuppt-sync.timer`。
- 解析：阿里云 `sysuppt.gaden1nd.cn A 43.132.188.71`。服务器上的解析子账号策略 `nanshan-dns-acme` 已加 gaden1nd.cn（证书 DNS 验证与自动续期也靠它）。
- 证书：acme.sh（Let's Encrypt，ECC），自动续期，装在 `/etc/nginx/ssl/sysuppt.gaden1nd.cn.*`。
- 百度验证标记写在 `scripts/build_site.py` 的 `VERIFY`（镜像分支），删掉会掉验证。

# 自有域名镜像（给百度收录）

主地址是 GitHub Pages。GitHub 屏蔽百度爬虫，所以在 https://sysuppt.gaden1nd.cn/ 放一份镜像：

- 服务器每 15 分钟拉一次 main，有新提交就运行 `SITE_MIRROR=1 python scripts/build_site.py`，原子切换到新版本。仓库不需要存任何服务器密钥。
- 镜像每页 canonical 指向自己（百度只认它），同时对 Google、必应声明 `noindex`，免得和主地址抢。
- 首次部署：把本目录传到服务器，`sudo bash setup.sh`。手动同步：`sudo systemctl start sysuppt-sync`。

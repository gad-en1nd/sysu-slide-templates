# 贡献指南

欢迎补充模板，也欢迎报告失效链接和错误标注。

## 最简单的方式：开 issue

填写 [提交新模板](../../issues/new?template=submit-template.yml) 表单，给出模板名称和来源链接就行，维护者会补全其余信息。

## 直接提 PR

1. 新建 `templates/<id>/meta.yaml`。id 用小写字母、数字和连字符，建议写成“单位简称-特征-年份”，如 `bus-green-2024`、`lingnan-report-2025`。
2. 字段规则见 [schema/meta.schema.json](schema/meta.schema.json)，可以参考现有模板，比如 [templates/bus-green-2024/meta.yaml](templates/bus-green-2024/meta.yaml)。
3. 本地检查：
   ```bash
   pip install -r scripts/requirements.txt
   cd scripts && python validate.py && python build_index.py
   ```
4. 提交 `meta.yaml` 和脚本生成的 `README.md`、`templates/<编号>/README.md`、`site/data.json`。

### 预览图

- **能自动生成的**：在 `preview_source` 里写明来源。PR 合并后，GitHub Actions 会自动渲染并提交预览图。

  | type | 必填字段 | 说明 |
  |---|---|---|
  | `pptx` | `url`，或 `repo` + `path` | 用 LibreOffice 转成 PDF 后截图 |
  | `archive` | `url` | rar/zip，自动解压，取其中最大的 pptx/pdf |
  | `pdf` | `url`，或 `repo` + `path` / `paths` | 已编译好的 PDF |
  | `images` | `repo` + `paths` | 仓库里现成的截图 |
  | `latex` | `repo` + `path` + `engine` | 克隆仓库后编译 |
  | `typst` | `repo` + `path` | 克隆仓库后编译 |
  | `html` | `repo` + `path` | 用无头 Chrome 打印成 PDF |

- **拿不到文件的**（需要关注公众号领取、付费）：可以自己截图，放进 `preview/` 目录，要有 `cover.webp`（1600 px 宽）和 `thumb.webp`（480 px 宽），`pages.webp`（内页拼图）可选。没有预览图的模板不会出现在 README 和图库里，补齐预览图后自动上架。
- 维护者也可以在 Actions 里手动运行“生成预览图”，指定模板 id 重新生成；个别模板缺字体时，在“额外 apt 包”里填 `texlive-fonts-extra` 等。
- 学校、医院站点可能拦截境外访问，CI 下载不了时，可在本机运行 `make_preview.py`（没有 LibreOffice 时会自动改用 PowerPoint 和 PyMuPDF）后提交预览图。

## 来源标注规则

| 标注 | 条件 |
|---|---|
| 🟢 official | 学校、学院、附属医院的官网或官方公众号发布 |
| 🟡 semi-official | 经官方渠道转发但作者声明“非官方”；或由团委、学生会等校内组织整理发布 |
| 🔵 community | 学生、校友个人制作或转发（GitHub、Gitee、Overleaf、CSDN、个人公众号等） |
| ⚪ commercial | 模板站上的**免费**模板；付费模板不收录 |

## 版权

- 默认只收录链接和预览图。许可证明确允许再分发（如 MIT、CC0、CC BY）的小文件可以放进 `templates/<id>/files/`；学校、学院官方渠道免费发放的模板，原始文件上传到 Releases 的 `files` 标签下（文件名用 `<编号>-<配色>.pptx`），在 `archive` 字段列出。两种情况都要设 `redistributable: true`。
- 权利人要求下架时，删除对应条目和预览图。
- 链接失效的不要删除，把 `status` 改成 `dead`（README 和图库会自动隐藏）。有新版取代时，旧版改为 `superseded`。

## 定期维护

- 每周一自动巡检链接，发现疑似失效会开 issue。国内站点可能屏蔽境外访问，需要人工复核。
- 每年 3 月、9 月关注“中山大学”公众号的新学期模板。

# 中山大学演示模板库：框架方案（待拍板）

> 2026-12-11 草案。清单数据见 `research/inventory.json`（内外网合计 52 条，去掉 2 个 Gitee 镜像后 50 条）。

## 1. 仓库定位

一个**索引型**模板库：每个模板一张“卡片”，包括来源标注、预览图和获取方式。默认**不转存**原始模板文件，只有许可证明确允许再分发的才收录文件本体。

暂定仓库名：`gad-en1nd/sysu-slide-templates`，公开仓库。

## 2. 目录结构

```
sysu-slide-templates/
├── templates/                    # 一个模板一个文件夹
│   └── bus-green-2024/           # ID：<单位简称>-<特征>-<年份>
│       ├── meta.yaml             # 元数据（唯一真相来源）
│       ├── preview/
│       │   ├── cover.webp        # 封面，1600 px 宽
│       │   └── pages.webp        # 2×3 内页拼图
│       └── files/                # 仅限可再分发的模板（MIT / CC0 / CC BY 等）
├── schema/meta.schema.json       # 元数据校验规则
├── scripts/
│   ├── validate.py               # 校验所有 meta.yaml
│   ├── build_index.py            # 生成 README 总表和网页索引数据
│   └── make_preview.py           # 从 pptx / pdf / tex / typ 生成预览图
├── site/                         # GitHub Pages 图库（可筛选）
├── .github/
│   ├── ISSUE_TEMPLATE/submit-template.yml   # “提交新模板”表单
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/
│       ├── ci.yml                # PR 时：校验 + 生成预览 + 更新索引
│       └── linkcheck.yml         # 每周检查链接，失效的自动开 issue
├── README.md                     # 自动生成的总表（按单位、类别分组）
├── CONTRIBUTING.md
└── LICENSE                       # 代码 MIT；元数据 CC0；预览图版权归原作者
```

## 3. 元数据字段（meta.yaml）

| 字段 | 说明 | 取值 |
|---|---|---|
| `id` | 唯一标识 | 如 `bus-green-2024` |
| `name` | 模板名（按来源原文） | |
| `unit` | 所属单位 | 中山大学 / 管理学院 / 物理与天文学院 / 附属医院… |
| `unit_type` | 单位类别 | university / school / hospital / institute |
| `official` | 官方程度 | official / semi-official / community / commercial |
| `category` | 用途，可多选 | general / defense / proposal / academic-report / course / party / anniversary / institutional |
| `format` | 格式 | pptx / potx / keynote / beamer / typst / html |
| `aspect` | 页面比例 | 16:9 / 4:3 |
| `colors` | 主色 | 中大绿、中大红… |
| `get` | 获取方式 | direct（直链）/ repo / follow-to-get（关注公众号）/ paid |
| `links` | 页面、直链、镜像 | |
| `license` | 许可 | SPDX 名称，或 `unknown` |
| `redistributable` | 能否收录文件本体 | true / false |
| `published` / `added` | 发布、入库时间 | YYYY-MM |
| `status` | 状态 | active / dead / superseded |
| `verified_by` | 谁核实的 | 人名 / bot + 日期 |

## 4. 来源标注规则

- **official**：学校、学院、附属医院的官网或官方公众号发布（如党委宣传部每年的新学期模板、校庆网站模板、管理学院官网模板）。
- **semi-official**：校内组织或老师个人制作、经官方渠道转发，但作者声明“非官方”（如“中大学工”发的百年校庆 4.0）。
- **community**：学生或校友的开源作品（GitHub、Gitee、Overleaf）。
- **commercial**：模板站上的商业或带水印模板。

README 和网页上用徽章区分：🟢 官方 / 🟡 半官方 / 🔵 社区 / ⚪ 商业。

## 5. 预览图

- 统一生成封面加 6 页内页拼图，格式 WebP，单张不超过 300 KB。
- **CI 自动生成**：PR 里附上模板文件，或者给出能下载的直链、仓库地址，GitHub Actions 就用 LibreOffice（pptx）、TeX Live（Beamer）、Typst 渲染出 PDF，再截图生成预览，渲染用完的文件不入库。
- **拿不到文件的**（需要关注公众号领取、付费）：由维护者手动领取、截图，或者用来源页面上的官方效果图并注明出处。
- 已知限制：LibreOffice 渲染 pptx 时字体和动画会有偏差，需要的话用本机 PowerPoint 导出覆盖。

## 6. 索引与浏览

- **README 总表**：由脚本自动生成，按“全校 → 学院 → 附属医院”分组，每行有缩略图、徽章、格式、获取方式和链接。
- **GitHub Pages 图库**：卡片网格，可以按单位、官方程度、用途、格式筛选，点开看大图。

## 7. 持续加入新模板

1. 任何人填写 issue 表单（模板名、链接、单位、用途），维护者确认后由机器人生成 PR。熟悉 Git 的人也可以直接提 PR。
2. CI 校验元数据、生成预览、更新 README 和网页。
3. 每周链接巡检，失效的自动开 issue，确认后标为 `dead`。
4. 每年 3 月、9 月关注党委宣传部的新学期模板，按年份另存一条，旧版标为 `superseded`。

## 8. 首批收录（50 条）

| 官方程度 | 条数 | 代表 |
|---|---|---|
| official | 12 | 党委宣传部 2025、2026 新学期模板，校庆网站绿色、红色模板，管理学院 5 套，附属医院伦理汇报模板 |
| semi-official | 2 | 百年校庆 4.0，团委合集 |
| community | 28 | GitHub 18 个、Gitee、Overleaf、CSDN、公众号分享 |
| commercial | 8 | 模板站 |

格式：pptx 22、Beamer 19、压缩包 6、HTML 1、Typst 1、未知 1。

## 9. 需要拍板的事

1. **文件本体收不收录**：默认只收录许可证明确允许再分发的，其他只放链接和预览图。要不要更保守，一律只放链接？
2. **预览图的版权**：官方模板和没写许可证的社区模板，截图预览算合理使用，但仍有被要求删除的可能。README 写一条“权利人要求即下架”可以吗？
3. **商业模板站的条目**收不收：建议只收免费的，并标 ⚪，付费的不收。
4. **附属医院的伦理会议汇报模板**这类业务模板收不收：建议收，单独归为 `institutional` 类。
5. **公众号领取的官方模板**：需要你（或我在你同意后）关注公众号领取，才能做预览图。还是先只放来源页链接？
6. **仓库名和账号**：`gad-en1nd/sysu-slide-templates` 可以吗？
7. **网页图库**：首版就做 GitHub Pages，还是先只做 README 总表？

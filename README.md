# markdown-to-xhs-note-convertor

将 Markdown 文章转换为小红书 / RedNote 图文笔记卡片的 Code Agent Skill。它既可以作为普通命令行工具使用，也可以放入 Claude Code、Codex、GitHub Copilot 或其他支持本地 Skill / Agent 指令的代码助手中调用。

![示例效果](examples/demo_cards/01_cover.png)

## 适合做什么

- 把博客、学习笔记、技术文档转换为小红书图片卡片
- 批量生成统一尺寸、统一风格的社交媒体图文素材
- 给 Claude Code、Codex 等 Code Agent 提供一个可复用的 Markdown 转图工具
- 在仓库内沉淀固定的内容生产工作流，减少重复提示词和手工排版

## 核心能力

- **Markdown 转图片**：输入 `.md` 文件，输出多张 PNG 卡片
- **小红书规格**：默认生成 1080 x 1440 px，适合 3:4 图文笔记
- **智能分页**：基于浏览器实际渲染高度分页，避免内容被截断
- **标题保护**：标题不会孤立出现在页面底部
- **手动分页**：支持 `<!-- pagebreak -->` 强制换页
- **多主题**：内置 `warm`、`cool`、`green`、`dark`、`xiaohongshu`、`zhihu`、`notion`、`douyin`
- **内容增强**：支持表格、代码块、引用、任务列表、Emoji 和 LaTeX 公式
- **数量适配**：超过图片数量上限时自动缩小字号，默认上限为 18 张

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 转换 Markdown

```bash
python scripts/convert.py examples/demo.md
```

默认输出目录为 Markdown 文件同级的 `<文件名>_cards/`。例如 `examples/demo.md` 会输出到 `examples/demo_cards/`。

### 3. 常用命令

```bash
# 使用默认 warm 主题
python scripts/convert.py my-article.md

# 使用小红书粉色主题
python scripts/convert.py my-article.md --theme xiaohongshu

# 指定输出目录
python scripts/convert.py my-article.md --output ./output_cards

# 使用 notion 主题并限制最多 10 张图片
python scripts/convert.py my-article.md --theme notion --max-images 10
```

## CLI 参数

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `markdown_file` | 输入 Markdown 文件路径 | 必填 |
| `--output, -o` | 输出目录 | `<文件名>_cards/` |
| `--theme, -t` | 卡片主题 | `warm` |
| `--max-images, -m` | 最大图片数量，超出后自动缩小字号重试 | `18` |

## 主题

| 主题 | 风格 |
| --- | --- |
| `warm` | 暖色笔记 |
| `cool` | 冷色技术文档 |
| `green` | 清新学习笔记 |
| `dark` | 暗色科技感 |
| `xiaohongshu` | 小红书经典粉色 |
| `zhihu` | 知乎蓝 |
| `notion` | Notion 简约风 |
| `douyin` | 抖音暗色风格 |

## Markdown 写法

### 标题

脚本会读取第一个一级标题作为封面标题：

```markdown
# 我的文章标题

这里是正文内容。
```

### 手动分页

在需要强制换页的位置加入：

```markdown
<!-- pagebreak -->
```

### 任务列表

```markdown
- [x] 完成选题
- [ ] 发布图文
```

### LaTeX 公式

```markdown
行内公式：$E = mc^2$

$$
f(x) = \frac{1}{\sigma\sqrt{2\pi}} e^{-\frac{(x-\mu)^2}{2\sigma^2}}
$$
```

公式渲染依赖 KaTeX CDN，转换包含公式的文章时需要可访问网络资源。

## 作为 Code Agent Skill 使用

这个仓库的 `SKILL.md` 是给 Agent 读取的技能说明，`scripts/convert.py` 是实际执行入口，`assets/templates/` 是渲染模板。将这三部分一起放入目标 Agent 的技能目录即可复用。

推荐目录名：

```text
markdown-to-xhs-note-convertor/
├── SKILL.md
├── scripts/
│   └── convert.py
└── assets/
    └── templates/
        ├── cover.html
        └── content.html
```

### Claude Code / Codex

将本项目作为一个本地 Skill 目录放入对应工具的 skills 目录后，可以直接让 Agent 调用：

```text
把 docs/article.md 转成小红书图片卡片，使用 xiaohongshu 主题
```

Agent 应执行类似命令：

```bash
python <skill_dir>/scripts/convert.py docs/article.md --theme xiaohongshu
```

### GitHub Copilot Agent Skill

可以将 `SKILL.md`、`scripts/`、`assets/` 放入仓库内的 Skill 目录，例如：

```text
.github/skills/markdown-to-xhs-note-convertor/
├── SKILL.md
├── scripts/
│   └── convert.py
└── assets/
    └── templates/
        ├── cover.html
        └── content.html
```

然后在 Copilot Chat 中描述输入文件、主题和输出目录即可。

## 项目结构

```text
markdown-to-xhs-note-convertor/
├── README.md
├── SKILL.md
├── LICENSE
├── requirements.txt
├── scripts/
│   └── convert.py
├── assets/
│   └── templates/
│       ├── cover.html
│       └── content.html
└── examples/
    ├── demo.md
    └── demo_cards/
        ├── 01_cover.png
        ├── 02_page.png
        └── 03_page.png
```

## 依赖

- Python 3.10+
- markdown-it-py
- Jinja2
- Playwright
- Chromium browser for Playwright
- KaTeX CDN for formula rendering

## 输出结果

- 图片格式：PNG
- 图片尺寸：1080 x 1440 px
- 第一张：封面卡片
- 后续图片：正文卡片
- 页脚包含页码和阅读进度条

## License

MIT License

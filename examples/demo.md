# Markdown 转小红书卡片 Demo

这是一个示例文档，展示 md-to-xiaohongshu 工具的转换效果。

## 什么是 md-to-xiaohongshu？

一个将 Markdown 文章自动转换为 **小红书风格图片卡片** 的工具。只需要一行命令，就能把你的笔记、博客变成精美的社交媒体图片！

## 核心特性

- **智能分页**：基于像素高度精确分页，每张卡片内容饱满
- **公式渲染**：通过 KaTeX 完美呈现数学公式
- **8 套主题**：从温暖到冷酷，总有你喜欢的风格
- **自动适配**：文章太长？自动缩小字号压缩到 18 张以内

## 数学公式示例

行内公式：能量质量方程 $E = mc^2$，欧拉公式 $e^{i\pi} + 1 = 0$。

块级公式——高斯分布的概率密度函数：

$$
f(x) = \frac{1}{\sigma\sqrt{2\pi}} e^{-\frac{(x-\mu)^2}{2\sigma^2}}
$$

## 任务列表

- [x] 安装 Python 依赖
- [x] 安装 Playwright 浏览器
- [ ] 选择喜欢的主题
- [ ] 转换第一篇文章
- [ ] 发布到小红书 🎉

## 快速开始

```bash
pip install -r requirements.txt
playwright install chromium
python scripts/convert.py demo.md --theme xiaohongshu
```

> 💡 小贴士：如果你的文章包含数学公式，转换时需要联网加载 KaTeX 渲染引擎。

就是这么简单！快来试试吧 ✨

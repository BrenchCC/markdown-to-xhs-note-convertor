#!/usr/bin/env python3
"""
Markdown 转 RedNote（小红书）图片卡片（v2 - 基于渲染高度的智能分页）

用法: python convert.py <markdown_file> [--output <dir>] [--theme <name>]

将 Markdown 文章拆分为多张 1080x1440 的 RedNote（小红书）风格图片卡片。
支持基于实际渲染高度的精确分页、内容完整性保护、手动分页标记。
"""

import argparse
import asyncio
import re
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markdown_it import MarkdownIt
from playwright.async_api import async_playwright

# ---------- 配置 ----------

CARD_WIDTH = 1080
CARD_HEIGHT = 1440

# 内容区可用高度保守估算。
# 模板、字体和 KaTeX 渲染会造成测量误差，尤其是长列表和公式页。
# 这里保留更大的底部安全边距，避免正文被 footer 截断。
CONTENT_AVAILABLE_HEIGHT = 920

# 标题与后续内容的最小保持距离（px）
# 如果标题放下后剩余不足此值，标题移到下一页
HEADING_KEEP_WITH_MIN = 150

# 手动分页标记
PAGEBREAK_MARKER = "<!-- pagebreak -->"

# RedNote（小红书）最大图片数量
XHS_MAX_IMAGES = 18

# 自动适配时的字号缩放范围
FONT_SCALE_MIN = 0.70
FONT_SCALE_STEP = 0.05

# 主题配色方案
THEMES = {
    "warm": {
        "bg_color": "#FFF5E6",
        "accent_color": "#FF6B6B",
        "title_color": "#2D2D2D",
        "heading_color": "#1A1A1A",
        "text_color": "#2D2D2D",
        "subtitle_color": "#666666",
    },
    "cool": {
        "bg_color": "#EEF4FF",
        "accent_color": "#4A90D9",
        "title_color": "#1A2A3A",
        "heading_color": "#1A2A3A",
        "text_color": "#2D3A4A",
        "subtitle_color": "#6A7A8A",
    },
    "green": {
        "bg_color": "#F0F9F0",
        "accent_color": "#4CAF50",
        "title_color": "#1B3D1B",
        "heading_color": "#1B3D1B",
        "text_color": "#2D3D2D",
        "subtitle_color": "#5A7A5A",
    },
    "dark": {
        "bg_color": "#1A1A2E",
        "accent_color": "#E94560",
        "title_color": "#EEEEFF",
        "heading_color": "#EEEEFF",
        "text_color": "#CCCCDD",
        "subtitle_color": "#8888AA",
    },
    "xiaohongshu": {
        "bg_color": "#FFF0F3",
        "accent_color": "#FE2C55",
        "title_color": "#2D2D2D",
        "heading_color": "#1A1A1A",
        "text_color": "#333333",
        "subtitle_color": "#888888",
    },
    "zhihu": {
        "bg_color": "#F6F9FC",
        "accent_color": "#0066FF",
        "title_color": "#1A1A1A",
        "heading_color": "#1A1A1A",
        "text_color": "#2D2D2D",
        "subtitle_color": "#8590A6",
    },
    "notion": {
        "bg_color": "#FFFFFF",
        "accent_color": "#2D2D2D",
        "title_color": "#171717",
        "heading_color": "#171717",
        "text_color": "#37352F",
        "subtitle_color": "#9B9A97",
    },
    "douyin": {
        "bg_color": "#161823",
        "accent_color": "#FE2C55",
        "title_color": "#FFFFFF",
        "heading_color": "#FFFFFF",
        "text_color": "#E8E8E8",
        "subtitle_color": "#8A8B91",
    },
}

# ---------- Markdown 解析 ----------

def extract_title_and_body(md_text: str) -> tuple[str, str]:
    """从 Markdown 中提取第一个 H1 作为标题，剩余作为正文。"""
    lines = md_text.strip().split("\n")
    title = ""
    body_start = 0

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = stripped[2:].strip()
            body_start = i + 1
            break

    if not title:
        plain = re.sub(r"[#*_`\[\]()]", "", md_text[:60]).strip()
        title = plain[:20] + ("..." if len(plain) > 20 else "")
        body_start = 0

    body = "\n".join(lines[body_start:]).strip()
    return title, body


def split_md_into_blocks(md_text: str) -> list[dict]:
    """
    将 Markdown 正文拆分为独立的内容块（block）。
    每个 block 包含：type（heading/paragraph/list/code/blockquote/pagebreak）和 md 原文。
    这是分页的最小单位。
    """
    blocks: list[dict] = []
    lines = md_text.split("\n")
    current_lines: list[str] = []
    current_type = "paragraph"
    in_code_block = False

    def flush():
        nonlocal current_lines, current_type
        text = "\n".join(current_lines).strip()
        if text:
            blocks.append({"type": current_type, "md": text})
        current_lines = []
        current_type = "paragraph"

    for line in lines:
        stripped = line.strip()

        # 手动分页标记
        if stripped == PAGEBREAK_MARKER:
            flush()
            blocks.append({"type": "pagebreak", "md": ""})
            continue

        # 代码块开始/结束
        if stripped.startswith("```"):
            if in_code_block:
                current_lines.append(line)
                in_code_block = False
                flush()
                continue
            else:
                flush()
                in_code_block = True
                current_type = "code"
                current_lines.append(line)
                continue

        if in_code_block:
            current_lines.append(line)
            continue

        # 空行 → 结束当前块
        if not stripped:
            if current_lines:
                flush()
            continue

        # 标题
        if re.match(r"^#{1,6}\s+", stripped):
            flush()
            blocks.append({"type": "heading", "md": stripped})
            continue

        # 引用块
        if stripped.startswith(">"):
            if current_type != "blockquote":
                flush()
                current_type = "blockquote"
            current_lines.append(line)
            continue

        # 列表项（无序 / 有序）
        if re.match(r"^[-*+]\s+", stripped) or re.match(r"^\d+\.\s+", stripped):
            if current_type != "list":
                flush()
                current_type = "list"
            current_lines.append(line)
            continue

        # 普通段落
        if current_type not in ("paragraph",):
            flush()
        current_lines.append(line)

    # 文件末尾
    if in_code_block:
        flush()
    elif current_lines:
        flush()

    return blocks


# ---------- HTML 渲染 ----------

_md_renderer = MarkdownIt("commonmark", {"html": True}).enable("table")


def _postprocess_tasklist(html: str) -> str:
    """将 [ ] 和 [x] 列表项转换为带样式的 checkbox。"""
    # 未勾选: <li>[ ] text → <li class="task-item"><span class="checkbox">☐</span> text
    html = re.sub(
        r'<li>\s*\[ \]\s*',
        '<li class="task-item"><span class="checkbox unchecked">☐</span> ',
        html,
    )
    # 已勾选: <li>[x] text → <li class="task-item done"><span class="checkbox checked">☑</span> text
    html = re.sub(
        r'<li>\s*\[x\]\s*',
        '<li class="task-item done"><span class="checkbox checked">☑</span> ',
        html,
        flags=re.IGNORECASE,
    )
    return html


def _protect_latex(md_text: str) -> tuple[str, list[tuple[str, str]]]:
    """在 markdown-it 处理前，将 LaTeX 公式替换为占位符，防止被转义破坏。"""
    placeholders: list[tuple[str, str]] = []  # (placeholder, original)
    counter = [0]

    def _replace(match):
        idx = counter[0]
        counter[0] += 1
        placeholder = f"LATEXPH{idx}X"
        placeholders.append((placeholder, match.group(0)))
        return placeholder

    # 顺序重要：先处理块级（贪心优先），再处理行内
    # 1. 块级 $$...$$ （可跨行）
    md_text = re.sub(r'\$\$([\s\S]+?)\$\$', _replace, md_text)
    # 2. 块级 \[...\]（可跨行）
    md_text = re.sub(r'\\\[([\s\S]+?)\\\]', _replace, md_text)
    # 3. 行内 \(...\)
    md_text = re.sub(r'\\\((.+?)\\\)', _replace, md_text)
    # 4. 行内 $...$（单行，非空，非 $$）
    md_text = re.sub(r'(?<!\$)\$(?!\$|\s)([^\$\n]+?)(?<!\s)\$(?!\$)', _replace, md_text)

    return md_text, placeholders


def _restore_latex(html: str, placeholders: list[tuple[str, str]]) -> str:
    """将占位符替换回原始 LaTeX 公式文本。"""
    for placeholder, original in placeholders:
        html = html.replace(placeholder, original)
    return html


def render_md_to_html(md_text: str) -> str:
    """将 Markdown 片段渲染为 HTML，保护 LaTeX 公式并后处理任务列表。"""
    md_text, placeholders = _protect_latex(md_text)
    html = _md_renderer.render(md_text)
    html = _postprocess_tasklist(html)
    html = _restore_latex(html, placeholders)
    return html


def build_measure_html(
    blocks_html: list[str], theme: dict, template_dir: Path, font_scale: float = 1.0
) -> str:
    """
    构建一个测量用的 HTML 页面：每个 block 用 <div class="measure-block"> 包裹，
    通过 Playwright 读取每个 block 的 offsetHeight。
    """
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    content_tpl = env.get_template("content.html")

    # 将所有 block 拼在一起，每个用 measure-block 包裹
    wrapped = []
    for i, html in enumerate(blocks_html):
        wrapped.append(f'<div class="measure-block" data-idx="{i}">{html}</div>')

    combined_html = "\n".join(wrapped)

    # 渲染完整模板，但不限制高度（用于测量）
    page_html = content_tpl.render(
        article_title="测量",
        content=combined_html,
        current_page=1,
        total_pages=1,
        progress_pct=50,
        font_scale=font_scale,
        **theme,
    )

    # 移除 body 的 overflow:hidden 和固定高度，让内容自然撑开
    page_html = page_html.replace(
        f"height: {CARD_HEIGHT}px;",
        "height: auto; min-height: 0;",
    )
    page_html = page_html.replace("overflow: hidden;", "overflow: visible;")

    return page_html


async def measure_block_heights(
    blocks_html: list[str],
    theme: dict,
    template_dir: Path,
    font_scale: float = 1.0,
) -> list[int]:
    """用 Playwright 实际渲染，测量每个 block 的高度（px）。"""
    measure_html = build_measure_html(blocks_html, theme, template_dir, font_scale)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            viewport={"width": CARD_WIDTH, "height": 800},
            device_scale_factor=1,
        )
        await page.set_content(measure_html, wait_until="networkidle")

        # 读取每个 measure-block 的 offsetHeight
        heights = await page.evaluate("""
            () => {
                const blocks = document.querySelectorAll('.measure-block');
                return Array.from(blocks).map(b => b.offsetHeight);
            }
        """)

        await browser.close()

    return heights


def paginate_by_height(
    blocks: list[dict],
    blocks_html: list[str],
    heights: list[int],
    max_height: int = CONTENT_AVAILABLE_HEIGHT,
) -> list[list[int]]:
    """
    基于实际渲染高度进行分页。返回每页包含的 block 索引列表。

    规则：
    1. 累加 block 高度，超过 max_height 时换页
    2. heading 类型的 block 如果放下后剩余空间不足 HEADING_KEEP_WITH_MIN，移到下一页
    3. pagebreak 类型强制换页
    """
    pages: list[list[int]] = []
    current_page: list[int] = []
    current_height = 0

    for i, block in enumerate(blocks):
        # 手动分页标记
        if block["type"] == "pagebreak":
            if current_page:
                pages.append(current_page)
                current_page = []
                current_height = 0
            continue

        h = heights[i] if i < len(heights) else 0

        # 标题完整性保护：标题放下后剩余空间不足，移到下一页
        if block["type"] == "heading" and current_page:
            remaining_after = max_height - current_height - h
            if remaining_after < HEADING_KEEP_WITH_MIN:
                pages.append(current_page)
                current_page = []
                current_height = 0

        # 当前页放不下这个 block
        if current_height + h > max_height and current_page:
            pages.append(current_page)
            current_page = []
            current_height = 0

        current_page.append(i)
        current_height += h

    if current_page:
        pages.append(current_page)

    return pages


def build_final_html_pages(
    title: str,
    blocks: list[dict],
    blocks_html: list[str],
    page_indices: list[list[int]],
    template_dir: Path,
    theme: dict,
    font_scale: float = 1.0,
) -> list[str]:
    """根据分页结果，生成最终的 HTML 页面（封面 + 正文页）。"""
    env = Environment(loader=FileSystemLoader(str(template_dir)))
    cover_tpl = env.get_template("cover.html")
    content_tpl = env.get_template("content.html")

    total_pages = len(page_indices) + 1  # +1 for cover
    html_list: list[str] = []

    # 封面
    first_blocks_text = ""
    if page_indices and page_indices[0]:
        for idx in page_indices[0]:
            first_blocks_text += re.sub(r"[#*_`\[\]()>~\-]", "", blocks[idx]["md"]) + " "
    subtitle = first_blocks_text.strip()[:60]
    if len(first_blocks_text.strip()) > 60:
        subtitle += "..."

    cover_html = cover_tpl.render(
        title=title,
        subtitle=subtitle,
        total_pages=total_pages,
        font_scale=font_scale,
        **theme,
    )
    html_list.append(cover_html)

    # 正文页
    for i, indices in enumerate(page_indices):
        page_num = i + 2
        content_fragments = [blocks_html[idx] for idx in indices]
        content_html = "\n".join(content_fragments)
        progress_pct = int((page_num / total_pages) * 100)

        page_html = content_tpl.render(
            article_title=title,
            content=content_html,
            current_page=page_num,
            total_pages=total_pages,
            progress_pct=progress_pct,
            font_scale=font_scale,
            **theme,
        )
        html_list.append(page_html)

    return html_list


# ---------- 截图 ----------

async def capture_screenshots(
    html_pages: list[str],
    output_dir: Path,
) -> list[Path]:
    """用 Playwright 将 HTML 页面截图为 PNG。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    image_paths: list[Path] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(
            viewport={"width": CARD_WIDTH, "height": CARD_HEIGHT},
            device_scale_factor=1,
        )

        for i, html in enumerate(html_pages):
            await page.set_content(html, wait_until="networkidle")
            filename = f"{i + 1:02d}_{'cover' if i == 0 else 'page'}.png"
            filepath = output_dir / filename
            await page.screenshot(path=str(filepath), full_page=False)
            image_paths.append(filepath)
            print(f"  ✅ 已生成: {filename}")

        await browser.close()

    return image_paths


# ---------- 主入口 ----------

def convert(
    md_file: str,
    output_dir: str | None = None,
    theme_name: str = "warm",
    max_images: int = XHS_MAX_IMAGES,
):
    md_path = Path(md_file)
    if not md_path.exists():
        print(f"❌ 文件不存在: {md_file}")
        sys.exit(1)

    md_text = md_path.read_text(encoding="utf-8")

    # 解析
    title, body = extract_title_and_body(md_text)
    print(f"📝 标题: {title}")

    # 拆分为内容块
    blocks = split_md_into_blocks(body)
    print(f"📦 解析出 {len(blocks)} 个内容块")

    # 将每个 block 的 Markdown 转为 HTML
    blocks_html: list[str] = []
    for block in blocks:
        if block["type"] == "pagebreak":
            blocks_html.append("")
        else:
            blocks_html.append(render_md_to_html(block["md"]))

    # 主题
    theme = THEMES.get(theme_name, THEMES["warm"])
    if theme_name not in THEMES:
        print(f"⚠️  未知主题 '{theme_name}'，使用默认主题 'warm'")

    # 模板目录
    script_dir = Path(__file__).parent
    template_dir = script_dir / ".." / "assets" / "templates"
    template_dir = template_dir.resolve()

    # 用 Playwright 测量每个 block 的渲染高度，支持自动缩放以满足图片数上限
    font_scale = 1.0
    while True:
        scale_label = f" (缩放 {font_scale:.0%})" if font_scale < 1.0 else ""
        print(f"📏 正在测量内容块渲染高度{scale_label}...")
        heights = asyncio.run(
            measure_block_heights(blocks_html, theme, template_dir, font_scale)
        )

        if font_scale == 1.0:
            for i, block in enumerate(blocks):
                h = heights[i] if i < len(heights) else 0
                label = block["md"][:30].replace("\n", " ")
                print(f"   [{block['type']:>10}] {h:4d}px | {label}...")

        # 基于渲染高度分页
        page_indices = paginate_by_height(blocks, blocks_html, heights)
        total = len(page_indices) + 1  # +1 封面

        if total <= max_images or font_scale <= FONT_SCALE_MIN:
            break

        # 超限 → 缩小字号重试
        font_scale = round(font_scale - FONT_SCALE_STEP, 2)
        print(f"⚠️  {total} 张图片超过上限 {max_images}，尝试缩放字号到 {font_scale:.0%}")

    if font_scale < 1.0:
        print(f"🔧 最终字号缩放: {font_scale:.0%}")
    print(f"📄 共分为 {len(page_indices)} 页正文 + 1 页封面 = {len(page_indices) + 1} 张图片")

    # 生成最终 HTML
    html_pages = build_final_html_pages(
        title, blocks, blocks_html, page_indices, template_dir, theme, font_scale
    )

    # 输出目录：默认在 markdown 文件所在目录下创建 <文件名>_cards/
    if output_dir:
        out_path = Path(output_dir)
    else:
        out_path = md_path.parent / f"{md_path.stem}_cards"

    # 截图
    print(f"📸 开始生成图片到: {out_path}")
    image_paths = asyncio.run(capture_screenshots(html_pages, out_path))

    print(f"\n🎉 完成！共生成 {len(image_paths)} 张图片:")
    for p in image_paths:
        print(f"   {p}")


def main():
    parser = argparse.ArgumentParser(
        description="将 Markdown 文章转换为 RedNote（小红书）风格图片卡片"
    )
    parser.add_argument("markdown_file", help="Markdown 文件路径")
    parser.add_argument(
        "--output", "-o",
        help="输出目录（默认: markdown文件同目录下的 <文件名>_cards/）",
    )
    parser.add_argument(
        "--theme", "-t",
        default="warm",
        choices=list(THEMES.keys()),
        help="配色主题（默认: warm）",
    )
    parser.add_argument(
        "--max-images", "-m",
        type=int,
        default=XHS_MAX_IMAGES,
        help=f"最大图片数量，超过会自动缩小字号（默认: {XHS_MAX_IMAGES}）",
    )
    args = parser.parse_args()
    convert(args.markdown_file, args.output, args.theme, args.max_images)


if __name__ == "__main__":
    main()

---
name: markdown-to-xhs-note-convertor
description: "Convert Markdown articles into Xiaohongshu / RedNote note-card images. Use when a user wants to turn Markdown, notes, docs, blog posts, study notes, or technical articles into 小红书/RedNote-style PNG cards. This skill can be used by Claude Code, Codex, GitHub Copilot, and other code agents that can run local scripts."
argument-hint: "Provide a Markdown file path, optional theme, output directory, and max image count."
---

# markdown-to-xhs-note-convertor

## Purpose

Convert a Markdown article into Xiaohongshu / RedNote-style PNG note cards. The output is suitable for image-based social posts and defaults to 1080 x 1440 px cards.

Use this skill when the user asks to:

- convert Markdown to 小红书 / RedNote image cards
- turn notes, blog posts, study notes, or docs into social media card images
- generate card-style PNGs from a `.md` file
- create xhs, Xiaohongshu, 小红书, RedNote, or image-note assets
- reuse this repository as a local skill for Claude Code, Codex, GitHub Copilot, or another code agent

## Files

- `scripts/convert.py`: main conversion script
- `assets/templates/cover.html`: cover-card template
- `assets/templates/content.html`: content-card template
- `requirements.txt`: Python dependencies
- `examples/demo.md`: example Markdown input

## Dependencies

Before running the converter in a fresh environment, install:

```bash
pip install -r requirements.txt
playwright install chromium
```

The converter uses:

- Python 3.10+
- markdown-it-py
- Jinja2
- Playwright
- Chromium for screenshot rendering
- KaTeX CDN for LaTeX rendering

If the Markdown contains LaTeX formulas, network access may be needed so the rendered page can load KaTeX assets from CDN.

## Command

Run the converter with:

```bash
python scripts/convert.py <markdown_file> [--output <dir>] [--theme <name>] [--max-images <n>]
```

When this skill is installed inside another tool-specific skill directory, run the script through that skill path:

```bash
python <skill_dir>/scripts/convert.py <markdown_file> [--output <dir>] [--theme <name>] [--max-images <n>]
```

## Arguments

- `markdown_file`: required Markdown input file
- `--output, -o`: output directory. Defaults to `<markdown_stem>_cards/` next to the input file
- `--theme, -t`: visual theme. Defaults to `warm`
- `--max-images, -m`: maximum number of cards. Defaults to `18`

## Themes

Available themes:

- `warm`
- `cool`
- `green`
- `dark`
- `xiaohongshu`
- `zhihu`
- `notion`
- `douyin`

Use `xiaohongshu` when the user explicitly asks for a 小红书-style visual. Use `warm` when no theme is specified.

## Output

The script generates PNG files:

- `01_cover.png` for the cover
- `02_page.png`, `03_page.png`, and later files for content pages

The default card size is 1080 x 1440 px. Each content card includes page numbering and a progress bar.

## Markdown Support

Supported content includes:

- headings
- paragraphs
- ordered and unordered lists
- task lists with `- [x]` and `- [ ]`
- blockquotes
- fenced code blocks
- tables
- Emoji
- inline and block LaTeX
- manual page breaks with `<!-- pagebreak -->`

The first H1 heading is used as the cover title. If no H1 exists, the script derives a short title from the beginning of the document.

## Agent Workflow

When using this skill as a code agent:

1. Locate the Markdown input file requested by the user.
2. Confirm dependencies are available when needed.
3. Choose a theme:
   - use the user's requested theme if provided
   - use `xiaohongshu` for explicit 小红书 / RedNote styling
   - otherwise use `warm`
4. Run `scripts/convert.py` with the chosen options.
5. Report the output directory and generated image count.

Do not rewrite the source Markdown unless the user explicitly asks for content editing. For conversion requests, preserve the user's Markdown and only generate image cards.

## Examples

```bash
python scripts/convert.py examples/demo.md
```

```bash
python scripts/convert.py docs/article.md --theme xiaohongshu
```

```bash
python scripts/convert.py docs/article.md --output ./xhs_cards --theme notion --max-images 10
```

## Notes For Installation As A Skill

Keep these files together when copying this skill into another repository or agent skill directory:

```text
SKILL.md
scripts/convert.py
assets/templates/cover.html
assets/templates/content.html
requirements.txt
```

Recommended skill directory name:

```text
markdown-to-xhs-note-convertor
```

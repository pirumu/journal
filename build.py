#!/usr/bin/env python3
"""
pirumu::blog — Static Site Builder
================================
Write posts in content/*.md → run `python3 build.py` → generates everything.

Frontmatter format:
---
title_vi: Tiêu đề tiếng Việt
title_en: English Title
date: 2026-03-27
tags: [rust, math]
excerpt_vi: Mô tả ngắn tiếng Việt...
excerpt_en: Short English description...
---

Markdown content here. Supports:
- Standard Markdown (headers, bold, italic, links, lists, blockquotes)
- Code blocks with ```rust syntax highlighting
- KaTeX math: $inline$ and $$display$$
- Bilingual blocks: :::vi ... ::: and :::en ... :::
"""

import os
import re
import glob
import json
import markdown
from datetime import datetime

# ── Paths ──────────────────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT_DIR = os.path.join(ROOT, "content")
POSTS_DIR = os.path.join(ROOT, "posts")
os.makedirs(POSTS_DIR, exist_ok=True)


# ── Parse frontmatter ──────────────────────────────────
def parse_frontmatter(text):
    """Extract YAML-like frontmatter and body from markdown text."""
    if not text.startswith("---"):
        return {}, text

    end = text.find("---", 3)
    if end == -1:
        return {}, text

    fm_text = text[3:end].strip()
    body = text[end + 3 :].strip()

    meta = {}
    for line in fm_text.split("\n"):
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()

        # Parse list: [rust, math]
        if val.startswith("[") and val.endswith("]"):
            val = [v.strip().strip("\"'") for v in val[1:-1].split(",") if v.strip()]

        # Strip quotes
        if isinstance(val, str):
            val = val.strip("\"'")

        meta[key] = val

    return meta, body


# ── Process bilingual blocks ───────────────────────────
def process_bilingual(body):
    """
    Convert :::vi ... ::: and :::en ... ::: blocks to spans.
    Also handle single-line :vi: and :en: markers.
    """

    def replace_block(match):
        lang = match.group(1)
        content = match.group(2).strip()
        return f'<div class="lang-{lang}" markdown="1">\n\n{content}\n\n</div>'

    # Multi-line blocks: :::vi\n...\n:::
    body = re.sub(
        r"^:::(\w+)\s*\n(.*?)\n^:::\s*$",
        replace_block,
        body,
        flags=re.MULTILINE | re.DOTALL,
    )

    return body


# ── Protect math from markdown parser ──────────────────
def protect_math(body):
    """Replace math delimiters with placeholders so markdown doesn't mangle them."""
    placeholders = []

    def save(match):
        placeholders.append(match.group(0))
        return f"\x00MATH{len(placeholders) - 1}\x00"

    # Display math $$...$$
    body = re.sub(r"\$\$(.+?)\$\$", save, body, flags=re.DOTALL)
    # Inline math $...$  (not greedy, single line)
    body = re.sub(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)", save, body)
    # \(...\) and \[...\]
    body = re.sub(r"\\\((.+?)\\\)", save, body, flags=re.DOTALL)
    body = re.sub(r"\\\[(.+?)\\\]", save, body, flags=re.DOTALL)

    return body, placeholders


def restore_math(html, placeholders):
    """Restore math placeholders."""
    for i, original in enumerate(placeholders):
        html = html.replace(f"\x00MATH{i}\x00", original)
    return html


# ── Markdown → HTML ────────────────────────────────────
def render_markdown(body):
    """Convert markdown body to HTML, preserving math and code."""
    body = process_bilingual(body)
    body, math_placeholders = protect_math(body)

    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "attr_list", "md_in_html"],
        output_format="html5",
    )
    html = md.convert(body)
    html = restore_math(html, math_placeholders)

    # Wrap display math in math-block divs
    html = re.sub(
        r"\$\$(.*?)\$\$",
        r'<div class="math-block">$$\1$$</div>',
        html,
        flags=re.DOTALL,
    )

    # Add code-label to fenced code blocks
    def add_code_label(match):
        lang = match.group(1) or ""
        code = match.group(2)
        if lang:
            return f'<pre><code class="language-{lang}">{code}</code><span class="code-label">{lang}</span></pre>'
        return f"<pre><code>{code}</code></pre>"

    html = re.sub(
        r'<pre><code class="language-(\w+)">(.*?)</code></pre>',
        add_code_label,
        html,
        flags=re.DOTALL,
    )

    return html


# ── HTML Templates ─────────────────────────────────────
def head_html(title, is_post=False):
    prefix = "../" if is_post else ""
    katex = ""
    if is_post:
        katex = """
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" crossorigin="anonymous">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" crossorigin="anonymous"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" crossorigin="anonymous"></script>"""

    return f"""<!DOCTYPE html>
<html lang="vi" data-theme="dark" data-lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} — pirumu::blog</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{prefix}style.css">{katex}
  <script src="{prefix}app.js"></script>
</head>"""


def header_html(is_post=False):
    prefix = "../" if is_post else ""
    return f"""
<body>

  <header class="site-header">
    <div class="container">
      <div class="header-top">
        <a href="{prefix}index.html" class="site-logo">
          <span class="logo-mark">{{</span> pirumu::blog <span class="logo-mark">}}</span>
        </a>
        <div class="header-controls">
          <button class="ctrl-btn" id="lang-toggle" aria-label="Toggle language">EN</button>
          <button class="ctrl-btn" id="theme-toggle" aria-label="Toggle theme">light</button>
        </div>
      </div>
      <nav class="nav">
        <a href="{prefix}index.html" class="nav-link"><span class="lang-vi">trang chủ</span><span class="lang-en">home</span></a>
        <a href="{prefix}about.html" class="nav-link"><span class="lang-vi">giới thiệu</span><span class="lang-en">about</span></a>
        <a href="{prefix}tags.html" class="nav-link"><span class="lang-vi">chủ đề</span><span class="lang-en">tags</span></a>
      </nav>
    </div>
  </header>"""


def footer_html():
    return """
  <footer class="site-footer">
    <div class="container">
      <div class="footer-bottom">
        <span>&copy; 2026 pirumu::blog <span class="lang-vi">— Viết bằng HTML thuần, deploy trên GitHub Pages</span><span class="lang-en">— Pure HTML, deployed on GitHub Pages</span></span>
        <span class="footer-rust-badge">
          <svg viewBox="0 0 106 106" aria-hidden="true"><path d="M53 0C23.7 0 0 23.7 0 53s23.7 53 53 53 53-23.7 53-53S82.3 0 53 0zm0 10.6c23.4 0 42.4 19 42.4 42.4S76.4 95.4 53 95.4 10.6 76.4 10.6 53 29.6 10.6 53 10.6zM42.8 31.8v42.4h8.5V56.9h7.4c7.9 0 14.3-6.4 14.3-14.3V46c0-7.9-6.4-14.3-14.3-14.3H42.8zm8.5 8.5h7.4c3.2 0 5.8 2.6 5.8 5.8v-1.8c0 3.2-2.6 5.8-5.8 5.8h-7.4v-9.8z"/></svg>
          <span class="lang-vi">Viết bởi một Rustacean</span><span class="lang-en">Built by a Rustacean</span>
        </span>
      </div>
    </div>
  </footer>

</body>
</html>"""


def giscus_html():
    return """
    <section class="comments-section">
      <h2 class="comments-title">
        <span class="comment lang-vi">// bình luận (đăng nhập GitHub)</span>
        <span class="comment lang-en">// comments (login with GitHub)</span>
      </h2>
      <script src="https://giscus.app/client.js"
              data-repo="pirumu/journal" data-repo-id="R_kgDORxuSzw"
              data-category="General" data-category-id="DIC_kwDORxuSz84C5WWx"
              data-mapping="pathname" data-strict="0" data-reactions-enabled="0"
              data-emit-metadata="0" data-input-position="bottom"
              data-theme="preferred_color_scheme" data-lang="en" data-loading="lazy"
              crossorigin="anonymous" async></script>
    </section>"""


def tag_class(tag):
    classes = {"rust": "tag-rust", "math": "tag-math", "crypto": "tag-crypto"}
    return classes.get(tag, "tag-rust")


# ── Build a single post page ──────────────────────────
def build_post(meta, html_content, slug):
    title_vi = meta.get("title_vi", meta.get("title_en", slug))
    title_en = meta.get("title_en", title_vi)
    date = meta.get("date", "")
    tags = meta.get("tags", [])

    tags_html = "\n          ".join(
        f'<span class="tag {tag_class(t)}">{{{t}}}</span>' for t in tags
    )

    page = head_html(title_en, is_post=True)
    page += header_html(is_post=True)
    page += f"""

  <main class="container">
    <a href="../index.html" class="back-link">&lt;- </a>

    <article>
      <header class="post-header">
        <h1>
          <span class="lang-vi">{title_vi}</span>
          <span class="lang-en">{title_en}</span>
        </h1>
        <div class="post-meta">
          <time datetime="{date}">{date}</time>
          <span class="separator">│</span>
          {tags_html}
        </div>
      </header>

      <div class="post-content">
        {html_content}
      </div>
    </article>
{giscus_html()}
  </main>
"""
    page += footer_html()
    return page


# ── Build index.html ───────────────────────────────────
def build_index(posts):
    posts_sorted = sorted(posts, key=lambda p: p["date"], reverse=True)

    cards = ""
    for p in posts_sorted:
        tags_html = "\n          ".join(
            f'<span class="tag {tag_class(t)}">{{{t}}}</span>' for t in p["tags"]
        )
        cards += f"""
      <article class="post-card">
        <div class="post-meta">
          <time datetime="{p['date']}">{p['date']}</time>
          <span class="separator">│</span>
          {tags_html}
        </div>
        <h3 class="post-title">
          <a href="posts/{p['slug']}.html">
            <span class="lang-vi">{p['title_vi']}</span>
            <span class="lang-en">{p['title_en']}</span>
          </a>
        </h3>
        <p class="post-excerpt">
          <span class="lang-vi">{p.get('excerpt_vi', '')}</span>
          <span class="lang-en">{p.get('excerpt_en', '')}</span>
        </p>
      </article>
"""

    page = head_html("Rust · Math · Crypto", is_post=False)
    page += header_html(is_post=False)
    page += f"""

  <main class="container">
    <section class="posts-section">
{cards}
    </section>
  </main>
"""
    page += footer_html()
    return page


# ── Build tags.html ────────────────────────────────────
def build_tags(posts):
    tag_map = {}
    for p in posts:
        for t in p["tags"]:
            if t not in tag_map:
                tag_map[t] = []
            tag_map[t].append(p)

    # Sort tags, sort posts within each tag by date desc
    groups = ""
    for tag in sorted(tag_map.keys()):
        items = sorted(tag_map[tag], key=lambda p: p["date"], reverse=True)
        list_items = ""
        for p in items:
            list_items += f"""
          <li>
            <time datetime="{p['date']}">{p['date']}</time>
            <a href="posts/{p['slug']}.html">
              <span class="lang-vi">{p['title_vi']}</span>
              <span class="lang-en">{p['title_en']}</span>
            </a>
          </li>"""

        groups += f"""
      <div class="tag-group">
        <h2 class="tag-group-title">
          <span class="tag {tag_class(tag)}">{{{tag}}}</span>
          <span class="count">({len(items)})</span>
        </h2>
        <ul class="tag-post-list">{list_items}
        </ul>
      </div>
"""

    page = head_html("tags", is_post=False)
    page += header_html(is_post=False)
    page += f"""

  <main class="container">
    <section class="tags-section">
      <h1><span class="rust-color">enum</span> Tags</h1>
{groups}
    </section>
  </main>
"""
    page += footer_html()
    return page


# ── Main build ─────────────────────────────────────────
def build():
    md_files = sorted(glob.glob(os.path.join(CONTENT_DIR, "*.md")))

    if not md_files:
        print("No .md files found in content/")
        print("Create a post: content/my-post.md")
        return

    posts = []

    for md_file in md_files:
        slug = os.path.splitext(os.path.basename(md_file))[0]

        with open(md_file, "r", encoding="utf-8") as f:
            raw = f.read()

        meta, body = parse_frontmatter(raw)
        html_content = render_markdown(body)

        # Build post page
        post_html = build_post(meta, html_content, slug)
        out_path = os.path.join(POSTS_DIR, f"{slug}.html")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(post_html)
        print(f"  built  posts/{slug}.html")

        # Collect metadata for index/tags
        title_vi = meta.get("title_vi", meta.get("title_en", slug))
        title_en = meta.get("title_en", title_vi)
        posts.append(
            {
                "slug": slug,
                "title_vi": title_vi,
                "title_en": title_en,
                "date": meta.get("date", ""),
                "tags": meta.get("tags", []),
                "excerpt_vi": meta.get("excerpt_vi", ""),
                "excerpt_en": meta.get("excerpt_en", ""),
            }
        )

    # Build index
    index_html = build_index(posts)
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
    print(f"  built  index.html ({len(posts)} posts)")

    # Build tags
    tags_html = build_tags(posts)
    with open(os.path.join(ROOT, "tags.html"), "w", encoding="utf-8") as f:
        f.write(tags_html)
    print(f"  built  tags.html")

    print(f"\n  Done! {len(posts)} posts generated.")


if __name__ == "__main__":
    print("pirumu::blog — building...\n")
    build()

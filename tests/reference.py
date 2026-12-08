"""Reference renderer and output normalisation for differential tests."""

from __future__ import annotations

import re

from markdown_it import MarkdownIt

_md = MarkdownIt("commonmark", {"html": False}).enable("table")


def reference_html(text: str) -> str:
    return _md.render(text)


def normalize(html: str) -> str:
    html = re.sub(r'(<h[1-6]) id="[^"]*"', r"\1", html)
    html = html.replace(" />", ">")
    html = re.sub(r">\n+<", "><", html)
    return html.strip()

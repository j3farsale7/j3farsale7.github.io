"""A small Markdown renderer for project write-ups.

It covers the subset of CommonMark that the write-ups need, plus GitHub style
tables:

* blocks: ATX and setext headings, paragraphs, fenced code, block quotes,
  tight bullet and ordered lists (nesting by indentation), tables, thematic
  breaks
* inlines: code spans, emphasis and strong emphasis, links, images, backslash
  escapes, hard line breaks

Raw HTML is never passed through: it is escaped like any other text, so a
write-up cannot inject markup or scripts into the site. Links with the
javascript:, vbscript:, file: or data: schemes are rendered as plain text.

For the subset above the output matches the reference CommonMark
implementation (markdown-it-py) after whitespace normalisation. The test suite
checks this with directed and randomly generated documents. Headings also get
an ``id`` attribute so that pages can link to sections.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import quote

ASCII_PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")

_FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})[ \t]*([^`]*?)[ \t]*$")
_ATX = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
_HR = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
_QUOTE = re.compile(r"^ {0,3}> ?(.*)$")
_LIST = re.compile(r"^( {0,3})([-*+]|\d{1,9}[.)])(?:([ \t]+)(.*))?$")
_TABLE_DELIM = re.compile(r"^\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")

BAD_SCHEMES = ("javascript:", "vbscript:", "file:", "data:")


def escape(text: str) -> str:
    """Escape text for HTML element content and attribute values."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def slugify(text: str) -> str:
    """Turn heading text into an id: lower case, words joined by dashes."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&[a-z]+;|&#\d+;", "", text)
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[\s_-]+", "-", text).strip("-") or "section"


def normalize_url(url: str) -> str:
    """Percent-encode a link destination the way CommonMark renderers do."""
    return quote(url, safe="%;/?:@&=+$,-_.!~*'()#")


def _safe_url(url: str) -> bool:
    u = url.strip().lower()
    if re.match(r"^data:image/(gif|png|jpeg|webp);", u):
        return True
    return not u.startswith(BAD_SCHEMES)


# --------------------------------------------------------------------------
# Inline parsing
# --------------------------------------------------------------------------


def _find_closing_bracket(text: str, start: int) -> int:
    """Index of the ']' matching the '[' at text[start], or -1."""
    depth = 0
    i = start
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text):
            i += 2
            continue
        if c == "`":
            run = len(text[i:]) - len(text[i:].lstrip("`"))
            close = text.find("`" * run, i + run)
            while close != -1 and close + run < len(text) and text[close + run] == "`":
                close = text.find("`" * run, close + run + 1)
            if close != -1:
                i = close + run
                continue
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _parse_destination(text: str, pos: int) -> tuple[str, int] | None:
    """Parse "(url)" at text[pos]. Balanced parentheses are allowed inside
    the url, whitespace and angle brackets are not. Returns (url, end)."""
    if pos >= len(text) or text[pos] != "(":
        return None
    depth = 0
    i = pos + 1
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text) and text[i + 1] in ASCII_PUNCT:
            i += 2
            continue
        if c.isspace() or c in "<>":
            return None
        if c == "(":
            depth += 1
        elif c == ")":
            if depth == 0:
                return text[pos + 1 : i], i + 1
            depth -= 1
        i += 1
    return None


def _unescape_backslashes(text: str) -> str:
    return re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", text)


def _flanking(text: str, start: int, end: int) -> tuple[bool, bool]:
    """Left/right flanking test for the delimiter run text[start:end]."""
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "
    left = not after.isspace() and (
        after not in ASCII_PUNCT or before.isspace() or before in ASCII_PUNCT
    )
    right = not before.isspace() and (
        before not in ASCII_PUNCT or after.isspace() or after in ASCII_PUNCT
    )
    return left, right


def _can_open(text: str, start: int, end: int, ch: str) -> bool:
    left, right = _flanking(text, start, end)
    if ch == "_":
        before = text[start - 1] if start > 0 else " "
        return left and (not right or before in ASCII_PUNCT)
    return left


def _can_close(text: str, start: int, end: int, ch: str) -> bool:
    left, right = _flanking(text, start, end)
    if ch == "_":
        after = text[end] if end < len(text) else " "
        return right and (not left or after in ASCII_PUNCT)
    return right


def render_inline(text: str, allow_links: bool = True) -> str:
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]

        if c == "\\" and i + 1 < n:
            nxt = text[i + 1]
            if nxt in ASCII_PUNCT:
                out.append(escape(nxt))
                i += 2
                continue
            if nxt == "\n":
                out.append("<br>\n")
                i += 2
                continue

        if c == "`":
            run = len(text[i:]) - len(text[i:].lstrip("`"))
            j = i + run
            close = -1
            while True:
                k = text.find("`" * run, j)
                if k == -1:
                    break
                end_run = len(text[k:]) - len(text[k:].lstrip("`"))
                if end_run == run:
                    close = k
                    break
                j = k + end_run
            if close == -1:
                out.append(escape("`" * run))
                i += run
                continue
            code = text[i + run : close].replace("\n", " ")
            if len(code) >= 2 and code[0] == " " and code[-1] == " " and code.strip(" "):
                code = code[1:-1]
            out.append("<code>" + escape(code) + "</code>")
            i = close + run
            continue

        if c == "!" and i + 1 < n and text[i + 1] == "[":
            close = _find_closing_bracket(text, i + 1)
            if close != -1:
                dest = _parse_destination(text, close + 1)
                if dest and _safe_url(_unescape_backslashes(dest[0])):
                    alt_html = render_inline(text[i + 2 : close], allow_links)
                    alt = re.sub(r"<[^>]+>", "", alt_html)
                    src = _unescape_backslashes(dest[0])
                    out.append(f'<img src="{escape(normalize_url(src))}" alt="{alt}">')
                    i = dest[1]
                    continue

        if c == "[" and allow_links:
            close = _find_closing_bracket(text, i)
            if close != -1:
                dest = _parse_destination(text, close + 1)
                if dest:
                    href = _unescape_backslashes(dest[0])
                    if _safe_url(href):
                        inner = render_inline(text[i + 1 : close], allow_links=False)
                        out.append(f'<a href="{escape(normalize_url(href))}">{inner}</a>')
                        i = dest[1]
                        continue

        if c in "*_":
            run = len(text[i:]) - len(text[i:].lstrip(c))
            if run in (1, 2) and _can_open(text, i, i + run, c):
                close = _find_emphasis_close(text, i + run, c, run)
                if close != -1:
                    tag = "strong" if run == 2 else "em"
                    inner = render_inline(text[i + run : close], allow_links)
                    out.append(f"<{tag}>{inner}</{tag}>")
                    i = close + run
                    continue
            out.append(c * run)
            i += run
            continue

        if c == "\n":
            # Two or more trailing spaces before a newline make a hard break.
            stripped = "".join(out).rstrip(" ")
            trailing = len("".join(out)) - len(stripped)
            if trailing >= 2:
                out = [stripped, "<br>\n"]
            else:
                out = [stripped, "\n"]
            i += 1
            while i < n and text[i] == " ":
                i += 1
            continue

        out.append(escape(c))
        i += 1
    return "".join(out)


def _find_emphasis_close(text: str, start: int, ch: str, run: int) -> int:
    i = start
    n = len(text)
    while i < n:
        c = text[i]
        if c == "\\":
            i += 2
            continue
        if c == "`":
            r = len(text[i:]) - len(text[i:].lstrip("`"))
            k = text.find("`" * r, i + r)
            i = (k + r) if k != -1 else i + r
            continue
        if c == ch:
            r = len(text[i:]) - len(text[i:].lstrip(ch))
            if r == run and i > start and _can_close(text, i, i + r, ch):
                return i
            i += r
            continue
        i += 1
    return -1


# --------------------------------------------------------------------------
# Block parsing
# --------------------------------------------------------------------------


@dataclass
class Heading:
    level: int
    text: str
    id: str


@dataclass
class Document:
    html: str
    headings: list[Heading] = field(default_factory=list)


class _Renderer:
    def __init__(self) -> None:
        self.headings: list[Heading] = []
        self.ids: dict[str, int] = {}

    def unique_id(self, base: str) -> str:
        count = self.ids.get(base, 0)
        self.ids[base] = count + 1
        return base if count == 0 else f"{base}-{count}"

    def heading(self, level: int, raw: str) -> str:
        inner = render_inline(raw.strip())
        hid = self.unique_id(slugify(inner))
        self.headings.append(Heading(level, re.sub(r"<[^>]+>", "", inner), hid))
        return f'<h{level} id="{hid}">{inner}</h{level}>\n'

    # ----------------------------------------------------------------------
    def blocks(self, lines: list[str], tight: bool = False) -> str:
        return "".join(h for _, h in self.block_items(lines, tight))

    def block_items(self, lines: list[str], tight: bool = False) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        i = 0
        n = len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
                continue

            m = _FENCE.match(line)
            if m:
                indent, fence, info = len(m.group(1)), m.group(2), m.group(3)
                body: list[str] = []
                i += 1
                while i < n:
                    close = re.match(r"^ {0,3}(" + re.escape(fence[0]) + r"{3,})[ \t]*$", lines[i])
                    if close and len(close.group(1)) >= len(fence):
                        i += 1
                        break
                    body_line = lines[i]
                    strip = min(indent, len(body_line) - len(body_line.lstrip(" ")))
                    body.append(body_line[strip:])
                    i += 1
                lang = _unescape_backslashes(info.split()[0]) if info.split() else ""
                cls = f' class="language-{escape(lang)}"' if lang else ""
                code = "".join(escape(b) + "\n" for b in body)
                out.append(("b", f"<pre><code{cls}>{code}</code></pre>\n"))
                continue

            m = _ATX.match(line)
            if m:
                content = m.group(2) or ""
                content = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", content)
                out.append(("b", self.heading(len(m.group(1)), content)))
                i += 1
                continue

            if _HR.match(line):
                out.append(("b", "<hr>\n"))
                i += 1
                continue

            if _QUOTE.match(line):
                inner: list[str] = []
                while i < n:
                    q = _QUOTE.match(lines[i])
                    if q:
                        inner.append(q.group(1))
                    elif lines[i].strip() and self._lazy_ok(inner, lines[i]):
                        lazy = lines[i]
                        if _SETEXT.match(lazy):
                            # A lazy line is never a setext underline; escape
                            # it so the inner parse keeps it as text.
                            lazy = "\\" + lazy.lstrip()
                        inner.append(lazy)  # lazy paragraph continuation
                    else:
                        break
                    i += 1
                out.append(("b", "<blockquote>\n" + self.blocks(inner) + "</blockquote>\n"))
                continue

            if i + 1 < n and "|" in line and _TABLE_DELIM.match(lines[i + 1]):
                header = _split_row(line)
                aligns = [_align(c) for c in _split_row(lines[i + 1])]
                if len(header) == len(aligns):
                    i += 2
                    rows: list[list[str]] = []
                    while i < n and lines[i].strip() and not self._starts_block(lines[i]):
                        rows.append(_split_row(lines[i]))
                        i += 1
                    out.append(("b", _render_table(header, aligns, rows)))
                    continue

            m = _LIST.match(line)
            if m and (m.group(4) or "").strip():
                html, i = self.list_block(lines, i)
                out.append(("b", html))
                continue

            # Paragraph (possibly a setext heading).
            para: list[str] = [line]
            i += 1
            setext = 0
            while i < n and lines[i].strip():
                s = _SETEXT.match(lines[i])
                if s:
                    setext = 1 if s.group(1)[0] == "=" else 2
                    i += 1
                    break
                if self._interrupts_paragraph(lines[i]):
                    break
                para.append(lines[i])
                i += 1
            text = "\n".join(l.lstrip() for l in para).rstrip()
            if setext:
                out.append(("b", self.heading(setext, text)))
            elif tight:
                out.append(("p", render_inline(text)))
            else:
                out.append(("b", "<p>" + render_inline(text) + "</p>\n"))
        return out

    def _lazy_ok(self, inner: list[str], line: str) -> bool:
        """Can `line` continue the paragraph that ends `inner` lazily?"""
        if not inner or not inner[-1].strip() or self._interrupts_paragraph(line):
            return False
        if _LIST.match(line):
            return False
        last = inner[-1]
        if _ATX.match(last) or _HR.match(last) or _FENCE.match(last) or _QUOTE.match(last):
            return False
        fences = sum(1 for l in inner if _FENCE.match(l))
        return fences % 2 == 0

    def _starts_block(self, line: str) -> bool:
        return bool(
            _FENCE.match(line) or _ATX.match(line) or _HR.match(line) or _QUOTE.match(line)
        )

    def _interrupts_paragraph(self, line: str) -> bool:
        if self._starts_block(line):
            return True
        m = _LIST.match(line)
        if m and (m.group(4) or "").strip():
            marker = m.group(2)
            return not marker[0].isdigit() or marker[:-1] == "1"
        return False

    def list_block(self, lines: list[str], i: int) -> tuple[str, int]:
        first = _LIST.match(lines[i])
        marker = first.group(2)
        ordered = marker[0].isdigit()
        delim = marker[-1]
        items: list[list[str]] = []
        n = len(lines)
        while i < n:
            m = _LIST.match(lines[i])
            if not m or not (m.group(4) or "").strip():
                break
            mk = m.group(2)
            if ordered != mk[0].isdigit() or mk[-1] != delim:
                break
            if _HR.match(lines[i]):
                break
            width = len(m.group(1)) + len(mk) + len(m.group(3))
            item = [m.group(4)]
            i += 1
            while i < n and lines[i].strip():
                ind = len(lines[i]) - len(lines[i].lstrip(" "))
                if ind >= width:
                    item.append(lines[i][width:])
                    i += 1
                elif not self._interrupts_paragraph(lines[i]) and not _LIST.match(lines[i]):
                    item.append(lines[i])  # lazy continuation
                    i += 1
                else:
                    break
            items.append(item)
        tag = "ol" if ordered else "ul"
        start = int(marker[:-1]) if ordered else 1
        attr = f' start="{start}"' if ordered and start != 1 else ""
        parts = [f"<{tag}{attr}>\n"]
        for item in items:
            pieces = self.block_items(item, tight=True)
            if pieces and pieces[0][0] == "p":
                rest = "".join(h for _, h in pieces[1:])
                body = pieces[0][1] + ("\n" + rest if rest else "")
            else:
                body = "\n" + "".join(h for _, h in pieces)
            parts.append(f"<li>{body}</li>\n")
        parts.append(f"</{tag}>\n")
        return "".join(parts), i


def _split_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells: list[str] = []
    cur = ""
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur += "|"
            i += 2
            continue
        if s[i] == "|":
            cells.append(cur.strip())
            cur = ""
        else:
            cur += s[i]
        i += 1
    cells.append(cur.strip())
    return cells


def _align(cell: str) -> str:
    left, right = cell.startswith(":"), cell.endswith(":")
    if left and right:
        return "center"
    if right:
        return "right"
    if left:
        return "left"
    return ""


def _render_table(header: list[str], aligns: list[str], rows: list[list[str]]) -> str:
    def cell(tag: str, text: str, align: str) -> str:
        style = f' style="text-align:{align}"' if align else ""
        return f"<{tag}{style}>{render_inline(text)}</{tag}>\n"

    out = ["<table>\n<thead>\n<tr>\n"]
    out += [cell("th", h, a) for h, a in zip(header, aligns)]
    out.append("</tr>\n</thead>\n")
    if rows:
        out.append("<tbody>\n")
        for row in rows:
            row = (row + [""] * len(aligns))[: len(aligns)]
            out.append("<tr>\n")
            out += [cell("td", c, a) for c, a in zip(row, aligns)]
            out.append("</tr>\n")
        out.append("</tbody>\n")
    out.append("</table>\n")
    return "".join(out)


def render(text: str) -> Document:
    """Render Markdown to HTML. Returns the HTML and the list of headings."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4).split("\n")
    r = _Renderer()
    html = r.blocks(lines)
    return Document(html=html, headings=r.headings)

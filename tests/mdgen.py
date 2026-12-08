"""Random Markdown document generator for differential testing.

Documents stay inside the subset that sitegen.markdown promises to support, so
any difference from the reference renderer is a bug in one of the two.
"""

from __future__ import annotations

import random
import re

WORDS = (
    "pipeline cache branch fetch decode alu signal clock mqtt node packet "
    "router qpsk ofdm spectrum latency budget a b x y 42 3.3V 10ms rv32i"
).split()
PUNCT_TEXT = ["&", "<", ">", '"', "'", "(", ")", "-", ":", ";", "?", "!", "%", "#", "=", "+", "/"]
URLS = [
    "https://github.com/j3farsale7",
    "https://example.com/a/b?x=1&y=2",
    "docs/figure.svg",
    "../other/",
    "#results",
    "https://example.com/path(1)",
    "javascript:alert(1)",
    "mailto:someone@example.com",
]
LANGS = ["", "python", "verilog", "c", "sh", "json"]


def word(rng: random.Random) -> str:
    w = rng.choice(WORDS)
    if rng.random() < 0.1:
        w = rng.choice(PUNCT_TEXT) + w
    if rng.random() < 0.05:
        w = w + "\\" + rng.choice("*_[]`#")
    return w


def plain(rng: random.Random, lo: int = 1, hi: int = 6) -> str:
    return " ".join(word(rng) for _ in range(rng.randint(lo, hi)))


def inline(rng: random.Random, depth: int = 0, links: bool = True) -> str:
    parts = []
    for _ in range(rng.randint(1, 5)):
        r = rng.random()
        if r < 0.45 or depth > 1:
            parts.append(plain(rng))
        elif r < 0.55:
            code = plain(rng, 1, 3).replace("`", "")
            parts.append(rng.choice(["`" + code + "`", "`` " + code + " ``", "``a`b``"]))
        elif r < 0.65:
            parts.append("*" + inline_simple(rng) + "*")
        elif r < 0.73:
            parts.append("**" + inline_simple(rng) + "**")
        elif r < 0.78:
            parts.append("_" + inline_simple(rng) + "_")
        elif r < 0.88 and links:
            parts.append("[" + inline(rng, depth + 1, links=False) + "](" + rng.choice(URLS) + ")")
        elif r < 0.95:
            parts.append("![" + plain(rng, 1, 3) + "](" + rng.choice(URLS) + ")")
        else:
            parts.append(rng.choice(["[not a link]", "a * b", "x_y_z", "2*3*4", "[x] (y)"]))
    return " ".join(parts)


def inline_simple(rng: random.Random) -> str:
    """Emphasis body: starts and ends with a letter, no delimiters inside."""
    words = [rng.choice([w for w in WORDS if w[0].isalpha() and w[-1].isalpha()]) for _ in range(rng.randint(1, 3))]
    return " ".join(words)


def paragraph(rng: random.Random) -> str:
    lines = [inline(rng) for _ in range(rng.randint(1, 3))]
    sep = rng.choice(["\n", "  \n", "\n"])
    return sep.join(lines)


def heading(rng: random.Random) -> str:
    text = inline(rng, depth=1)
    if rng.random() < 0.8:
        suffix = rng.choice(["", "", " ##"])
        return "#" * rng.randint(1, 6) + " " + text + suffix
    return text + "\n" + rng.choice(["===", "---", "=====", "--"])


def code_block(rng: random.Random) -> str:
    lang = rng.choice(LANGS)
    body = "\n".join(
        rng.choice(["x = a < b && c > d;", "  indented", "", "# not a heading", "*not em*", "<div>"])
        for _ in range(rng.randint(0, 4))
    )
    fence = rng.choice(["```", "````", "~~~"])
    return f"{fence}{lang}\n{body}\n{fence}" if body else f"{fence}{lang}\n{fence}"


def bullet_list(rng: random.Random, depth: int = 0) -> str:
    ordered = rng.random() < 0.4
    start = rng.choice([1, 1, 2, 7])
    marker = rng.choice(["-", "*", "+"])
    items = []
    for k in range(rng.randint(1, 4)):
        prefix = f"{start + k}." if ordered else marker
        item = prefix + " " + inline(rng)
        if depth == 0 and rng.random() < 0.2:
            pad = " " * (len(prefix) + 1)
            nested = bullet_list(rng, depth + 1)
            item += "\n" + "\n".join(pad + l for l in nested.split("\n"))
        items.append(item)
    return "\n".join(items)


def table(rng: random.Random) -> str:
    cols = rng.randint(1, 4)
    header = [plain(rng, 1, 2) for _ in range(cols)]
    delims = [rng.choice(["---", ":--", "--:", ":-:"]) for _ in range(cols)]
    rows = []
    for _ in range(rng.randint(0, 3)):
        ncell = rng.choice([cols, cols, max(1, cols - 1)])
        rows.append([inline(rng, depth=2, links=False) for _ in range(ncell)])

    def fmt(cells):
        return "| " + " | ".join(c.replace("|", "") for c in cells) + " |"

    return "\n".join([fmt(header), fmt(delims)] + [fmt(r) for r in rows])


def quote(rng: random.Random) -> str:
    inner = rng.choice([paragraph(rng), heading(rng).split("\n")[0], bullet_list(rng, 1)])
    return "\n".join("> " + l for l in inner.split("\n"))


def document(rng: random.Random) -> str:
    makers = [paragraph, paragraph, heading, code_block, bullet_list, table, quote, lambda r: "---"]
    blocks = []
    prev_list = None
    for _ in range(rng.randint(1, 8)):
        maker = rng.choice(makers)
        block = maker(rng)
        # Two lists with the same marker separated only by a blank line would
        # merge into one loose list, which is outside the supported subset.
        kind = _list_kind(block)
        if kind and kind == prev_list:
            blocks.append("Separator paragraph.")
        prev_list = kind
        blocks.append(block)
    return "\n\n".join(blocks) + "\n"


def _list_kind(block: str) -> str | None:
    m = re.match(r"^([-*+]|\d+[.)]) ", block)
    if not m:
        return None
    return "ol" if m.group(1)[0].isdigit() else m.group(1)

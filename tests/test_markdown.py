"""Markdown renderer: directed cases plus differential testing against the
reference CommonMark implementation (markdown-it-py)."""

import os
import random

import pytest

from mdgen import document
from reference import normalize, reference_html
from sitegen.markdown import render, slugify

FUZZ = int(os.environ.get("MD_FUZZ", "500"))
SEED0 = int(os.environ.get("MD_SEED", "0"))


def html(text: str) -> str:
    return render(text).html


DIRECTED = [
    "# Title\n",
    "## Title ##\n",
    "Title\n===\n\nSub\n---\n",
    "plain & <b>bold</b> \"quoted\"\n",
    "*em* **strong** _em_ __strong__ x_y_z 2*3*4\n",
    "`code` ``a`b`` `` x ``\n",
    "[link](https://example.com/a?b=1&c=2) ![alt *x*](img.svg)\n",
    "[bad](javascript:alert(1)) ![bad](javascript:x)\n",
    "a  \nb\\\nc\n",
    "> quote\nlazy line\n\nafter\n",
    "> quote\n===\n",
    "- a\n- b\n  - nested\n- c\n",
    "3. three\n4. four\n",
    "```python\nx = 1 < 2\n```\n",
    "~~~\n```\n~~~\n",
    "| a | b | c |\n|:--|:-:|--:|\n| 1 | 2 | 3 |\n| 4 |\n",
    "| only header |\n|---|\n",
    "---\n***\n",
    "\\*not em\\* \\[not link\\]\n",
    "<script>alert(1)</script>\n",
]


@pytest.mark.parametrize("text", DIRECTED)
def test_directed_matches_reference(text):
    assert normalize(html(text)) == normalize(reference_html(text))


def test_raw_html_is_escaped():
    out = html("<script>alert(1)</script>\n\n<img src=x onerror=alert(1)>\n")
    assert "<script" not in out and "<img" not in out
    assert "&lt;script&gt;" in out


def test_dangerous_links_are_not_links():
    for scheme in ("javascript:alert(1)", "JAVASCRIPT:x", "vbscript:x", "file:///etc/passwd", "data:text/html,x"):
        out = html(f"[x]({scheme})\n")
        assert "<a " not in out, scheme


def test_attribute_values_are_escaped():
    out = html('[x](https://e.com/?a="b") ![a"b](c.png)\n')
    assert 'href="https://e.com/?a=%22b%22"' in out
    assert 'alt="a&quot;b"' in out


def test_heading_ids_are_unique_and_collected():
    doc = render("## Results\n\n## Results\n\n### Sub *part*\n")
    assert [h.id for h in doc.headings] == ["results", "results-1", "sub-part"]
    assert [h.text for h in doc.headings] == ["Results", "Results", "Sub part"]
    assert '<h2 id="results-1">' in doc.html


def test_slugify():
    assert slugify("Design decisions &amp; trade-offs") == "design-decisions-trade-offs"
    assert slugify("!!!") == "section"


def test_table_alignment_and_padding():
    out = html("| a | b |\n|:-:|--:|\n| 1 |\n")
    assert '<th style="text-align:center">a</th>' in out
    assert '<td style="text-align:right"></td>' in out


def test_windows_line_endings():
    assert html("# A\r\n\r\ntext\r\n") == html("# A\n\ntext\n")


@pytest.mark.parametrize("seed", range(SEED0, SEED0 + FUZZ))
def test_random_documents_match_reference(seed):
    text = document(random.Random(seed))
    mine = normalize(html(text))
    ref = normalize(reference_html(text))
    assert mine == ref, f"seed {seed}\n--- input ---\n{text}"

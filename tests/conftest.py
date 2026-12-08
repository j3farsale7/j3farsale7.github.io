import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

SITE_TOML = """
[site]
title = "Test Site"
author = "Tester"
tagline = "Tag line"
description = "Description"
about = "About text."
site_url = "https://example.github.io"
base_url = "/"
categories = ["Alpha", "Beta"]

[[links]]
label = "GitHub"
url = "https://github.com/example"
"""

GOOD_PROJECT = """
title = "{title}"
summary = "A short summary."
category = "Alpha"
status = "complete"
date = 2026-01-0{day}
order = {order}
tags = ["one", "two"]
repo = "https://github.com/example/{slug}"
"""

GOOD_WRITEUP = """## Overview

Some *text* with a [link](#results).

## Results

| a | b |
|---|--:|
| 1 | 2 |

## Notes

Done.
"""


class SiteFactory:
    def __init__(self, root: Path):
        self.root = root
        (root / "content" / "projects").mkdir(parents=True)
        shutil.copytree(ROOT / "static", root / "static")
        (root / "site.toml").write_text(SITE_TOML, encoding="utf-8")

    def project(self, slug: str, toml: str | None = None, writeup: str | None = GOOD_WRITEUP,
                order: int = 1, title: str = "Project", assets: dict[str, bytes] | None = None) -> Path:
        d = self.root / "content" / "projects" / slug
        d.mkdir(parents=True, exist_ok=True)
        if toml is None:
            toml = GOOD_PROJECT.format(title=title, order=order, slug=slug, day=min(order, 9))
        (d / "project.toml").write_text(toml, encoding="utf-8")
        if writeup is not None:
            (d / "writeup.md").write_text(writeup, encoding="utf-8")
        for name, data in (assets or {}).items():
            f = d / name
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        return d


@pytest.fixture
def factory(tmp_path):
    return SiteFactory(tmp_path / "site")

"""Command line interface.

    python -m sitegen build [--out build/site] [--base-url /]
    python -m sitegen check [--out build/site] [--base-url /] [--budget BYTES]
    python -m sitegen serve [--port 8000]
    python -m sitegen new <slug> --title "..." --category "..."
"""

from __future__ import annotations

import argparse
import functools
import http.server
import sys
from pathlib import Path

from .build import build, write_report
from .checks import DEFAULT_BUDGET, check_site
from .content import SLUG_RE, ContentError, load_site

ROOT = Path(__file__).resolve().parent.parent


def cmd_build(args) -> int:
    try:
        report = build(ROOT, Path(args.out), args.base_url)
    except ContentError as err:
        print("Build failed, fix these problems:", file=sys.stderr)
        for p in err.problems:
            print("  " + p, file=sys.stderr)
        return 1
    write_report(report, Path(args.out).parent / "build-report.json")
    for w in report.warnings:
        print("Warning: " + w, file=sys.stderr)
    print(f"Built {len(report.pages)} pages, {report.files} files, "
          f"{report.bytes / 1024:.1f} KiB in {report.seconds * 1000:.0f} ms into {args.out}")
    return 0


def cmd_check(args) -> int:
    base = args.base_url
    if base is None:
        base = load_site(ROOT).base_url
    result = check_site(Path(args.out), base, args.budget)
    print(f"Checked {result.pages} pages and {result.links_checked} internal links")
    print(f"{'page':<48} {'weight':>10}")
    for page, w in sorted(result.page_weights.items()):
        print(f"{page:<48} {w / 1024:>8.1f} KiB")
    if result.problems:
        print(f"\n{len(result.problems)} problem(s):")
        for p in result.problems:
            print("  " + p)
        return 1
    print("\nAll checks passed")
    return 0


def cmd_serve(args) -> int:
    out = Path(args.out)
    args.base_url = "/"
    if cmd_build(args) != 0:
        return 1
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as httpd:
        print(f"Serving {out} at http://localhost:{args.port}/  (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


PROJECT_TEMPLATE = '''title = "{title}"
summary = "One or two sentences on what it is and why it is interesting."
category = "{category}"
status = "in-progress"     # complete, in-progress or planned
date = {date}
order = {order}
tags = []
repo = ""                  # https://github.com/...
demo = ""                  # optional live demo URL, embedded on the page
# cover = "assets/cover.svg"
# cover_alt = "What the cover image shows"
# thumbnail = "assets/thumbnail.webp"   # optional smaller image for the home page card

# [[metrics]]
# label = "Tests passing"
# value = "41 / 41"

# [[figures]]
# src = "assets/figure.svg"
# alt = "What the figure shows"
# caption = "Caption under the figure"
'''

WRITEUP_TEMPLATE = """## Overview

What the project does.

## How it works

## Results

| metric | value |
|---|---:|
| | |

## What I learned
"""


def cmd_new(args) -> int:
    import datetime as dt

    if not SLUG_RE.match(args.slug):
        print("slug must be lower-case words joined by '-', e.g. iot-fleet-dashboard", file=sys.stderr)
        return 1
    folder = ROOT / "content" / "projects" / args.slug
    if folder.exists():
        print(f"{folder} already exists", file=sys.stderr)
        return 1
    try:
        site = load_site(ROOT)
        order = max((p.order for p in site.projects), default=0) + 1
    except ContentError:
        order = 99
    (folder / "assets").mkdir(parents=True)
    (folder / "project.toml").write_text(
        PROJECT_TEMPLATE.format(title=args.title, category=args.category,
                                date=dt.date.today().isoformat(), order=order),
        encoding="utf-8",
    )
    (folder / "writeup.md").write_text(WRITEUP_TEMPLATE, encoding="utf-8")
    print(f"Created {folder.relative_to(ROOT)}: edit project.toml and writeup.md, then run make build")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sitegen", description="Build and check the portfolio site")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="build the site")
    b.add_argument("--out", default="build/site")
    b.add_argument("--base-url", default=None, help="URL path the site is served under, e.g. / or /portfolio/")
    b.set_defaults(func=cmd_build)

    c = sub.add_parser("check", help="check links, HTML structure, accessibility and page weight")
    c.add_argument("--out", default="build/site")
    c.add_argument("--base-url", default=None)
    c.add_argument("--budget", type=int, default=DEFAULT_BUDGET, help="max bytes per page")
    c.set_defaults(func=cmd_check)

    s = sub.add_parser("serve", help="build with base / and serve on localhost")
    s.add_argument("--out", default="build/site")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(func=cmd_serve)

    n = sub.add_parser("new", help="create a new project folder from a template")
    n.add_argument("slug")
    n.add_argument("--title", required=True)
    n.add_argument("--category", required=True)
    n.set_defaults(func=cmd_new)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

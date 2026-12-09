"""Generate the figures in docs/ from real runs.

    python scripts/figures.py

* docs/architecture.svg   how content flows through the generator and checks
* docs/page_weight.svg    measured transfer size of every built page
* docs/build_scaling.svg  measured build time for 10 to 640 projects
* docs/results.json       the numbers behind the two charts

The three SVGs are also copied to the site's own project page.
"""

from __future__ import annotations

import json
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sitegen.build import build  # noqa: E402
from sitegen.checks import check_site  # noqa: E402
from sitegen.markdown import escape  # noqa: E402

DOCS = ROOT / "docs"
INK = "#1b1f24"
MUTED = "#57606a"
GRID = "#e4e8ec"
ACCENT = "#0b6e6e"
SURFACE = "#ffffff"
FONT = "font-family=\"Segoe UI, Helvetica, Arial, sans-serif\""


def svg(width: int, height: int, body: str, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{escape(title)}">\n'
        f"<title>{escape(title)}</title>\n"
        f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>\n{body}</svg>\n'
    )


def text(x, y, s, size=13, fill=INK, anchor="start", weight="normal") -> str:
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(s)}</text>\n')


def bar_path(x, y, w, h, r=4) -> str:
    """Horizontal bar anchored at x with a rounded data end on the right."""
    r = min(r, w / 2, h / 2)
    return (f"M{x:.1f},{y:.1f} H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} "
            f"V{y + h - r:.1f} Q{x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h:.1f} H{x:.1f} Z")


# --------------------------------------------------------------------------
def page_weight_chart(weights: dict[str, int], budget: int) -> str:
    items = sorted(weights.items(), key=lambda kv: -kv[1])
    left, top, row, bar_h = 330, 64, 30, 14
    plot_w = 430
    width = left + plot_w + 90
    height = top + row * len(items) + 50
    vmax = max(budget, max(weights.values())) * 1.02
    scale = plot_w / vmax
    body = text(24, 32, "Page weight per page (HTML + CSS + JS + images)", 17, weight="600")
    body += text(24, 52, f"Measured on the built site. Dashed line: budget of {budget // 1000} kB enforced by make check.", 12, MUTED)
    for k in range(0, int(vmax / 1000) + 1, 50):
        x = left + k * 1000 * scale
        body += f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{top + row * len(items)}" stroke="{GRID}" stroke-width="1"/>\n'
        body += text(x, top + row * len(items) + 18, f"{k} kB", 11, MUTED, "middle")
    for i, (page, w) in enumerate(items):
        y = top + i * row
        label = page.replace("/index.html", "/").replace("projects/", "")
        if label == "index.html":
            label = "home page"
        body += text(left - 10, y + bar_h - 2, label, 12, INK, "end")
        bw = max(w * scale, 2)
        body += (f'<path d="{bar_path(left, y, bw, bar_h)}" fill="{ACCENT}">'
                 f"<title>{escape(label)}: {w / 1000:.1f} kB</title></path>\n")
        body += text(left + bw + 6, y + bar_h - 2, f"{w / 1000:.1f} kB", 11, MUTED)
    bx = left + budget * scale
    body += f'<line x1="{bx:.1f}" y1="{top - 10}" x2="{bx:.1f}" y2="{top + row * len(items)}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="5 4"/>\n'
    body += text(bx, top - 14, "budget", 11, INK, "middle")
    return svg(width, height, body, "Page weight per page")


def make_synthetic_site(root: Path, n: int) -> None:
    shutil.copytree(ROOT / "static", root / "static")
    shutil.copy(ROOT / "site.toml", root / "site.toml")
    writeup = (ROOT / "content" / "projects" / "rv32i-pipeline-cpu" / "writeup.md").read_text(encoding="utf-8")
    cats = ["Digital Design and Computer Architecture", "Embedded Systems", "Networking", "Web"]
    for i in range(n):
        d = root / "content" / "projects" / f"project-{i:04d}"
        d.mkdir(parents=True)
        (d / "project.toml").write_text(
            f'title = "Project {i}"\nsummary = "Synthetic project for the build benchmark."\n'
            f'category = "{cats[i % len(cats)]}"\nstatus = "complete"\ndate = 2026-01-01\norder = {i + 1}\n'
            f'tags = ["a", "b"]\n[[metrics]]\nlabel = "metric"\nvalue = "{i}"\n',
            encoding="utf-8",
        )
        (d / "writeup.md").write_text(writeup, encoding="utf-8")


def measure_scaling(sizes: list[int], repeats: int = 5) -> list[dict]:
    rows = []
    for n in sizes:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            make_synthetic_site(root, n)
            times = []
            for _ in range(repeats):
                t0 = time.perf_counter()
                build(root, Path(tmp) / "out")
                times.append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            result = check_site(Path(tmp) / "out", "/", 10**9)
            check_s = time.perf_counter() - t0
            assert not result.problems, result.problems[:3]
        rows.append({"projects": n, "build_ms": round(statistics.median(times) * 1000, 1),
                     "check_ms": round(check_s * 1000, 1), "pages": n + 2})
        print(f"  {n:>4} projects: build {rows[-1]['build_ms']:>7.1f} ms, check {rows[-1]['check_ms']:>7.1f} ms")
    return rows


def scaling_chart(rows: list[dict]) -> str:
    left, top, plot_w, plot_h = 80, 70, 560, 300
    width, height = left + plot_w + 60, top + plot_h + 70
    xmax = max(r["projects"] for r in rows)
    ymax_raw = max(r["build_ms"] for r in rows)
    step = 100 if ymax_raw < 800 else 250 if ymax_raw < 2000 else 500
    ymax = (int(ymax_raw / step) + 1) * step
    sx = lambda v: left + v / xmax * plot_w  # noqa: E731
    sy = lambda v: top + plot_h - v / ymax * plot_h  # noqa: E731
    body = text(24, 32, "Build time against number of projects", 17, weight="600")
    body += text(24, 52, "Median of 5 builds. Each synthetic project has the full RISC-V write-up.", 12, MUTED)
    for k in range(0, ymax + 1, step):
        y = sy(k)
        body += f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>\n'
        body += text(left - 8, y + 4, f"{k} ms", 11, MUTED, "end")
    xstep = 80 if xmax > 320 else 40
    for k in range(0, xmax + 1, xstep):
        body += text(sx(k), top + plot_h + 20, str(k), 11, MUTED, "middle")
    body += text(left + plot_w / 2, top + plot_h + 44, "projects on the site", 12, MUTED, "middle")
    pts = " ".join(f"{sx(r['projects']):.1f},{sy(r['build_ms']):.1f}" for r in rows)
    body += f'<polyline points="{pts}" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linejoin="round"/>\n'
    for r in rows:
        x, y = sx(r["projects"]), sy(r["build_ms"])
        body += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{ACCENT}" stroke="{SURFACE}" stroke-width="2">'
                 f"<title>{r['projects']} projects: {r['build_ms']} ms</title></circle>\n")
    last = rows[-1]
    per = last["build_ms"] / last["projects"]
    body += text(sx(last["projects"]) - 8, sy(last["build_ms"]) - 12,
                 f"{last['build_ms']:.0f} ms ({per:.2f} ms per project)", 12, INK, "end")
    return svg(width, height, body, "Build time against number of projects")


# --------------------------------------------------------------------------
def box(x, y, w, h, title, lines=(), fill="#f4f6f8", stroke="#8c959f") -> str:
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>\n'
    out += text(x + w / 2, y + 22, title, 13, INK, "middle", "600")
    for i, line in enumerate(lines):
        out += text(x + w / 2, y + 40 + i * 15, line, 11, MUTED, "middle")
    return out


def arrow(x1, y1, x2, y2, label="", color="#57606a", dash="") -> str:
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6"{d} '
           f'marker-end="url(#head)"/>\n')
    if label:
        out += text((x1 + x2) / 2, (y1 + y2) / 2 - 6, label, 10, MUTED, "middle")
    return out


def architecture() -> str:
    W, H = 1100, 520
    b = ('<defs><marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
         'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#57606a"/></marker></defs>\n')
    b += text(24, 34, "Portfolio site: build and verification flow", 18, weight="600")
    # Inputs
    b += box(24, 70, 210, 150, "Content", ["site.toml", "content/projects/<slug>/", "  project.toml", "  writeup.md", "  assets/"],
             fill="#fff8e6", stroke="#bf8700")
    b += box(24, 240, 210, 70, "Static files", ["static/style.css, site.js"], fill="#fff8e6", stroke="#bf8700")
    # Generator
    b += f'<rect x="270" y="60" width="520" height="270" rx="12" fill="none" stroke="{ACCENT}" stroke-width="1.5" stroke-dasharray="6 4"/>\n'
    b += text(280, 80, "sitegen (Python standard library only)", 12, ACCENT, weight="600")
    b += box(290, 95, 150, 95, "content.py", ["load TOML", "validate schema", "report all problems"])
    b += box(465, 95, 150, 95, "markdown.py", ["CommonMark subset", "+ tables, no raw HTML", "heading ids"])
    b += box(640, 95, 130, 95, "templates.py", ["escaped HTML", "cards, pages, TOC"])
    b += box(465, 220, 305, 90, "build.py", ["fingerprinted CSS and JS, assets copied", "sitemap.xml, robots.txt, 404, .nojekyll",
                                             "deterministic output"])
    b += arrow(234, 145, 290, 145)
    b += arrow(234, 275, 465, 275)
    b += arrow(440, 142, 465, 142)
    b += arrow(615, 142, 640, 142)
    b += arrow(705, 190, 705, 220)
    # Output and checks
    b += box(830, 95, 240, 80, "build/site/", ["static HTML, CSS, JS, SVG"], fill="#e3f2f1", stroke=ACCENT)
    b += box(830, 200, 240, 110, "checks.py (make check)", ["well-formed HTML, unique ids", "internal links and anchors",
                                                            "a11y: lang, one h1, alt, levels", "page weight budget"],
             fill="#e3f2f1", stroke=ACCENT)
    b += arrow(770, 250, 830, 140)
    b += arrow(950, 175, 950, 200)
    # Verification row
    b += f'<rect x="24" y="360" width="760" height="140" rx="12" fill="none" stroke="#8250df" stroke-width="1.5" stroke-dasharray="6 4"/>\n'
    b += text(34, 380, "tests (make test, make fuzz, make mutation)", 12, "#8250df", weight="600")
    b += box(44, 395, 220, 90, "Differential test", ["random Markdown documents", "vs markdown-it-py (reference)", "must match exactly"],
             fill="#f5f0ff", stroke="#8250df")
    b += box(284, 395, 220, 90, "Unit and end-to-end", ["schema errors, escaping, base URL", "determinism, checker defects"],
             fill="#f5f0ff", stroke="#8250df")
    b += box(524, 395, 240, 90, "Mutation testing", ["53 bugs injected one at a time", "suite must fail for each"],
             fill="#f5f0ff", stroke="#8250df")
    b += arrow(154, 395, 540, 190, dash="4 3")
    # Deploy
    b += box(830, 360, 240, 140, "GitHub Actions", ["on every push: test, fuzz,", "mutation, build, check", "on main: deploy to",
                                                    "GitHub Pages"], fill="#f4f6f8", stroke=INK)
    b += arrow(950, 310, 950, 360)
    return svg(W, H, b, "Build and verification flow of the portfolio site")


SITE_FIGURES = ("architecture.svg", "page_weight.svg", "build_scaling.svg")


def copy_to_site() -> None:
    """The site's own project page shows the same figures."""
    assets = ROOT / "content" / "projects" / "portfolio-site" / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for name in SITE_FIGURES:
        if (DOCS / name).is_file():
            shutil.copyfile(DOCS / name, assets / name)


def main() -> int:
    DOCS.mkdir(exist_ok=True)
    (DOCS / "architecture.svg").write_text(architecture(), encoding="utf-8")
    print("docs/architecture.svg")
    # Copy first so the site builds even on a fresh clone with figures missing.
    copy_to_site()

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        report = build(ROOT, out)
        result = check_site(out)
        assert not result.problems, result.problems
        budget = 350_000
    (DOCS / "page_weight.svg").write_text(page_weight_chart(result.page_weights, budget), encoding="utf-8")
    print("docs/page_weight.svg")

    print("Measuring build time:")
    rows = measure_scaling([10, 20, 40, 80, 160, 320, 640])
    (DOCS / "build_scaling.svg").write_text(scaling_chart(rows), encoding="utf-8")
    print("docs/build_scaling.svg")

    results = {
        "site": {"pages": len(report.pages), "files": report.files, "bytes": report.bytes,
                 "links_checked": result.links_checked, "page_weights": result.page_weights},
        "scaling": rows,
    }
    (DOCS / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print("docs/results.json")

    copy_to_site()
    print("copied figures to content/projects/portfolio-site/assets/")
    return 0


if __name__ == "__main__":
    sys.exit(main())

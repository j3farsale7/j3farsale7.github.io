"""Build the static site into an output folder.

The build is deterministic: the same inputs always give byte-identical output.
Static files are fingerprinted (a short content hash in the file name) so that
browsers can cache them forever and still pick up changes.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import markdown, templates, theme
from .content import ContentError, Site, load_site


@dataclass
class BuildReport:
    pages: list[str] = field(default_factory=list)
    files: int = 0
    bytes: int = 0
    seconds: float = 0.0
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"pages": self.pages, "files": self.files, "bytes": self.bytes, "seconds": round(self.seconds, 4)}


def _fingerprint(src: Path, out: Path, sub: str) -> str:
    data = src.read_bytes()
    digest = hashlib.sha256(data).hexdigest()[:10]
    name = f"{src.stem}.{digest}{src.suffix}"
    dest = out / sub / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return f"{sub}/{name}"


def _write(path: Path, text: str, report: BuildReport) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    path.write_bytes(data)
    report.files += 1
    report.bytes += len(data)


_ALIGN = re.compile(r' style="text-align:(left|right|center)"')


def render_writeup(text: str, where: str) -> tuple[str, list[tuple[str, str]]]:
    doc = markdown.render(text)
    if any(h.level == 1 for h in doc.headings):
        raise ContentError([f"{where}: write-ups must start at '##' headings; the page title is the only h1"])
    # The Content-Security-Policy forbids inline styles, so table alignment
    # becomes a class instead of a style attribute.
    html = _ALIGN.sub(r' class="align-\1"', doc.html)
    toc = [(h.id, h.text) for h in doc.headings if h.level == 2]
    return html, toc


def build(root: Path, out: Path, base_url: str | None = None) -> BuildReport:
    start = time.perf_counter()
    site = load_site(root, base_url)
    report = BuildReport()

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    static = root / "static"
    theme_css = out / "theme.css"
    theme_css.write_text(theme.stylesheet(site.theme), encoding="utf-8")
    assets = templates.Assets(
        css=site.url(_fingerprint(static / "style.css", out, "assets")),
        js=site.url(_fingerprint(static / "site.js", out, "assets")),
        favicon=site.url("favicon.svg"),
        theme=site.url(_fingerprint(theme_css, out, "assets")),
    )
    theme_css.unlink()
    (out / "favicon.svg").write_text(
        theme.favicon(site.theme, (static / "favicon.svg").read_text(encoding="utf-8")), encoding="utf-8"
    )
    report.warnings = theme.contrast_warnings(site.theme)

    def emit(path: str, title: str, description: str, body: str, page_class: str = "") -> None:
        html = templates.page(site, assets, title=title, description=description,
                              path=path, body=body, page_class=page_class)
        file = out / (path + "index.html" if path.endswith("/") or path == "" else path)
        _write(file, html, report)
        report.pages.append(str(file.relative_to(out)).replace("\\", "/"))

    emit("", site.title, site.description, templates.index_body(site), "home")

    problems: list[str] = []
    for i, p in enumerate(site.projects):
        try:
            html, toc = render_writeup(p.writeup, f"projects/{p.slug}/writeup.md")
        except ContentError as err:
            problems += err.problems
            continue
        prev = site.projects[i - 1] if i > 0 else None
        nxt = site.projects[i + 1] if i + 1 < len(site.projects) else None
        body = templates.project_body(site, p, html, toc, prev, nxt)
        emit(f"projects/{p.slug}/", p.title, p.summary, body, "project-page")
        for asset in p.assets:
            rel = asset.relative_to(p.folder)
            dest = out / "projects" / p.slug / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(asset, dest)
    if problems:
        raise ContentError(problems)

    emit("404.html", "Page not found", "Page not found", templates.not_found_body(site), "not-found")

    urls = [site.absolute("")] + [site.absolute(f"projects/{p.slug}/") for p in site.projects]
    lastmod = {site.absolute(f"projects/{p.slug}/"): p.date.isoformat() for p in site.projects}
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        mod = f"<lastmod>{lastmod[u]}</lastmod>" if u in lastmod else ""
        sitemap.append(f"<url><loc>{markdown.escape(u)}</loc>{mod}</url>")
    sitemap.append("</urlset>")
    _write(out / "sitemap.xml", "\n".join(sitemap) + "\n", report)
    _write(out / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site.absolute('sitemap.xml')}\n", report)
    # GitHub Pages runs Jekyll unless this file exists; the output is final.
    _write(out / ".nojekyll", "", report)

    report.files = sum(1 for f in out.rglob("*") if f.is_file())
    report.bytes = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    report.seconds = time.perf_counter() - start
    return report


def write_report(report: BuildReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.as_dict(), indent=2) + "\n", encoding="utf-8")

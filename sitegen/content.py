"""Load and validate the site configuration and the project data files.

Every project lives in its own folder:

    content/projects/<slug>/
        project.toml    metadata (title, category, status, links, metrics, ...)
        writeup.md      the long write-up shown on the project page
        assets/         images and figures referenced by the two files above

Validation collects every problem instead of stopping at the first one, so a
broken data file produces one clear report.
"""

from __future__ import annotations

import datetime as dt
import re
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10: same API from the tomli package
    import tomli as tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .theme import Theme, load_theme

STATUSES = ("complete", "in-progress", "planned")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
URL_RE = re.compile(r"^https?://[^\s]+$")
EMAIL_RE = re.compile(r"^[^@\s<>\"']+@[^@\s<>\"']+\.[A-Za-z]{2,}$")


class ContentError(Exception):
    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("\n".join(problems))


@dataclass
class Metric:
    label: str
    value: str


@dataclass
class Figure:
    src: str
    caption: str
    alt: str


@dataclass
class Project:
    slug: str
    title: str
    summary: str
    category: str
    status: str
    date: dt.date
    tags: list[str]
    repo: str
    demo: str
    cover: str
    cover_alt: str
    thumbnail: str
    order: int
    metrics: list[Metric]
    figures: list[Figure]
    writeup: str
    folder: Path
    website: str = ""
    download: str = ""

    @property
    def assets(self) -> list[Path]:
        d = self.folder / "assets"
        return sorted(p for p in d.rglob("*") if p.is_file()) if d.is_dir() else []


@dataclass
class Link:
    label: str
    url: str


@dataclass
class Site:
    title: str
    author: str
    tagline: str
    description: str
    about: str
    site_url: str
    base_url: str
    categories: list[str]
    links: list[Link]
    heading: str = ""
    show_stats: bool = True
    show_filters: bool = True
    contact_text: str = ""
    emails: list[str] = field(default_factory=list)
    theme: Theme = field(default_factory=Theme)
    projects: list[Project] = field(default_factory=list)

    def url(self, path: str = "") -> str:
        """Site-relative URL for an output path, honouring base_url."""
        return self.base_url.rstrip("/") + "/" + path.lstrip("/")

    def absolute(self, path: str = "") -> str:
        return self.site_url.rstrip("/") + self.url(path)


def _get(data: dict, key: str, kind, problems: list[str], where: str, default=None, required=True):
    if key not in data:
        if required:
            problems.append(f"{where}: missing required field '{key}'")
        return default
    value = data[key]
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        name = kind.__name__ if isinstance(kind, type) else "/".join(k.__name__ for k in kind)
        problems.append(f"{where}: field '{key}' must be {name}, got {type(value).__name__}")
        return default
    return value


def load_site(root: Path, base_url: str | None = None) -> Site:
    problems: list[str] = []
    cfg_path = root / "site.toml"
    try:
        data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ContentError([f"{cfg_path}: not found"])
    except tomllib.TOMLDecodeError as e:
        raise ContentError([f"{cfg_path}: {e}"])

    where = "site.toml"
    s = data.get("site", {})
    links = []
    for i, item in enumerate(data.get("links", [])):
        w = f"{where} links[{i}]"
        label = _get(item, "label", str, problems, w, "")
        url = _get(item, "url", str, problems, w, "")
        if url and not URL_RE.match(url):
            problems.append(f"{w}: url '{url}' must start with http:// or https://")
        links.append(Link(label, url))

    base = base_url if base_url is not None else _get(s, "base_url", str, problems, where, "/", required=False)
    if not base.startswith("/") or not base.endswith("/"):
        problems.append(f"{where}: base_url '{base}' must start and end with '/'")

    site = Site(
        title=_get(s, "title", str, problems, where, ""),
        author=_get(s, "author", str, problems, where, ""),
        tagline=_get(s, "tagline", str, problems, where, ""),
        description=_get(s, "description", str, problems, where, ""),
        about=_get(s, "about", str, problems, where, "", required=False),
        site_url=_get(s, "site_url", str, problems, where, ""),
        base_url=base,
        categories=_get(s, "categories", list, problems, where, []),
        links=links,
    )
    home = data.get("home", {})
    hw = "site.toml [home]"
    if not isinstance(home, dict):
        problems.append(f"{where}: [home] must be a table")
        home = {}
    for key in sorted(set(home) - {"heading", "show_stats", "show_filters"}):
        problems.append(f"{hw}: unknown field '{key}'")
    site.heading = _get(home, "heading", str, problems, hw, "", required=False) or site.author
    site.show_stats = _get(home, "show_stats", bool, problems, hw, True, required=False)
    site.show_filters = _get(home, "show_filters", bool, problems, hw, True, required=False)
    site.theme = load_theme(data.get("colors"), problems)
    contact = data.get("contact", {})
    cw = "site.toml [contact]"
    if not isinstance(contact, dict):
        problems.append(f"{where}: [contact] must be a table")
        contact = {}
    for key in sorted(set(contact) - {"text", "emails"}):
        problems.append(f"{cw}: unknown field '{key}'")
    site.contact_text = _get(contact, "text", str, problems, cw, "", required=False)
    emails = _get(contact, "emails", list, problems, cw, [], required=False)
    for addr in emails:
        if not isinstance(addr, str) or not EMAIL_RE.match(addr):
            problems.append(f"{cw}: '{addr}' is not an email address like name@example.com")
        else:
            site.emails.append(addr)
    if site.site_url and not URL_RE.match(site.site_url):
        problems.append(f"{where}: site_url must start with http:// or https://")

    site.projects = load_projects(root / "content" / "projects", site, problems)
    if problems:
        raise ContentError(problems)
    return site


def load_projects(folder: Path, site: Site, problems: list[str]) -> list[Project]:
    projects: list[Project] = []
    if not folder.is_dir():
        problems.append(f"{folder}: projects folder not found")
        return projects
    for d in sorted(p for p in folder.iterdir() if p.is_dir()):
        p = load_project(d, site, problems)
        if p:
            projects.append(p)
    orders: dict[int, str] = {}
    for p in projects:
        if p.order in orders:
            problems.append(
                f"projects/{p.slug}: order {p.order} is already used by '{orders[p.order]}'"
            )
        orders[p.order] = p.slug
    projects.sort(key=lambda p: (p.order, p.slug))
    return projects


def load_project(d: Path, site: Site, problems: list[str]) -> Project | None:
    slug = d.name
    where = f"projects/{slug}"
    if not SLUG_RE.match(slug):
        problems.append(f"{where}: folder name must be lower-case words joined by '-'")
    meta = d / "project.toml"
    if not meta.is_file():
        problems.append(f"{where}: missing project.toml")
        return None
    try:
        data = tomllib.loads(meta.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        problems.append(f"{where}/project.toml: {e}")
        return None
    w = f"{where}/project.toml"
    before = len(problems)

    known = {
        "title", "summary", "category", "status", "date", "tags", "repo", "demo",
        "cover", "cover_alt", "thumbnail", "order", "metrics", "figures", "website", "download",
    }
    for key in sorted(set(data) - known):
        problems.append(f"{w}: unknown field '{key}'")

    title = _get(data, "title", str, problems, w, "")
    summary = _get(data, "summary", str, problems, w, "")
    category = _get(data, "category", str, problems, w, "")
    status = _get(data, "status", str, problems, w, "planned")
    date = _get(data, "date", dt.date, problems, w, dt.date(1970, 1, 1))
    tags = _get(data, "tags", list, problems, w, [], required=False)
    repo = _get(data, "repo", str, problems, w, "", required=False)
    demo = _get(data, "demo", str, problems, w, "", required=False)
    website = _get(data, "website", str, problems, w, "", required=False)
    download = _get(data, "download", str, problems, w, "", required=False)
    cover = _get(data, "cover", str, problems, w, "", required=False)
    cover_alt = _get(data, "cover_alt", str, problems, w, "", required=False)
    thumbnail = _get(data, "thumbnail", str, problems, w, "", required=False)
    order = _get(data, "order", int, problems, w, 0)

    if title is not None and not title.strip():
        problems.append(f"{w}: title must not be empty")
    if summary and len(summary) > 240:
        problems.append(f"{w}: summary is {len(summary)} characters, keep it under 240")
    if category and site.categories and category not in site.categories:
        problems.append(f"{w}: category '{category}' is not listed in site.toml categories")
    if status not in STATUSES:
        problems.append(f"{w}: status '{status}' must be one of {', '.join(STATUSES)}")
    if not all(isinstance(t, str) for t in tags):
        problems.append(f"{w}: tags must be a list of strings")
        tags = []
    for key, value in (("repo", repo), ("demo", demo), ("website", website), ("download", download)):
        if value and not URL_RE.match(value):
            problems.append(f"{w}: {key} '{value}' must start with http:// or https://")
    if cover:
        if not (d / cover).is_file():
            problems.append(f"{w}: cover '{cover}' does not exist")
        if not cover_alt:
            problems.append(f"{w}: cover_alt is required when cover is set")
    if thumbnail:
        if not (d / thumbnail).is_file():
            problems.append(f"{w}: thumbnail '{thumbnail}' does not exist")
        if not cover:
            problems.append(f"{w}: thumbnail needs a cover (it uses the cover's alt text)")

    metrics: list[Metric] = []
    for i, m in enumerate(_get(data, "metrics", list, problems, w, [], required=False)):
        mw = f"{w} metrics[{i}]"
        if not isinstance(m, dict):
            problems.append(f"{mw}: must be a table with label and value")
            continue
        metrics.append(Metric(_get(m, "label", str, problems, mw, ""), _get(m, "value", str, problems, mw, "")))

    figures: list[Figure] = []
    for i, f in enumerate(_get(data, "figures", list, problems, w, [], required=False)):
        fw = f"{w} figures[{i}]"
        if not isinstance(f, dict):
            problems.append(f"{fw}: must be a table with src, alt and caption")
            continue
        src = _get(f, "src", str, problems, fw, "")
        alt = _get(f, "alt", str, problems, fw, "")
        caption = _get(f, "caption", str, problems, fw, "", required=False)
        if src and not (d / src).is_file():
            problems.append(f"{fw}: src '{src}' does not exist")
        figures.append(Figure(src, caption, alt))

    writeup_path = d / "writeup.md"
    writeup = writeup_path.read_text(encoding="utf-8") if writeup_path.is_file() else ""
    if status == "complete" and not writeup.strip():
        problems.append(f"{where}: a complete project needs a writeup.md")

    if len(problems) > before:
        return None
    return Project(
        slug=slug, title=title, summary=summary, category=category, status=status,
        date=date, tags=tags, repo=repo, demo=demo, cover=cover, cover_alt=cover_alt, thumbnail=thumbnail,
        order=order, metrics=metrics, figures=figures, writeup=writeup, folder=d, website=website,
        download=download,
    )

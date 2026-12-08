"""Quality checks that run on the built site.

* structure: every page is well-formed (tags nest and close), ids are unique
* links: every internal href and src points at a file that exists, and every
  #fragment points at an id on the target page
* accessibility: lang attribute, exactly one h1, no skipped heading levels,
  alt text on images, titles on iframes, text on links and buttons
* budget: total transfer size of each page (HTML plus the CSS, JS and images
  it loads) stays under a limit

The checker knows nothing about how pages were generated; it only reads the
output folder, so it also catches bugs in the templates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
DEFAULT_BUDGET = 350_000


@dataclass
class PageInfo:
    path: str
    ids: set[str] = field(default_factory=set)
    links: list[tuple[str, str, int]] = field(default_factory=list)  # (attr, url, line)
    problems: list[str] = field(default_factory=list)
    resources: list[str] = field(default_factory=list)


class _PageParser(HTMLParser):
    def __init__(self, info: PageInfo):
        super().__init__(convert_charrefs=True)
        self.info = info
        self.stack: list[tuple[str, int]] = []
        self.h1 = 0
        self.last_level = 0
        self.lang = False
        self.text_stack: list[list[str]] = []
        self.label_stack: list[str | None] = []

    def problem(self, msg: str) -> None:
        self.info.problems.append(f"{self.info.path}:{self.getpos()[0]}: {msg}")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        line = self.getpos()[0]
        if tag not in VOID:
            self.stack.append((tag, line))
        if "id" in a:
            if a["id"] in self.info.ids:
                self.problem(f"duplicate id '{a['id']}'")
            self.info.ids.add(a["id"])
        if tag == "html" and a.get("lang"):
            self.lang = True
        if tag in ("a", "link") and "href" in a:
            self.info.links.append(("href", a["href"], line))
        if tag in ("img", "script", "iframe", "source") and "src" in a:
            self.info.links.append(("src", a["src"], line))
        if tag in ("link",) and a.get("rel") == "stylesheet":
            self.info.resources.append(a["href"])
        if tag in ("script", "img") and "src" in a:
            self.info.resources.append(a["src"])
        if tag == "link" and a.get("rel") == "icon":
            self.info.resources.append(a["href"])
        if tag == "img" and "alt" not in a:
            self.problem("img without alt attribute")
        if tag == "iframe" and not a.get("title"):
            self.problem("iframe without title")
        if len(tag) == 2 and tag[0] == "h" and tag[1].isdigit():
            level = int(tag[1])
            if level == 1:
                self.h1 += 1
            if self.last_level and level > self.last_level + 1:
                self.problem(f"heading level skips from h{self.last_level} to h{level}")
            self.last_level = level
        if tag in ("a", "button"):
            self.text_stack.append([])
            self.label_stack.append(a.get("aria-label"))
        if tag == "img" and self.text_stack and a.get("alt"):
            self.text_stack[-1].append(a["alt"])

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.problem(f"stray end tag </{tag}>")
            return
        open_tag, line = self.stack[-1]
        if open_tag != tag:
            if tag in ("body", "html") and any(t == tag for t, _ in self.stack):
                while self.stack and self.stack[-1][0] != tag:
                    t, ln = self.stack.pop()
                    self.info.problems.append(f"{self.info.path}:{ln}: <{t}> is never closed")
                self.stack.pop()
                return
            self.problem(f"</{tag}> closes <{open_tag}> opened on line {line}")
            if any(t == tag for t, _ in self.stack):
                while self.stack and self.stack[-1][0] != tag:
                    self.stack.pop()
                self.stack.pop()
            return
        self.stack.pop()
        if tag in ("a", "button") and self.text_stack:
            text = "".join(self.text_stack.pop()).strip()
            label = self.label_stack.pop()
            if not text and not label:
                self.problem(f"<{tag}> has no text")

    def handle_data(self, data):
        for t in self.text_stack:
            t.append(data)

    def finish(self) -> None:
        for tag, line in self.stack:
            self.info.problems.append(f"{self.info.path}:{line}: <{tag}> is never closed")
        if not self.lang:
            self.info.problems.append(f"{self.info.path}: <html> has no lang attribute")
        if self.h1 != 1:
            self.info.problems.append(f"{self.info.path}: expected exactly one h1, found {self.h1}")


def parse_page(out: Path, file: Path) -> PageInfo:
    info = PageInfo(path=str(file.relative_to(out)).replace("\\", "/"))
    parser = _PageParser(info)
    parser.feed(file.read_text(encoding="utf-8"))
    parser.close()
    parser.finish()
    return info


def _page_url(rel: str) -> str:
    """The URL path at which an output file is served (without base)."""
    if rel.endswith("index.html"):
        return rel[: -len("index.html")]
    return rel


def _resolve(target: str, page_rel: str, base_url: str) -> tuple[str, str] | None:
    """Turn a link on a page into (output path, fragment), or None if external."""
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    path = unquote(parts.path)
    if path.startswith("/"):
        if not path.startswith(base_url):
            return ("\x00outside-base:" + path, parts.fragment)
        path = path[len(base_url):]
    elif path:
        here = _page_url(page_rel)
        folder = here.rsplit("/", 1)[0] + "/" if "/" in here else ""
        path = folder + path
    else:
        path = _page_url(page_rel)
    # Normalise ./ and ../ segments.
    out: list[str] = []
    for seg in path.split("/"):
        if seg == "..":
            if out:
                out.pop()
            else:
                return ("\x00escapes-root:" + target, parts.fragment)
        elif seg not in ("", "."):
            out.append(seg)
    resolved = "/".join(out)
    if path.endswith("/") or path == "":
        resolved = (resolved + "/" if resolved else "") + "index.html"
    return resolved, parts.fragment


@dataclass
class CheckResult:
    problems: list[str]
    pages: int
    links_checked: int
    page_weights: dict[str, int]


def check_site(out: Path, base_url: str = "/", budget: int = DEFAULT_BUDGET) -> CheckResult:
    pages = sorted(out.rglob("*.html"))
    infos = {}
    for f in pages:
        info = parse_page(out, f)
        infos[info.path] = info
    problems: list[str] = []
    checked = 0
    weights: dict[str, int] = {}
    for info in infos.values():
        problems += info.problems
        for attr, url, line in info.links:
            if url.startswith(("mailto:", "tel:")):
                continue
            res = _resolve(url, info.path, base_url)
            if res is None:
                continue
            checked += 1
            path, frag = res
            where = f"{info.path}:{line}"
            if path.startswith("\x00"):
                problems.append(f"{where}: {attr}='{url}' points outside the site ({path[1:].split(':')[0]})")
                continue
            target = out / path
            if not target.is_file():
                problems.append(f"{where}: {attr}='{url}' is a broken link ({path} does not exist)")
                continue
            if frag and path.endswith(".html"):
                tinfo = infos.get(path)
                if tinfo is not None and frag not in tinfo.ids:
                    problems.append(f"{where}: {attr}='{url}' points at missing anchor #{frag}")
        total = (out / info.path).stat().st_size
        seen = set()
        for r in info.resources:
            res = _resolve(r, info.path, base_url)
            if res and not res[0].startswith("\x00") and res[0] not in seen and (out / res[0]).is_file():
                seen.add(res[0])
                total += (out / res[0]).stat().st_size
        weights[info.path] = total
        if total > budget:
            problems.append(f"{info.path}: page weight {total} bytes is over the budget of {budget} bytes")
    return CheckResult(problems=problems, pages=len(pages), links_checked=checked, page_weights=weights)

"""HTML page templates.

Templates are plain Python functions. Every value that comes from a data file
goes through ``e()`` (HTML escaping) unless it is HTML produced by the Markdown
renderer, which escapes its own input.
"""

from __future__ import annotations

from dataclasses import dataclass

from .content import Project, Site
from .markdown import escape as e

STATUS_LABEL = {"complete": "Complete", "in-progress": "In progress", "planned": "Planned"}


@dataclass
class Assets:
    css: str  # site-relative URL of the fingerprinted stylesheet
    js: str  # site-relative URL of the fingerprinted script
    favicon: str
    theme: str = ""  # site-relative URL of the colour stylesheet


def page(site: Site, assets: Assets, *, title: str, description: str, path: str,
         body: str, page_class: str = "") -> str:
    full_title = title if title == site.title else f"{title} | {site.title}"
    canonical = site.absolute(path)
    csp = (
        "default-src 'self'; img-src 'self' data: https:; style-src 'self'; "
        "script-src 'self'; frame-src https:; base-uri 'self'; form-action 'none'"
    )
    contact_nav = f'<li><a href="{e(site.url())}#contact">Contact</a></li>' if site.emails else ""
    nav_links = "".join(
        f'<li><a href="{e(link.url)}" rel="me noopener">{e(link.label)}</a></li>' for link in site.links
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<meta name="author" content="{e(site.author)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta name="color-scheme" content="{"light dark" if site.theme.dark_mode else "light"}">
<link rel="icon" href="{e(assets.favicon)}" type="image/svg+xml">
<link rel="stylesheet" href="{e(assets.css)}">
{f'<link rel="stylesheet" href="{e(assets.theme)}">' if assets.theme else ""}
<script src="{e(assets.js)}" defer></script>
</head>
<body class="{e(page_class)}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
<div class="wrap header-row">
<a class="brand" href="{e(site.url())}">{e(site.title)}</a>
<nav aria-label="Main">
<ul>
<li><a href="{e(site.url())}#projects">Projects</a></li>
<li><a href="{e(site.url())}#about">About</a></li>
{contact_nav}
{nav_links}
</ul>
</nav>
</div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
<div class="wrap">
<p>&copy; {e(str(_year(site)))} {e(site.author)}.</p>
</div>
</footer>
</body>
</html>
"""


def _year(site: Site) -> int:
    years = [p.date.year for p in site.projects]
    return max(years) if years else 2026


def status_badge(status: str) -> str:
    # Finished projects carry no badge; only unfinished ones are marked.
    if status == "complete":
        return ""
    return f'<span class="badge status-{e(status)}">{e(STATUS_LABEL[status])}</span> '


def project_card(site: Site, p: Project) -> str:
    href = site.url(f"projects/{p.slug}/")
    if p.cover:
        image = p.thumbnail or p.cover
        photo = ' class="photo"' if p.thumbnail else ""
        cover = (
            f'<img{photo} src="{e(site.url(f"projects/{p.slug}/{image}"))}" alt="{e(p.cover_alt)}" '
            f'loading="lazy" decoding="async">'
        )
    else:
        initials = "".join(w[0] for w in p.title.split()[:2]).upper()
        cover = f'<span class="placeholder" aria-hidden="true">{e(initials)}</span>'
    metrics = "".join(
        f'<li><span class="m-value">{e(m.value)}</span> <span class="m-label">{e(m.label)}</span></li>'
        for m in p.metrics[:3]
    )
    metrics_html = f'<ul class="card-metrics">{metrics}</ul>' if metrics else ""
    tags = "".join(f"<li>{e(t)}</li>" for t in p.tags)
    search = " ".join([p.title, p.summary, p.category, *p.tags]).lower()
    return f"""<li class="card" data-category="{e(p.category)}" data-search="{e(search)}">
<a class="card-link" href="{e(href)}">
<div class="card-cover">{cover}</div>
<div class="card-body">
<p class="card-meta">{status_badge(p.status)}<span class="category">{e(p.category)}</span></p>
<h3>{e(p.title)}</h3>
<p class="summary">{e(p.summary)}</p>
{metrics_html}
<ul class="tags">{tags}</ul>
</div>
</a>
</li>"""


def index_body(site: Site) -> str:
    total = len(site.projects)
    active = sum(p.status == "in-progress" for p in site.projects)
    used = [c for c in site.categories if any(p.category == c for p in site.projects)]
    chips = "".join(
        f'<li><button type="button" data-filter="{e(c)}" aria-pressed="false">{e(c)}</button></li>' for c in used
    )
    cards = "\n".join(project_card(site, p) for p in site.projects)
    links = "".join(
        f'<li><a class="button" href="{e(l.url)}" rel="me noopener">{e(l.label)}</a></li>' for l in site.links
    )
    if links:
        links = f'<ul class="hero-links">{links}</ul>'
    about = "".join(f"<p>{e(par.strip())}</p>" for par in site.about.split("\n\n") if par.strip())
    stats = ""
    if site.show_stats:
        stats = (
            '<dl class="stats">'
            f"<div><dt>Projects</dt><dd>{total}</dd></div>"
            + (f"<div><dt>In progress</dt><dd>{active}</dd></div>" if active else "")
            + f"<div><dt>Areas</dt><dd>{len(used)}</dd></div>"
            "</dl>"
        )
    filters = ""
    if site.show_filters:
        filters = f"""<div class="filters" hidden>
<div class="filter-bar">
<button type="button" class="filter-toggle" aria-expanded="false" aria-controls="area-chips">Filter by area</button>
<label class="search"><span class="visually-hidden">Search projects</span>
<input type="search" placeholder="Search projects" autocomplete="off"></label>
</div>
<ul class="chips" id="area-chips" aria-label="Filter by area" hidden>
<li><button type="button" data-filter="" aria-pressed="true">All</button></li>
{chips}
</ul>
</div>"""
    return f"""<section class="hero">
<div class="wrap">
<h1>{e(site.heading)}</h1>
<p class="tagline">{e(site.tagline)}</p>
{links}
{stats}
</div>
</section>
<section id="projects" class="wrap">
<h2>Projects</h2>
{filters}
<ul class="cards">
{cards}
</ul>
<p class="no-results" hidden>No projects match this filter.</p>
</section>
<section id="about" class="wrap about">
<h2>About</h2>
{about}
</section>
{contact_section(site)}"""


def contact_section(site: Site) -> str:
    if not site.emails:
        return ""
    text = f"<p>{e(site.contact_text)}</p>" if site.contact_text else ""
    items = "".join(f'<li><a href="mailto:{e(a)}">{e(a)}</a></li>' for a in site.emails)
    return f"""<section id="contact" class="wrap about">
<h2>Contact</h2>
{text}
<ul class="contact-list">{items}</ul>
</section>"""


def project_body(site: Site, p: Project, writeup_html: str, toc: list[tuple[str, str]],
                 prev: Project | None, nxt: Project | None) -> str:
    buttons = []
    if p.repo:
        buttons.append(f'<a class="button primary" href="{e(p.repo)}" rel="noopener">Source code</a>')
    if p.demo:
        buttons.append(f'<a class="button" href="{e(p.demo)}" rel="noopener">Live demo</a>')
    if p.website:
        buttons.append(f'<a class="button primary" href="{e(p.website)}" rel="noopener">Visit website</a>')
    if p.download:
        buttons.append(f'<a class="button primary" href="{e(p.download)}" rel="noopener">Download APK</a>')
    if not buttons:
        buttons.append('<span class="button disabled" aria-disabled="true">Code coming soon</span>')
    metrics = "".join(
        f'<div class="metric"><dt>{e(m.label)}</dt><dd>{e(m.value)}</dd></div>' for m in p.metrics
    )
    metrics_html = f'<dl class="metrics">{metrics}</dl>' if metrics else ""
    cover = (
        f'<figure class="cover"><img src="{e(p.cover)}" alt="{e(p.cover_alt)}" decoding="async"></figure>'
        if p.cover else ""
    )
    toc_html = ""
    if len(toc) >= 3:
        items = "".join(f'<li><a href="#{e(hid)}">{e(text)}</a></li>' for hid, text in toc)
        toc_html = f'<nav class="toc" aria-label="On this page"><h2>On this page</h2><ol>{items}</ol></nav>'
    figures = ""
    if p.figures:
        figs = "".join(
            f'<figure><a href="{e(f.src)}"><img src="{e(f.src)}" alt="{e(f.alt)}" loading="lazy" decoding="async"></a>'
            + (f"<figcaption>{e(f.caption)}</figcaption>" if f.caption else "")
            + "</figure>"
            for f in p.figures
        )
        figures = f'<section class="figures"><h2 id="figures">Figures</h2>{figs}</section>'
    demo = ""
    if p.demo:
        demo = (
            f'<section class="demo"><h2 id="live-demo">Live demo</h2>'
            f'<iframe src="{e(p.demo)}" title="Live demo of {e(p.title)}" loading="lazy" '
            f'sandbox="allow-scripts allow-same-origin allow-forms" referrerpolicy="no-referrer"></iframe></section>'
        )
    tags = "".join(f"<li>{e(t)}</li>" for t in p.tags)
    pager = []
    if prev:
        pager.append(f'<a class="prev" href="{e(site.url(f"projects/{prev.slug}/"))}"><span>Previous</span> {e(prev.title)}</a>')
    if nxt:
        pager.append(f'<a class="next" href="{e(site.url(f"projects/{nxt.slug}/"))}"><span>Next</span> {e(nxt.title)}</a>')
    pending = ""
    if p.status != "complete":
        pending = (
            f'<p class="notice">This project is {e(STATUS_LABEL[p.status].lower())}. '
            "The write-up below describes the plan and will be replaced with results when it is finished.</p>"
        )
    return f"""<article class="wrap project">
<nav class="breadcrumb" aria-label="Breadcrumb"><a href="{e(site.url())}#projects">Projects</a> / <span>{e(p.category)}</span></nav>
<header class="project-header">
<p class="card-meta">{status_badge(p.status)}<time class="category" datetime="{p.date.isoformat()}">{p.date.strftime("%B %Y")}</time></p>
<h1>{e(p.title)}</h1>
<p class="lead">{e(p.summary)}</p>
<div class="actions">{"".join(buttons)}</div>
<ul class="tags">{tags}</ul>
</header>
{pending}
{metrics_html}
{cover}
<div class="project-layout">
{toc_html}
<div class="prose">
{writeup_html}
</div>
</div>
{figures}
{demo}
<nav class="pager" aria-label="More projects">{"".join(pager)}</nav>
</article>"""


def not_found_body(site: Site) -> str:
    return f"""<section class="wrap narrow">
<h1>Page not found</h1>
<p>The page you asked for does not exist. It may have moved when a project was renamed.</p>
<p><a class="button primary" href="{e(site.url())}">Back to all projects</a></p>
</section>"""

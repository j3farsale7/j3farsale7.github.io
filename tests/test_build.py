"""End-to-end build tests, including the real site content."""

import hashlib
from pathlib import Path

import pytest

from conftest import ROOT
from sitegen.build import build
from sitegen.checks import check_site
from sitegen.content import load_site


def tree_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(folder.rglob("*")):
        if f.is_file():
            h.update(str(f.relative_to(folder)).encode())
            h.update(f.read_bytes())
    return h.hexdigest()


@pytest.mark.parametrize("base", ["/", "/portfolio/"])
def test_real_site_builds_and_passes_checks(tmp_path, base):
    out = tmp_path / "out"
    report = build(ROOT, out, base)
    site = load_site(ROOT, base)
    assert len(report.pages) == len(site.projects) + 2  # home + projects + 404
    result = check_site(out, base)
    assert result.problems == []
    assert result.links_checked > 50


def test_build_is_deterministic(tmp_path):
    build(ROOT, tmp_path / "a")
    build(ROOT, tmp_path / "b")
    assert tree_hash(tmp_path / "a") == tree_hash(tmp_path / "b")


def test_output_folder_is_replaced(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "stale.html").write_text("old")
    build(ROOT, out)
    assert not (out / "stale.html").exists()


def test_every_project_has_a_page_and_card(tmp_path):
    out = tmp_path / "out"
    build(ROOT, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    for p in load_site(ROOT).projects:
        assert (out / "projects" / p.slug / "index.html").is_file()
        assert f'href="/projects/{p.slug}/"' in index


def test_data_values_are_escaped(factory, tmp_path):
    toml = """
title = "<script>alert(1)</script>"
summary = "Quote \\" and & ampersand"
category = "Alpha"
status = "complete"
date = 2026-01-01
order = 1
tags = ["<b>tag</b>"]
"""
    factory.project("evil", toml=toml)
    out = tmp_path / "out"
    build(factory.root, out)
    for f in [out / "index.html", out / "projects" / "evil" / "index.html"]:
        text = f.read_text(encoding="utf-8")
        assert "<script>alert" not in text
        assert "<b>tag</b>" not in text
        assert "&lt;script&gt;" in text
    assert check_site(out).problems == []


def test_static_files_are_fingerprinted(factory, tmp_path):
    factory.project("one")
    build(factory.root, tmp_path / "a")
    css_a = [p.name for p in (tmp_path / "a" / "assets").glob("style.*.css")]
    (factory.root / "static" / "style.css").write_text("body{color:red}", encoding="utf-8")
    build(factory.root, tmp_path / "b")
    css_b = [p.name for p in (tmp_path / "b" / "assets").glob("style.*.css")]
    assert len(css_a) == len(css_b) == 1 and css_a != css_b
    assert css_b[0] in (tmp_path / "b" / "index.html").read_text(encoding="utf-8")


def test_assets_copied_and_cover_used(factory, tmp_path):
    toml = """
title = "With cover"
summary = "s"
category = "Beta"
status = "in-progress"
date = 2026-01-01
order = 1
cover = "assets/cover.svg"
cover_alt = "The cover"
"""
    factory.project("covered", toml=toml, assets={"assets/cover.svg": b"<svg xmlns='http://www.w3.org/2000/svg'/>"})
    out = tmp_path / "out"
    build(factory.root, out)
    assert (out / "projects" / "covered" / "assets" / "cover.svg").is_file()
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'src="/projects/covered/assets/cover.svg" alt="The cover"' in index
    page = (out / "projects" / "covered" / "index.html").read_text(encoding="utf-8")
    assert "This project is in progress" in page
    assert check_site(out).problems == []


def test_table_alignment_becomes_class(factory, tmp_path):
    factory.project("one")
    out = tmp_path / "out"
    build(factory.root, out)
    page = (out / "projects" / "one" / "index.html").read_text(encoding="utf-8")
    assert 'class="align-right"' in page
    assert "style=" not in page


def test_table_of_contents(factory, tmp_path):
    factory.project("one")
    out = tmp_path / "out"
    build(factory.root, out)
    page = (out / "projects" / "one" / "index.html").read_text(encoding="utf-8")
    assert '<a href="#overview">Overview</a>' in page
    assert '<a href="#results">Results</a>' in page


def test_prev_next_links(factory, tmp_path):
    factory.project("one", order=1, title="First")
    factory.project("two", order=2, title="Second")
    out = tmp_path / "out"
    build(factory.root, out)
    first = (out / "projects" / "one" / "index.html").read_text(encoding="utf-8")
    second = (out / "projects" / "two" / "index.html").read_text(encoding="utf-8")
    assert 'href="/projects/two/"' in first and "Previous" not in first
    assert 'href="/projects/one/"' in second and "<span>Next</span>" not in second


def test_sitemap_and_robots(factory, tmp_path):
    factory.project("one")
    out = tmp_path / "out"
    build(factory.root, out, "/sub/")
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://example.github.io/sub/</loc>" in sitemap
    assert "<loc>https://example.github.io/sub/projects/one/</loc><lastmod>2026-01-01</lastmod>" in sitemap
    assert "Sitemap: https://example.github.io/sub/sitemap.xml" in (out / "robots.txt").read_text()
    assert (out / ".nojekyll").exists()


def test_stats_counts(factory, tmp_path):
    factory.project("one", order=1)
    toml = """
title = "Two"
summary = "s"
category = "Beta"
status = "in-progress"
date = 2026-01-01
order = 2
"""
    factory.project("two", toml=toml)
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "<dt>Projects</dt><dd>2</dd>" in index
    assert "Complete" not in index
    assert "<dt>In progress</dt><dd>1</dd>" in index
    assert "<dt>Areas</dt><dd>2</dd>" in index


def test_thumbnail_used_on_card(factory, tmp_path):
    toml = """
title = "Thumb"
summary = "s"
category = "Alpha"
status = "in-progress"
date = 2026-01-01
order = 1
cover = "assets/big.webp"
cover_alt = "Big picture"
thumbnail = "assets/small.webp"
"""
    factory.project("thumb", toml=toml, assets={"assets/big.webp": b"RIFF", "assets/small.webp": b"RIFF"})
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    page = (out / "projects" / "thumb" / "index.html").read_text(encoding="utf-8")
    assert 'class="photo" src="/projects/thumb/assets/small.webp" alt="Big picture"' in index
    assert "big.webp" not in index
    assert 'src="assets/big.webp" alt="Big picture"' in page
    assert check_site(out).problems == []


def _set_home(factory, text):
    path = factory.root / "site.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n[home]\n" + text, encoding="utf-8")


def test_home_settings(factory, tmp_path):
    factory.project("one")
    _set_home(factory, 'heading = "Hello <there>"\nshow_stats = false\nshow_filters = false\n')
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "<h1>Hello &lt;there&gt;</h1>" in index
    assert 'class="stats"' not in index
    assert 'class="filters"' not in index
    assert check_site(out).problems == []


def test_home_defaults(factory, tmp_path):
    factory.project("one")
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "<h1>Tester</h1>" in index
    assert 'class="stats"' in index and 'class="filters"' in index
    # The area buttons start folded away behind the toggle button.
    assert 'aria-controls="area-chips"' in index
    assert '<ul class="chips" id="area-chips" aria-label="Filter by area" hidden>' in index


def test_real_site_has_no_stat_boxes(tmp_path):
    out = tmp_path / "out"
    build(ROOT, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'class="stats"' not in index


def _append(factory, text):
    path = factory.root / "site.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n" + text, encoding="utf-8")


def test_contact_section(factory, tmp_path):
    factory.project("one")
    _append(factory, '[contact]\ntext = "Write to me."\nemails = ["a@example.com", "b.c@example.org"]\n')
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert '<section id="contact"' in index
    assert "<p>Write to me.</p>" in index
    assert '<a href="mailto:a@example.com">a@example.com</a>' in index
    assert '<a href="mailto:b.c@example.org">b.c@example.org</a>' in index
    # The menu on every page links to it.
    page = (out / "projects" / "one" / "index.html").read_text(encoding="utf-8")
    assert '<a href="/#contact">Contact</a>' in page


def test_no_contact_section_without_emails(factory, tmp_path):
    factory.project("one")
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert 'id="contact"' not in index and "#contact" not in index


def test_complete_projects_have_no_badge(factory, tmp_path):
    factory.project("done", order=1)
    d = factory.project("wip", order=2)
    toml = (d / "project.toml").read_text(encoding="utf-8").replace('"complete"', '"in-progress"')
    (d / "project.toml").write_text(toml, encoding="utf-8")
    out = tmp_path / "out"
    build(factory.root, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    assert "status-complete" not in index and ">Complete<" not in index
    assert index.count("status-in-progress") == 1
    done = (out / "projects" / "done" / "index.html").read_text(encoding="utf-8")
    wip = (out / "projects" / "wip" / "index.html").read_text(encoding="utf-8")
    assert "status-complete" not in done and '<p class="card-meta"><time' in done
    assert "status-in-progress" in wip

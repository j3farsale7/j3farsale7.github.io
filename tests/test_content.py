"""Validation of site.toml and the per-project data files."""

import pytest

from sitegen.build import build
from sitegen.content import ContentError, load_site


def problems_for(factory, toml=None, writeup="## A\n\ntext\n", slug="proj", assets=None):
    factory.project(slug, toml=toml, writeup=writeup, assets=assets)
    with pytest.raises(ContentError) as err:
        load_site(factory.root)
    return "\n".join(err.value.problems)


BASE = """
title = "T"
summary = "S"
category = "Alpha"
status = "complete"
date = 2026-01-01
order = 1
"""


def test_valid_site_loads(factory):
    factory.project("one", order=1, title="One")
    factory.project("two", order=2, title="Two")
    site = load_site(factory.root)
    assert [p.slug for p in site.projects] == ["one", "two"]
    assert site.url("projects/one/") == "/projects/one/"


def test_projects_sorted_by_order(factory):
    factory.project("zzz", order=1)
    factory.project("aaa", order=2)
    assert [p.slug for p in load_site(factory.root).projects] == ["zzz", "aaa"]


def test_missing_required_field(factory):
    assert "missing required field 'title'" in problems_for(factory, BASE.replace('title = "T"\n', ""))


def test_wrong_type(factory):
    assert "field 'order' must be int" in problems_for(factory, BASE.replace("order = 1", 'order = "1"'))


def test_bool_is_not_int(factory):
    assert "field 'order' must be int" in problems_for(factory, BASE.replace("order = 1", "order = true"))


def test_bad_status(factory):
    assert "status 'done' must be one of" in problems_for(factory, BASE.replace('"complete"', '"done"'))


def test_unknown_category(factory):
    assert "category 'Gamma' is not listed" in problems_for(factory, BASE.replace('"Alpha"', '"Gamma"'))


def test_unknown_field_is_reported(factory):
    assert "unknown field 'titel'" in problems_for(factory, BASE + 'titel = "typo"\n')


def test_bad_url(factory):
    assert "repo 'github.com/x' must start with http" in problems_for(factory, BASE + 'repo = "github.com/x"\n')


def test_missing_cover_file(factory):
    msg = problems_for(factory, BASE + 'cover = "assets/nope.svg"\ncover_alt = "x"\n')
    assert "cover 'assets/nope.svg' does not exist" in msg


def test_cover_needs_alt_text(factory):
    msg = problems_for(factory, BASE + 'cover = "assets/c.svg"\n', assets={"assets/c.svg": b"<svg/>"})
    assert "cover_alt is required" in msg


def test_figure_needs_alt_and_existing_file(factory):
    toml = BASE + '[[figures]]\nsrc = "assets/f.svg"\n'
    msg = problems_for(factory, toml)
    assert "figures[0]: missing required field 'alt'" in msg
    assert "src 'assets/f.svg' does not exist" in msg


def test_complete_project_needs_writeup(factory):
    assert "complete project needs a writeup.md" in problems_for(factory, BASE, writeup=None)


def test_bad_slug(factory):
    assert "folder name must be lower-case" in problems_for(factory, BASE, slug="Bad_Name")


def test_long_summary(factory):
    assert "keep it under 240" in problems_for(factory, BASE.replace('summary = "S"', f'summary = "{"x" * 300}"'))


def test_duplicate_order(factory):
    factory.project("one", order=1)
    factory.project("two", order=1)
    with pytest.raises(ContentError) as err:
        load_site(factory.root)
    assert "order 1 is already used by 'one'" in str(err.value)


def test_toml_syntax_error(factory):
    assert "project.toml" in problems_for(factory, 'title = "unclosed\n')


def test_all_problems_reported_at_once(factory):
    toml = BASE.replace('"complete"', '"done"').replace('"Alpha"', '"Gamma"') + 'repo = "x"\n'
    msg = problems_for(factory, toml)
    assert msg.count("\n") >= 2


def test_bad_base_url(factory):
    factory.project("one")
    with pytest.raises(ContentError) as err:
        load_site(factory.root, base_url="sub")
    assert "base_url 'sub' must start and end with '/'" in str(err.value)


def test_h1_in_writeup_rejected(factory, tmp_path):
    factory.project("one", writeup="# Not allowed\n\ntext\n")
    with pytest.raises(ContentError) as err:
        build(factory.root, tmp_path / "out")
    assert "write-ups must start at '##' headings" in str(err.value)


def test_missing_thumbnail_file(factory):
    toml = BASE + 'cover = "assets/c.svg"\ncover_alt = "x"\nthumbnail = "assets/t.webp"\n'
    msg = problems_for(factory, toml, assets={"assets/c.svg": b"<svg/>"})
    assert "thumbnail 'assets/t.webp' does not exist" in msg


def test_thumbnail_needs_cover(factory):
    msg = problems_for(factory, BASE + 'thumbnail = "assets/t.webp"\n', assets={"assets/t.webp": b"x"})
    assert "thumbnail needs a cover" in msg


def _home(factory, text):
    factory.project("one")
    path = factory.root / "site.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n[home]\n" + text, encoding="utf-8")
    with pytest.raises(ContentError) as err:
        load_site(factory.root)
    return str(err.value)


def test_home_unknown_field(factory):
    assert "unknown field 'show_stat'" in _home(factory, "show_stat = false\n")


def test_home_wrong_type(factory):
    assert "field 'show_stats' must be bool" in _home(factory, 'show_stats = "no"\n')


def _site_problems(factory, extra):
    factory.project("one")
    path = factory.root / "site.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n" + extra, encoding="utf-8")
    with pytest.raises(ContentError) as err:
        load_site(factory.root)
    return "\n".join(err.value.problems)


def test_contact_email_validated(factory):
    text = _site_problems(factory, '[contact]\nemails = ["good@example.com", "not-an-email", "a b@x.com"]\n')
    assert "'not-an-email' is not an email address" in text
    assert "'a b@x.com' is not an email address" in text
    assert "good@example.com" not in text


def test_contact_unknown_field(factory):
    assert "[contact]: unknown field 'phone'" in _site_problems(factory, '[contact]\nphone = "123"\n')

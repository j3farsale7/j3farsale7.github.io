"""Colour settings: parsing, generated CSS, contrast warnings."""

import re

import pytest

from conftest import ROOT
from sitegen import theme
from sitegen.build import build
from sitegen.checks import check_site
from sitegen.content import ContentError, load_site


def _colors(factory, text):
    factory.project("one")
    path = factory.root / "site.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n" + text, encoding="utf-8")


def test_defaults_match_stylesheet():
    css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
    light = css[: css.index("@media (prefers-color-scheme: dark)")]
    dark = css[css.index("@media (prefers-color-scheme: dark)") :]
    for key, var in theme.VARIABLES.items():
        assert re.search(rf"{var}: {theme.DEFAULT_LIGHT[key]};", light), key
        assert re.search(rf"{var}: {theme.DEFAULT_DARK[key]};", dark), key


def test_real_site_colours_are_readable():
    site = load_site(ROOT)
    assert theme.contrast_warnings(site.theme) == []


@pytest.mark.parametrize("a,b,ratio", [("#000000", "#ffffff", 21.0), ("#ffffff", "#ffffff", 1.0),
                                       ("#777777", "#ffffff", 4.48), ("#ff0000", "#ffffff", 4.00),
                                       ("#00ff00", "#000000", 15.30), ("#0000ff", "#ffffff", 8.59)])
def test_contrast_known_values(a, b, ratio):
    assert theme.contrast(a, b) == pytest.approx(ratio, abs=0.01)


def test_short_hex_expanded():
    assert theme.contrast("#000", "#fff") == pytest.approx(21.0)


def test_custom_colours_reach_the_page(factory, tmp_path):
    _colors(factory, '[colors]\naccent = "#AA0000"\n[colors.dark]\nbackground = "#000000"\n')
    out = tmp_path / "out"
    report = build(factory.root, out)
    css_files = list((out / "assets").glob("theme.*.css"))
    assert len(css_files) == 1
    css = css_files[0].read_text(encoding="utf-8")
    assert "--accent: #aa0000;" in css
    assert "--bg: #000000;" in css.split("@media")[1]
    assert "--fg: #1b1f24;" in css  # untouched colours keep their defaults
    index = (out / "index.html").read_text(encoding="utf-8")
    assert css_files[0].name in index
    assert "#aa0000" in (out / "favicon.svg").read_text(encoding="utf-8")
    assert report.warnings == []
    assert check_site(out).problems == []


def test_dark_mode_off(factory, tmp_path):
    _colors(factory, '[colors]\ndark_mode = false\nbackground = "#fafafa"\n')
    out = tmp_path / "out"
    build(factory.root, out)
    css = next((out / "assets").glob("theme.*.css")).read_text(encoding="utf-8")
    dark_part = css.split("@media")[1]
    assert "--bg: #fafafa;" in dark_part
    assert 'content="light"' in (out / "index.html").read_text(encoding="utf-8")


def test_low_contrast_warns(factory, tmp_path):
    _colors(factory, '[colors]\ntext = "#cccccc"\n')
    report = build(factory.root, tmp_path / "out")
    assert any("light mode: body text" in w and "below the 4.5:1" in w for w in report.warnings)


def test_dark_warnings_skipped_when_dark_mode_off(factory, tmp_path):
    _colors(factory, '[colors]\ndark_mode = false\n[colors.dark]\ntext = "#111111"\n')
    report = build(factory.root, tmp_path / "out")
    assert report.warnings == []


@pytest.mark.parametrize("text,msg", [
    ('[colors]\naccent = "red"\n', "must be a hex colour"),
    ('[colors]\naccent = "#12345"\n', "must be a hex colour"),
    ('[colors]\naccnet = "#123456"\n', "unknown colour 'accnet'"),
    ('[colors]\ndark_mode = "yes"\n', "dark_mode must be true or false"),
    ('[colors.dark]\ntext = 5\n', "must be a hex colour"),
])
def test_bad_colours_rejected(factory, text, msg):
    _colors(factory, text)
    with pytest.raises(ContentError) as err:
        load_site(factory.root)
    assert msg in str(err.value)

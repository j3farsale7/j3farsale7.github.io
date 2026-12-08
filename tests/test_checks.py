"""The output checker must catch each class of problem it claims to catch.
Each test builds a tiny output folder with one known defect."""

from pathlib import Path

from sitegen.checks import check_site


def page(body: str, lang: bool = True, head: str = "") -> str:
    lang_attr = ' lang="en"' if lang else ""
    return f"<!DOCTYPE html><html{lang_attr}><head><title>t</title>{head}</head><body>{body}</body></html>"


def run(tmp_path: Path, files: dict[str, str], base: str = "/", budget: int = 10**9):
    for name, text in files.items():
        f = tmp_path / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return check_site(tmp_path, base, budget)


GOOD = page('<h1 id="top">Hi</h1><a href="/about/">About</a><a href="/about/#team">Team</a>'
            '<a href="#top">Top</a><img src="/a.svg" alt="x"><a href="https://external.example/">x</a>')
ABOUT = page('<h1>About</h1><h2 id="team">Team</h2><a href="../">Home</a><a href="sub.html">s</a>')


def test_clean_site_passes(tmp_path):
    r = run(tmp_path, {"index.html": GOOD, "about/index.html": ABOUT,
                       "about/sub.html": page("<h1>s</h1>"), "a.svg": "<svg/>"})
    assert r.problems == []
    assert r.pages == 3
    assert r.links_checked == 6


def test_broken_link(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="/missing/">m</a>')})
    assert any("broken link" in p and "missing/index.html" in p for p in r.problems)


def test_broken_relative_asset(tmp_path):
    r = run(tmp_path, {"p/index.html": page('<h1>x</h1><img src="assets/x.svg" alt="x">')})
    assert any("p/assets/x.svg does not exist" in p for p in r.problems)


def test_missing_anchor(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="#nowhere">n</a>')})
    assert any("missing anchor #nowhere" in p for p in r.problems)


def test_link_outside_base(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="/other/">o</a>')}, base="/site/")
    assert any("outside the site" in p for p in r.problems)


def test_link_escaping_root(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="../../x">o</a>')})
    assert any("outside the site" in p for p in r.problems)


def test_base_url_respected(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="/site/a/">a</a>'),
                       "a/index.html": page("<h1>a</h1>")}, base="/site/")
    assert r.problems == []


def test_img_without_alt(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><img src="data:,">')})
    assert any("img without alt" in p for p in r.problems)


def test_iframe_without_title(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><iframe src="https://e.com"></iframe>')})
    assert any("iframe without title" in p for p in r.problems)


def test_empty_link_text(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="#"> </a>')})
    assert any("<a> has no text" in p for p in r.problems)


def test_link_with_image_alt_counts_as_text(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>x</h1><a href="/"><img src="data:," alt="home"></a>')})
    assert r.problems == []


def test_missing_lang(tmp_path):
    r = run(tmp_path, {"index.html": page("<h1>x</h1>", lang=False)})
    assert any("no lang attribute" in p for p in r.problems)


def test_two_h1(tmp_path):
    r = run(tmp_path, {"index.html": page("<h1>a</h1><h1>b</h1>")})
    assert any("exactly one h1, found 2" in p for p in r.problems)


def test_skipped_heading_level(tmp_path):
    r = run(tmp_path, {"index.html": page("<h1>a</h1><h3>c</h3>")})
    assert any("skips from h1 to h3" in p for p in r.problems)


def test_duplicate_id(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1 id="a">a</h1><p id="a">b</p>')})
    assert any("duplicate id 'a'" in p for p in r.problems)


def test_unclosed_tag(tmp_path):
    r = run(tmp_path, {"index.html": page("<h1>a</h1><div><p>x</p>")})
    assert any("<div> is never closed" in p for p in r.problems)


def test_misnested_tags(tmp_path):
    r = run(tmp_path, {"index.html": page("<h1>a</h1><p><em>x</p></em>")})
    assert any("</p> closes <em>" in p for p in r.problems)


def test_page_weight_budget(tmp_path):
    r = run(tmp_path, {"index.html": page('<h1>a</h1><img src="/big.svg" alt="b">',
                                          head='<link rel="stylesheet" href="/s.css">'),
                       "big.svg": "x" * 5000, "s.css": "y" * 1000}, budget=4000)
    assert r.page_weights["index.html"] > 6000
    assert any("over the budget" in p for p in r.problems)

# Portfolio Site with a Verified Static Site Generator

My engineering portfolio, live at **https://jaafarsaleh.dev**. It lists
every project with a write-up, headline results, figures and, where a project
has one, an embedded live demo.

The site is built by a small static site generator written for it in Python,
using **only the standard library**. It has its own Markdown renderer and its
own output checker, and both are verified the same way as my hardware
projects: against an independent reference implementation, with random
inputs, and with bugs injected on purpose to prove the tests catch them.

| | |
|---|---|
| **Generator** | about 1,600 lines of Python 3.11+, no runtime dependencies |
| **Content model** | one folder per project: `project.toml` + `writeup.md` + `assets/`; site text, layout switches and colours in `site.toml` |
| **Markdown** | CommonMark subset plus tables, raw HTML always escaped, unsafe link schemes refused |
| **Differential test** | **100,000** random documents, output identical to markdown-it-py (reference) |
| **Tests** | **609** pass (unit, end-to-end, directed and 500 random Markdown cases) |
| **Mutation score** | **56 / 56** injected bugs detected |
| **Output checks** | well-formed HTML, every internal link and anchor, accessibility rules, page weight budget |
| **Build time** | about 30 ms for this site, 2 to 3 ms per extra project |
| **Largest page** | 216 kB including all images (budget 350 kB) |
| **Deploy** | GitHub Actions: test, fuzz, mutation, build, check, then GitHub Pages |

---

## Architecture

![Build and verification flow](docs/architecture.svg)

| Part | What it does | File |
|---|---|---|
| Content loader | Parses `site.toml` and every `project.toml`, validates them against a schema and reports every problem at once with file and field | `sitegen/content.py` |
| Markdown renderer | Renders write-ups. Collects headings for the table of contents and gives each one a unique id | `sitegen/markdown.py` |
| Templates | Plain Python functions that build the home page, project pages and 404 page. Every data value is HTML-escaped | `sitegen/templates.py` |
| Build | Fingerprints CSS and JS, copies project assets, writes `sitemap.xml`, `robots.txt` and `.nojekyll`. Deterministic output | `sitegen/build.py` |
| Checker | Reads only the output folder and checks structure, links, accessibility and page weight | `sitegen/checks.py` |
| Theme | Turns the `[colors]` settings into a stylesheet and favicon, and checks text contrast | `sitegen/theme.py` |
| CLI | `build`, `check`, `serve`, `new` | `sitegen/__main__.py` |

### Pages

* **Home page**: heading, tagline, links, optional counts (projects,
  in progress, areas), a search box, a "Filter by area" button
  that opens the area buttons, one card per project, an About
  section and an optional Contact section with email links. The filter is progressive enhancement: without JavaScript every
  project is listed and the bar stays hidden. A link such as
  `/?area=Networking` opens the page already filtered.
* **Project page**: date, an "In progress" or "Planned" badge for unfinished work, summary, links to the source and live demo,
  a grid of headline metrics, a cover diagram, a table of contents, the
  write-up, a figure gallery, an embedded demo (sandboxed iframe) and links to
  the previous and next project. Unfinished projects show a notice.
* **404 page**, **sitemap.xml** and **robots.txt**.

The pages follow the visitor's light or dark preference (or stay light, as a
setting), work on phones, need no external fonts or frameworks, and load a
2 kB script. Colours come from `site.toml` through a generated stylesheet,
and the build warns about any text colour with a WCAG contrast below 4.5:1.

---

## Editing your site

### Who can change it

Only accounts with write access to this repository can change the site, and
by default that is only the owner. Anyone can read the code and suggest a
change with a pull request, but nothing reaches the site unless the owner
merges it. To keep it that way, check **Settings, Collaborators** in the
repository and make sure nobody else is listed.

### Where everything is

| To change | Edit |
|---|---|
| Big heading, tagline, About text, browser tab title | `site.toml`, `[site]` and `[home]` |
| Show or hide the count boxes, or the filter and search bar | `site.toml`, `[home]`: `show_stats`, `show_filters` |
| Colours (light and dark) | `site.toml`, `[colors]` and `[colors.dark]` |
| Buttons under the tagline (GitHub, LinkedIn, CV...) | `site.toml`, `[[links]]` blocks |
| Contact section and its email addresses | `site.toml`, `[contact]` (`emails = []` hides it) |
| The areas used to group projects | `site.toml`, `categories` |
| A project's card and page | `content/projects/<name>/project.toml` and `writeup.md` |
| Project order | `order` in each `project.toml` (smaller comes first) |

`site.toml` is commented line by line, so open it in any text editor (VS Code,
Notepad++ or Notepad) and change the text between the quotes.

**Colours** are hex codes such as `"#0b6e6e"`. Change any of them, and the
build prints a warning if a text colour becomes hard to read:

```
Warning: light mode: body text (text #cccccc on background #ffffff) has contrast 1.61:1, below the 4.5:1 needed to be easy to read
```

Set `dark_mode = false` to keep the light colours even for visitors who use
dark mode. The favicon follows the `accent` colour.

### Add a project

1. Create the folder from the template (the name becomes the web address,
   lower case words joined by `-`):

   ```
   python -m sitegen new my-android-app --title "My Android App" --category "Android"
   ```

   ```
   Created content/projects/my-android-app: edit project.toml and writeup.md, then run make build
   ```

   With `make`: `make new SLUG=my-android-app TITLE="My Android App" CATEGORY="Android"`.
   The category must be one of `categories` in `site.toml`; "Android" is
   already there. To add a new area, add it to that list first.
2. Fill in `content/projects/my-android-app/project.toml` (fields below) and
   write the page text in `writeup.md`, starting with `## Overview`.
3. Put images in its `assets/` folder and point to them from `project.toml`
   (`cover`, `thumbnail`, `[[figures]]`) or from the write-up
   (`![What it shows](assets/picture.png)`). For a phone app, a 16:9
   `thumbnail` (for example 640 x 360) makes the home page card look best;
   without one, the card shows the whole cover image.

To remove a project, delete its folder. To hide one for a while, move the
folder out of `content/projects/`.

The fields of `project.toml`, from the RISC-V project:

```toml
title = "RV32I 5-Stage Pipelined RISC-V CPU"
summary = "A RISC-V CPU written from scratch in Verilog ..."
category = "Digital Design and Computer Architecture"   # must be listed in site.toml
status = "complete"                                     # complete (no badge), in-progress or planned
date = 2026-12-05
order = 1                                               # position on the home page, unique
tags = ["Verilog", "RISC-V", "Icarus Verilog"]
repo = "https://github.com/j3farsale7/rv32i-pipeline-cpu"
demo = ""                                               # optional URL, embedded on the page
# website = "https://example.com/"                      # optional link to a live website
cover = "assets/architecture.svg"                       # shown on the project page
cover_alt = "Block diagram of the five pipeline stages ..."
# thumbnail = "assets/thumbnail.webp"                   # optional smaller image for the home page card

[[metrics]]
label = "Official rv32ui tests"
value = "41 / 41 pass"

[[figures]]
src = "assets/pipeline_diagram.svg"
alt = "Pipeline occupancy diagram ..."
caption = "Pipeline diagram produced by the testbench ..."
```

Write-ups start at `##` headings, because the project title is the page's only
`h1`. Images in a write-up use paths relative to the project folder, for
example `![Block diagram](assets/architecture.svg)`.

If something is wrong, the build stops and lists every problem:

```
$ python -m sitegen build
Build failed, fix these problems:
  projects/my-new-project/project.toml: category 'Robotics' is not listed in site.toml categories
  projects/my-new-project/project.toml: status 'finished' must be one of complete, in-progress, planned
```

The checks cover required fields and their types, unknown fields (catches
typos such as `titel`), allowed statuses and categories, URL format, unique
`order`, that every cover, thumbnail and figure file exists and has alt text,
summary length, a write-up for every complete project, no `#` headings in
write-ups, and every colour.

### Preview before publishing

```
python -m sitegen serve
```

Open http://localhost:8000/, look at your change, then press Ctrl+C. Run
`python -m sitegen check` as well to catch broken links or missing alt text.
(With `make`: `make serve` and `make check`.)

### Publish with GitHub Desktop

1. Open GitHub Desktop. If the repository is not listed, use **File, Add
   local repository** and pick this folder.
2. The **Changes** tab lists every file you changed. Click one to see exactly
   what changed.
3. Write a short summary at the bottom left (for example "Add My Android
   App"), then click **Commit to main**.
4. Click **Push origin** at the top.
5. The **Actions** tab of the repository on github.com shows the run. When it
   turns green (about 2 minutes), the live site has the change. If it turns
   red, open it: the failing step shows the same message the build shows on
   your laptop.

## Verification

| Layer | What it checks | Result |
|---|---|---|
| **Differential Markdown test** (`tests/test_markdown.py`, `tests/mdgen.py`) | Random documents built from the supported subset are rendered by `sitegen.markdown` and by markdown-it-py, the reference CommonMark implementation. The outputs must be identical after whitespace normalisation | 100,000 documents (seeds 0 to 99,999), 0 differences |
| **Directed Markdown cases** | Escaping, unsafe links, attribute quoting, heading ids, table padding and alignment, Windows line endings | 27 tests pass |
| **Content validation** (`tests/test_content.py`) | One test per schema rule, plus "all problems reported at once" | 26 tests pass |
| **Output checker** (`tests/test_checks.py`) | One tiny site per defect class, each with exactly that defect, and one clean site that must pass | 18 tests pass |
| **End-to-end build** (`tests/test_build.py`) | The real site under `/` and under `/portfolio/` passes every check; data values are escaped; builds are byte-identical; fingerprints change with content; stale files are removed; sitemap, TOC, pager, counters, card thumbnails, home page settings, the Contact section and status badges are right | 20 tests pass |
| **Colours** (`tests/test_theme.py`) | Defaults match the stylesheet, known WCAG contrast values, custom colours reach the page and favicon, bad colours are rejected, low contrast warns | 18 tests pass |
| **Mutation testing** (`scripts/mutation_test.py`) | 56 realistic bugs injected one at a time into every module. The suite must fail for each | 56 / 56 detected |

### What the random test found

The differential test found **four real bugs** in the renderer while it was
being written. Each fix is now covered by the random generator and, where it
helps, a directed case:

| Bug | Input that showed it |
|---|---|
| Link targets with balanced parentheses were cut short | `[x](https://example.com/path(1))` |
| `javascript:` was refused for links but allowed for images | `![x](javascript:alert(1))` |
| A block quote ended at a line without `>`, but CommonMark continues the paragraph ("lazy continuation") | `> quote` followed by `lazy line` |
| A lazy line that looked like a heading underline turned the quote into a heading | `> quote` followed by `===` |

The last one only appeared after about 5,000 random documents, which is why
the CI run uses 3,000 documents per push and the full 100,000 were run before
release (`make fuzz FUZZ=100000`).

### Mutation testing: testing the tests

`make mutation` copies the repository to a temporary folder for each mutant,
applies one bug and runs the test suite. The working tree is never touched.

| Area | Injected bugs (all detected) |
|---|---|
| Markdown | `&` or `<` not escaped, `javascript:` allowed, backslash escapes ignored, code span padding kept, strong rendered as em, intraword `_` emphasis, hard breaks ignored, setext levels swapped, list start ignored, table alignment swapped, short rows not padded, no lazy continuation, nested parentheses, duplicate heading ids, closing `#` kept |
| Content | status, category, cover file, thumbnail file, unknown fields or unknown `[home]` or `[contact]` settings not validated, contact emails not validated, duplicate order allowed, `true` accepted as a number, wrong sort order |
| Build and templates | base URL ignored, `h1` allowed in write-ups, inline styles kept, stale output kept, assets not copied, fingerprint ignores content, title or tags not escaped, cover alt dropped, card thumbnail ignored, Complete badge shown, Contact missing from the menu, count boxes or filters shown when switched off, heading ignored, pager links wrong |
| Colours | contrast check off, wrong luminance weights, dark colours ignored, hex codes not validated, `dark_mode = false` ignored |
| Checker | broken links, anchors, missing alt, skipped heading levels, h1 count, duplicate ids or page budget ignored, relative links resolved from the wrong folder |

---

## Results

All numbers come from real runs (`make figures` regenerates the charts and
`docs/results.json`).

| Measurement | Value |
|---|---:|
| Pages built for this site | 13 |
| Files in the output | 57 |
| Internal links checked | 264 |
| Build time for this site | 25 to 35 ms |
| Build time per extra project | 2 to 3 ms |
| Largest page (intrusion detection project, with all images) | 216 kB |
| Home page (11 cards with thumbnails) | 196 kB |
| Page weight budget enforced in CI | 350 kB |

![Build time against number of projects](docs/build_scaling.svg)

Build time grows linearly with the number of projects: 1 to 2 s for 640
projects, each with the full RISC-V write-up. A portfolio will never get near
the point where incremental builds would matter.

![Page weight per page](docs/page_weight.svg)

---

## Design decisions and trade-offs

* **Own generator instead of Jekyll, Hugo or a JavaScript framework.** A
  framework would have been faster to start with. Writing the generator made
  the site an engineering project in its own right, keeps the build free of
  dependencies, and keeps the output small (no client-side framework).
* **A Markdown subset with a reference model, instead of full CommonMark.**
  Full CommonMark is a large specification. Defining the subset the write-ups
  need and proving with random tests that it matches a reference
  implementation gives the same confidence for the features actually used.
  The reference is only needed for the tests, never for building.
* **No raw HTML in write-ups.** Everything is escaped. A write-up cannot break
  the page layout or add scripts, at the cost of not being able to embed custom
  HTML. Live demos go through the `demo` field instead, which adds a sandboxed
  iframe.
* **Strict Content-Security-Policy** (`script-src 'self'`, `style-src 'self'`).
  No inline scripts or styles are allowed anywhere, so table alignment from
  Markdown is emitted as a class instead of a style attribute.
* **The checker reads only the output.** It knows nothing about the templates,
  so it also catches template bugs, and it would work on any static site.
* **Fingerprinted static files.** `style.<hash>.css` can be cached forever and
  still updates the moment the file changes.
* **Deterministic builds.** No timestamps or random values in the output, so
  two builds of the same input are byte-identical (tested), and a diff of the
  output shows exactly what a change did.
* **TOML for metadata.** It has dates and lists, gives clear syntax errors,
  and is in the Python standard library since 3.11.
* **Base URL is a setting.** The same content builds for a user site (`/`) or
  a project site (`/repo/`). CI builds and checks both.

---

## Repository layout

```
site.toml                 site settings: name, tagline, about, links, categories
content/projects/<slug>/  one folder per project (project.toml, writeup.md, assets/)
static/                   style.css, site.js, favicon.svg
sitegen/
  content.py              load and validate data files
  markdown.py             Markdown renderer
  templates.py            HTML templates
  build.py                build the output folder
  checks.py               output checker
  __main__.py             command line: build, check, serve, new
tests/
  mdgen.py                random Markdown generator
  reference.py            reference renderer (markdown-it-py) and normalisation
  test_markdown.py        directed and differential tests
  test_content.py         schema validation tests
  test_checks.py          checker tests
  test_build.py           end-to-end tests
scripts/
  mutation_test.py        bug injection
  figures.py              figures and measurements in docs/
docs/                     generated SVG figures and results.json
.github/workflows/ci.yml  CI and deploy to GitHub Pages
```

---

## Running it yourself

Everything runs on a normal laptop with free tools. Building the site needs
only Python 3.11 or newer (Python 3.10 also works after `pip install tomli`). The tests also need `pytest` and `markdown-it-py`.

### 1. Install the tools

**Windows with WSL (recommended, gives you `make`).** If WSL is not set up, run
`wsl --install` in PowerShell once, reboot, and open the "Ubuntu" app. Then:

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv make git
```

**macOS:** install Python 3.11+ from python.org or with `brew install python`.
`make` comes with the Xcode command line tools (`xcode-select --install`).

**Windows without WSL:** install Python 3.11+ from python.org (tick "Add
python.exe to PATH"). There is no `make`, so use the `python -m sitegen ...`
commands shown in step 7.

### 2. Get the code

```bash
git clone https://github.com/j3farsale7/j3farsale7.github.io.git
cd j3farsale7.github.io
```

### 3. Install the test tools in a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate          # on Windows PowerShell: .venv\Scripts\Activate.ps1
make install
```

`make build`, `make check` and `make serve` work without this step. Only the
tests need it.

### 4. Build, check and view the site

```bash
make serve
```

```
python3 -m sitegen serve --out build/site --port 8000
Built 13 pages, 57 files, 1183.4 KiB in 40 ms into build/site
Serving build/site at http://localhost:8000/  (Ctrl+C to stop)
```

Open **http://localhost:8000/** in a browser. Try the area filter and the
search box on the home page, then open a project. Press Ctrl+C to stop the
server. After editing content, stop it and run `make serve` again.

To run the output checks:

```bash
make check
```

```
Checked 13 pages and 264 internal links
page                                                 weight
404.html                                             15.8 KiB
index.html                                          192.1 KiB
projects/5g-core-control-panel/index.html            40.9 KiB
...
projects/rv32i-pipeline-cpu/index.html               97.3 KiB
...

All checks passed
```

Each line is the total size of one page including its CSS, JavaScript and
images. If a link is broken, a heading level is skipped, an image has no alt
text or a page is over budget, the command lists each problem with the page
and line number and exits with an error.

### 5. Run the tests

```bash
make test
```

```
........................................................................ [ 12%]
...
609 passed in 1.53s
```

This includes 500 random differential Markdown documents. For a longer run:

```bash
make fuzz FUZZ=20000
```

```
20000 passed, 27 deselected in 37.29s
```

To reproduce a failing random case, run one seed: `MD_SEED=5483 make fuzz
FUZZ=1`. The failure message prints the generated document.

### 6. Run the mutation test

```bash
make mutation
```

```
mutant                                        result     first failing test
md: '&' not escaped                           detected   test_directed_matches_reference[plain & <b>bold</b> "quoted"
md: '<' not escaped                           detected   test_data_values_are_escaped
...
checks: relative paths resolved from root     detected   test_real_site_builds_and_passes_checks[/]

Mutation score: 56 / 56 injected bugs detected
```

It takes about 30 seconds. `python3 scripts/mutation_test.py --list` shows all
mutants and `-k checks` runs only the ones whose name contains "checks".

### 7. Commands without make

| make | plain Python (works on Windows too) |
|---|---|
| `make build` | `python -m sitegen build` |
| `make check` | `python -m sitegen build` then `python -m sitegen check` |
| `make serve` | `python -m sitegen serve` |
| `make test` | `python -m pytest -q` |
| `make mutation` | `python scripts/mutation_test.py` |
| `make figures` | `python scripts/figures.py` |
| `make new ...` | `python -m sitegen new my-project --title "My Project" --category "Web"` |

Other options: `make build BASE_URL=/portfolio/` builds for a project site,
`make serve PORT=9000` uses another port, and `python -m sitegen check
--budget 200000` sets a stricter page budget.

### 8. Regenerate the figures

```bash
make figures
```

This builds the site, measures every page, times builds of synthetic sites
with 10 to 640 projects, and rewrites `docs/*.svg` and `docs/results.json`. The
same SVGs are copied to this site's own project page.

### 9. Deploy to GitHub Pages

The workflow in `.github/workflows/ci.yml` runs the tests, a 3,000-document
differential run, the mutation test and the output checks on every push, and
runs the tests and checks again on Python 3.10, 3.11 and 3.13. On
`main` it then deploys `build/site` to GitHub Pages. One-time setup:

1. The repository is named `j3farsale7.github.io` (a user site, served at the
   root). For any other name, set `base_url = "/<repo-name>/"` in `site.toml`.
2. In the repository, open **Settings, Pages** and set **Source** to
   **GitHub Actions**.
3. Push to `main`. The site is live after the workflow finishes (the "deploy"
   job shows the link). The custom domain jaafarsaleh.dev is set under
   **Settings, Pages, Custom domain**, and `site_url` in `site.toml` must match
   it so that the sitemap and link previews use the right address.

---

## Limitations and future work

* **Markdown subset.** Loose lists (blank lines between items), indented code
  blocks, reference-style links, footnotes and raw HTML are not supported. The
  subset is documented at the top of `sitegen/markdown.py`.
* **No syntax highlighting** in code blocks. A small highlighter for Verilog,
  C and Python would fit the same verification approach.
* **External links are not checked** in CI, to keep it free of network
  flakiness. A scheduled weekly job could check them.
* **The home page grows with every project.** Each card carries a thumbnail
  of about 10 to 25 kB plus about 1 kB of HTML, and the budget counts every
  image, even lazy-loaded ones. At about 20 projects the home page would pass
  the 350 kB budget, so it would need pagination or smaller thumbnails.
* **Accessibility checks are structural.** Colour contrast was checked once by
  computing the WCAG ratio of every text and background pair in both themes
  (all at least 4.5:1, level AA), and keyboard use was tried by hand. Neither is
  automated yet; a contrast check against the CSS variables would be a natural
  next step.
* **Future:** an RSS feed, per-project social preview images generated from the
  cover diagram, and the in-browser demos of the other projects embedded as
  they are finished.

## Licence

MIT, see [LICENSE](LICENSE).

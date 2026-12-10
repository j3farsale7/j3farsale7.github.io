"""Mutation testing: inject known bugs and require the test suite to catch them.

Each mutant replaces one exact piece of source code with a buggy version. The
repository is copied to a temporary folder for every mutant, so the working
tree is never modified. A mutant is "detected" when the test suite fails.

    python scripts/mutation_test.py            # run all mutants
    python scripts/mutation_test.py --list     # show them
    python scripts/mutation_test.py -k escape  # only mutants whose name matches
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (name, file, original, mutated)
MUTANTS = [
    # Markdown renderer
    ("md: '&' not escaped", "sitegen/markdown.py",
     'text.replace("&", "&amp;")', 'text.replace("&", "&")'),
    ("md: '<' not escaped", "sitegen/markdown.py",
     '.replace("<", "&lt;")', '.replace("<", "<")'),
    ("md: javascript: links allowed", "sitegen/markdown.py",
     'return not u.startswith(BAD_SCHEMES)', 'return True'),
    ("md: no backslash escapes", "sitegen/markdown.py",
     "            if nxt in ASCII_PUNCT:\n                out.append(escape(nxt))",
     "            if nxt in ASCII_PUNCT and False:\n                out.append(escape(nxt))"),
    ("md: code span keeps padding space", "sitegen/markdown.py",
     "code = code[1:-1]", "code = code"),
    ("md: strong renders as em", "sitegen/markdown.py",
     'tag = "strong" if run == 2 else "em"', 'tag = "em"'),
    ("md: underscore intraword emphasis", "sitegen/markdown.py",
     'return left and (not right or before in ASCII_PUNCT)', 'return left'),
    ("md: hard break ignored", "sitegen/markdown.py",
     "if trailing >= 2:", "if trailing >= 99:"),
    ("md: setext heading levels swapped", "sitegen/markdown.py",
     'setext = 1 if s.group(1)[0] == "=" else 2', 'setext = 2 if s.group(1)[0] == "=" else 1'),
    ("md: ordered list start ignored", "sitegen/markdown.py",
     'attr = f\' start="{start}"\' if ordered and start != 1 else ""', 'attr = ""'),
    ("md: table alignment right/left swapped", "sitegen/markdown.py",
     '    if right:\n        return "right"', '    if right:\n        return "left"'),
    ("md: short table rows not padded", "sitegen/markdown.py",
     'row = (row + [""] * len(aligns))[: len(aligns)]', 'row = row'),
    ("md: no lazy continuation in quotes", "sitegen/markdown.py",
     "elif lines[i].strip() and self._lazy_ok(inner, lines[i]):", "elif False:"),
    ("md: nested parens end url early", "sitegen/markdown.py",
     '        if c == "(":\n            depth += 1', '        if c == "(":\n            return None'),
    ("md: duplicate heading ids", "sitegen/markdown.py",
     'return base if count == 0 else f"{base}-{count}"', "return base"),
    ("md: closing ATX hashes kept", "sitegen/markdown.py",
     'content = re.sub(r"(?:^|[ \\t]+)#+[ \\t]*$", "", content)', "content = content"),
    # Content validation
    ("content: status not validated", "sitegen/content.py",
     "if status not in STATUSES:", "if False:"),
    ("content: category not validated", "sitegen/content.py",
     "if category and site.categories and category not in site.categories:", "if False:"),
    ("content: duplicate order allowed", "sitegen/content.py",
     "        if p.order in orders:", "        if False:"),
    ("content: unknown fields allowed", "sitegen/content.py",
     "for key in sorted(set(data) - known):", "for key in []:"),
    ("content: bool accepted as int", "sitegen/content.py",
     " or (kind is int and isinstance(value, bool))", ""),
    ("content: wrong sort order", "sitegen/content.py",
     "projects.sort(key=lambda p: (p.order, p.slug))", "projects.sort(key=lambda p: p.slug)"),
    ("content: missing cover file accepted", "sitegen/content.py",
     "if not (d / cover).is_file():", "if False:"),
    ("content: missing thumbnail file accepted", "sitegen/content.py",
     "if not (d / thumbnail).is_file():", "if False:"),
    ("templates: stats always shown", "sitegen/templates.py",
     "    if site.show_stats:", "    if True:"),
    ("templates: filters always shown", "sitegen/templates.py",
     "    if site.show_filters:", "    if True:"),
    ("templates: heading ignored", "sitegen/templates.py",
     "<h1>{e(site.heading)}</h1>", "<h1>{e(site.author)}</h1>"),
    ("content: unknown [home] fields allowed", "sitegen/content.py",
     'for key in sorted(set(home) - {"heading", "show_stats", "show_filters"}):', "for key in []:"),
    ("theme: contrast check disabled", "sitegen/theme.py",
     "            if ratio < AA:", "            if False:"),
    ("theme: luminance weights wrong", "sitegen/theme.py",
     "return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]", "return (lin[0] + lin[1] + lin[2]) / 3"),
    ("theme: dark colours ignored", "sitegen/theme.py",
     '        read(dark, theme.dark, f"{where}.dark", set())', "        pass"),
    ("theme: hex not validated", "sitegen/theme.py",
     "elif not isinstance(value, str) or not HEX_RE.match(value):", "elif not isinstance(value, str):"),
    ("theme: dark_mode false still follows system", "sitegen/theme.py",
     "    if theme.dark_mode:\n        css +=", "    if True:\n        css +="),
    ("templates: card ignores thumbnail", "sitegen/templates.py",
     "image = p.thumbnail or p.cover", "image = p.cover"),
    # Build and templates
    ("build: base_url ignored", "sitegen/content.py",
     'return self.base_url.rstrip("/") + "/" + path.lstrip("/")', 'return "/" + path.lstrip("/")'),
    ("build: h1 in write-up allowed", "sitegen/build.py",
     "if any(h.level == 1 for h in doc.headings):", "if False:"),
    ("build: alignment left as inline style", "sitegen/build.py",
     "html = _ALIGN.sub(r' class=\"align-\\1\"', doc.html)", "html = doc.html"),
    ("build: stale output kept", "sitegen/build.py",
     "        shutil.rmtree(out)", "        pass"),
    ("build: assets not copied", "sitegen/build.py",
     "            shutil.copyfile(asset, dest)", "            pass"),
    ("build: fingerprint ignores content", "sitegen/build.py",
     "digest = hashlib.sha256(data).hexdigest()[:10]", 'digest = "0000000000"'),
    ("templates: title not escaped", "sitegen/templates.py",
     "<h3>{e(p.title)}</h3>", "<h3>{p.title}</h3>"),
    ("templates: tags not escaped", "sitegen/templates.py",
     'tags = "".join(f"<li>{e(t)}</li>" for t in p.tags)\n    search',
     'tags = "".join(f"<li>{t}</li>" for t in p.tags)\n    search'),
    ("templates: cover alt dropped", "sitegen/templates.py",
     'src="{e(site.url(f"projects/{p.slug}/{image}"))}" alt="{e(p.cover_alt)}" ',
     'src="{e(site.url(f"projects/{p.slug}/{image}"))}" '),
    ("templates: Complete badge shown again", "sitegen/templates.py",
     '    if status == "complete":\n        return ""', '    if False:\n        return ""'),
    ("content: contact emails not validated", "sitegen/content.py",
     "if not isinstance(addr, str) or not EMAIL_RE.match(addr):", "if not isinstance(addr, str):"),
    ("content: unknown [contact] fields allowed", "sitegen/content.py",
     'for key in sorted(set(contact) - {"text", "emails"}):', "for key in []:"),
    ("templates: contact link missing from menu", "sitegen/templates.py",
     "if site.emails else \"\"\n    nav_links", "if False else \"\"\n    nav_links"),
    ("templates: pager links swapped", "sitegen/templates.py",
     "if prev:\n        pager.append(f'<a class=\"prev\" href=\"{e(site.url(f\"projects/{prev.slug}/\"))}\"",
     "if prev:\n        pager.append(f'<a class=\"prev\" href=\"{e(site.url(f\"projects/{p.slug}/\"))}\""),
    # Output checker
    ("checks: broken links ignored", "sitegen/checks.py",
     "            if not target.is_file():", "            if False:"),
    ("checks: anchors ignored", "sitegen/checks.py",
     "if tinfo is not None and frag not in tinfo.ids:", "if False:"),
    ("checks: alt not required", "sitegen/checks.py",
     'if tag == "img" and "alt" not in a:', "if False:"),
    ("checks: heading skip ignored", "sitegen/checks.py",
     "if self.last_level and level > self.last_level + 1:", "if False:"),
    ("checks: h1 count ignored", "sitegen/checks.py",
     "if self.h1 != 1:", "if False:"),
    ("checks: duplicate ids ignored", "sitegen/checks.py",
     'if a["id"] in self.info.ids:', "if False:"),
    ("checks: budget ignored", "sitegen/checks.py",
     "if total > budget:", "if False:"),
    ("checks: relative paths resolved from root", "sitegen/checks.py",
     '        folder = here.rsplit("/", 1)[0] + "/" if "/" in here else ""', '        folder = ""'),
]


def run_mutant(name: str, file: str, original: str, mutated: str, fuzz: int) -> tuple[bool, str, float]:
    start = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "build", "__pycache__", ".pytest_cache"))
        target = work / file
        src = target.read_text(encoding="utf-8")
        count = src.count(original)
        if count != 1:
            raise SystemExit(f"mutant '{name}': original text found {count} times in {file}")
        target.write_text(src.replace(original, mutated), encoding="utf-8")
        env = dict(os.environ, MD_FUZZ=str(fuzz), PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "tests"],
            cwd=work, env=env, capture_output=True, text=True,
        )
        detected = proc.returncode != 0
        killer = ""
        for line in proc.stdout.splitlines():
            if line.startswith("FAILED "):
                killer = line[len("FAILED "):].split(" - ")[0].split("::", 1)[-1][:60]
                break
    return detected, killer, time.perf_counter() - start


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("-k", default="")
    ap.add_argument("--fuzz", type=int, default=300, help="random Markdown documents per mutant run")
    ap.add_argument("--json", default="", help="write results to this file")
    args = ap.parse_args()
    mutants = [m for m in MUTANTS if args.k.lower() in m[0].lower()]
    if args.list:
        for m in mutants:
            print(f"{m[0]:<45} {m[1]}")
        return 0

    results = []
    print(f"{'mutant':<45} {'result':<10} first failing test")
    for name, file, original, mutated in mutants:
        detected, killer, secs = run_mutant(name, file, original, mutated, args.fuzz)
        results.append({"mutant": name, "file": file, "detected": detected, "killed_by": killer,
                        "seconds": round(secs, 2)})
        print(f"{name:<45} {'detected' if detected else 'SURVIVED':<10} {killer}", flush=True)
    caught = sum(r["detected"] for r in results)
    print(f"\nMutation score: {caught} / {len(results)} injected bugs detected")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return 0 if caught == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())

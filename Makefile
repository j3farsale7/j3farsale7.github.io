# Portfolio site. Run `make help` for the list of targets.

PYTHON   ?= python3
OUT      ?= build/site
BASE_URL ?= /
PORT     ?= 8000
FUZZ     ?= 2000

.PHONY: help install build check serve test fuzz mutation figures all clean

help:
	@echo "make install    install the test tools (pytest, markdown-it-py)"
	@echo "make build      build the site into $(OUT)  (BASE_URL=/ by default)"
	@echo "make check      check links, HTML, accessibility and page weight of the built site"
	@echo "make serve      build and serve on http://localhost:$(PORT)/"
	@echo "make test       unit, end-to-end and 500 random differential Markdown tests"
	@echo "make fuzz       differential Markdown test with FUZZ=$(FUZZ) random documents"
	@echo "make mutation   inject 44 bugs one at a time and require the tests to catch each"
	@echo "make figures    regenerate the SVG figures in docs/ from real runs"
	@echo "make all        test, build and check"
	@echo "make new SLUG=my-project TITLE=\"My Project\" CATEGORY=\"Web\"   add a project"

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

build:
	$(PYTHON) -m sitegen build --out $(OUT) --base-url $(BASE_URL)

check: build
	$(PYTHON) -m sitegen check --out $(OUT) --base-url $(BASE_URL)

serve:
	$(PYTHON) -m sitegen serve --out $(OUT) --port $(PORT)

test:
	$(PYTHON) -m pytest -q

fuzz:
	MD_FUZZ=$(FUZZ) $(PYTHON) -m pytest -q tests/test_markdown.py -k random

mutation:
	$(PYTHON) scripts/mutation_test.py

figures:
	$(PYTHON) scripts/figures.py

new:
	$(PYTHON) -m sitegen new $(SLUG) --title "$(TITLE)" --category "$(CATEGORY)"

all: test check

clean:
	rm -rf build .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

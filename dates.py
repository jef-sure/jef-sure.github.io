"""A hook of MkDocs: the day each page last changed, for sitemap.xml.

MkDocs would give every page the day of the build. The days come from
build/dates.json, which assemble.py writes; a page without one goes into the
sitemap without a date.
"""

import json
import os

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "dates.json")
DATES = {}


def on_config(config):
    DATES.clear()
    with open(FILE, encoding="utf-8") as f:
        DATES.update(json.load(f))


def on_page_markdown(markdown, page, config, files):
    # MkDocs looks for the latest of the dates, so none is an empty string
    page.update_date = DATES.get(page.file.src_uri) or ""

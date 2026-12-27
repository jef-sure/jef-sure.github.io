"""A hook of MkDocs: the description of a page for search engines.

It is the first paragraph of the page that says something: a line of badges,
of links to the other language or on where an article was first published is
passed over. Whole sentences are taken while they fit.

Where that paragraph does not tell what the page is about, the description is
written by hand: in the front matter of a page of pages/, and under
"descriptions" of the component in projects.yml for a page of its repository.
"""

import html
import os
import re
from html.parser import HTMLParser

import yaml
from mkdocs.exceptions import PluginError

HERE = os.path.dirname(os.path.abspath(__file__))
WRITTEN = {}

LONGEST = 160       # what a search engine shows, about
SHORTEST = 50
# an end of a sentence is not the point of "e.g." or "т. е."
SENTENCE = re.compile(r"(?<=[.!?])(?<!\b\w\.)(?<!e\.g\.)(?<!i\.e\.)\s+(?=[A-ZА-ЯЁ0-9`«\"])")

PUBLISHED = re.compile(r"(Translated from|First published|Перевод |Впервые опубликован)")
OTHER_LANGUAGE = re.compile(r"\s*(По-русски|In English|English version|Русская версия)\.?$")


class Paragraphs(HTMLParser):
    """The text of the paragraphs that stand in the page itself, each with how much of it is links."""

    def __init__(self):
        super().__init__()
        self.found = []         # [text, length of the links in it]
        self.within = []        # open elements a paragraph of the page is not in
        self.open = self.link = False

    def handle_starttag(self, tag, attrs):
        if tag in ("li", "table", "blockquote", "details", "pre"):
            self.within.append(tag)
        elif tag == "p" and not self.within:
            self.open = True
            self.found.append(["", 0])
        elif tag == "a":
            self.link = True
        elif tag == "br" and self.open:
            self.found[-1][0] += " "

    def handle_endtag(self, tag):
        if self.within and tag == self.within[-1]:
            self.within.pop()
        elif tag == "p":
            self.open = False
        elif tag == "a":
            self.link = False

    def handle_data(self, data):
        if self.open:
            self.found[-1][0] += data
            if self.link:
                self.found[-1][1] += len(data)


def shorten(text):
    """Whole sentences while they fit, or the first one cut at a word."""
    if len(text) <= LONGEST:
        return text
    taken = ""
    for sentence in SENTENCE.split(text):
        if len(taken) + len(sentence) + 1 > LONGEST:
            break
        taken = f"{taken} {sentence}".strip()
    if len(taken) >= SHORTEST:
        return taken
    cut = text[:LONGEST - 1].rsplit(" ", 1)[0].rstrip(" ,;:-–—(")
    return cut if cut[-1] in ".!?" else cut + "…"


def description(content):
    parser = Paragraphs()
    parser.feed(content)
    for text, links in parser.found:
        text = OTHER_LANGUAGE.sub("", " ".join(text.split()))
        if len(text) >= SHORTEST and links < len(text) / 2 and not PUBLISHED.match(text):
            text = shorten(text)
            return text[:-1] + "." if text.endswith(":") else text
    return None


def on_config(config):
    WRITTEN.clear()
    with open(os.path.join(HERE, "projects.yml"), encoding="utf-8") as f:
        for section, project in yaml.safe_load(f)["projects"].items():
            for path, text in project.get("descriptions", {}).items():
                WRITTEN[f"{section}/{path}"] = text


def on_files(files, config):
    missing = [path for path in WRITTEN if files.get_file_from_path(path) is None]
    if missing:
        raise PluginError(f"projects.yml describes pages the site does not have: {', '.join(missing)}")


def on_page_content(content, page, config, files):
    text = page.meta.get("description") or WRITTEN.get(page.file.src_uri) or description(content)
    if text:
        # the theme puts it between quotes as it is
        page.meta["description"] = html.escape(html.unescape(text))
    return content

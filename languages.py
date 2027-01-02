"""A hook of MkDocs: the language of a page, and its twin in the other one.

The theme marks every page as English. Here a Russian page says so in
<html lang>, for screen readers, translators and search engines, and the two
versions of a page name each other by hreflang links in the <head>
(overrides/main.html writes them), so that a search engine shows a reader the
one in their language.

A Russian page is told by its path, in any of the ways the repositories name
their files:

    dgx/api-ru.md                    dgx/api-en.md
    articles/soft-pen-ru/index.md    articles/soft-pen-en/index.md
    pn5180/ru/api.md                 pn5180/en/api.md
    dgx-ui/ru/index.md               dgx-ui/index.md

A page without a twin gets the language alone.
"""

import re
from urllib.parse import urljoin

FOLDER = re.compile(r"(^|/)ru/")
SUFFIX = re.compile(r"-ru(\.md|/index\.md)$")
TWINS = {}              # the path of a page: {language: address}, for both of a pair


def russian(path):
    return bool(FOLDER.search(path) or SUFFIX.search(path))


def english(path, paths):
    """The path of the English version of a Russian page, or None."""
    for en in (FOLDER.sub(r"\1en/", path), SUFFIX.sub(r"-en\1", path),
               FOLDER.sub(r"\1", path), SUFFIX.sub(r"\1", path)):
        if en != path and en in paths:
            return en
    return None


def on_files(files, config):
    TWINS.clear()
    pages = {file.src_uri: file for file in files.documentation_pages()}
    for path, file in pages.items():
        en = english(path, pages) if russian(path) else None
        if en:
            TWINS[path] = TWINS[en] = {
                "en": urljoin(config.site_url, pages[en].url),
                "ru": urljoin(config.site_url, file.url),
            }


def on_page_context(context, page, config, nav):
    context["languages"] = TWINS.get(page.file.src_uri, {})
    return context


def on_post_page(output, page, config):
    if russian(page.file.src_uri):
        return output.replace('<html lang="en"', '<html lang="ru"', 1)
    return output

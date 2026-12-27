"""A hook of MkDocs: the <title> of the pages of the components.

The theme writes the heading of a page and the name of the site, and then the
"API reference" of one component is titled as that of another. Here the title
names the component:

    API reference - DGX for ESP32
    Справочник API - DGX-UI для ESP32
    hello - DGX-GE example for ESP32
    DGX-UI: widgets for ESP32 displays        the first page of a component

A heading that names the component or the chip is not made to say it twice.
The site's own pages keep the title of the theme.
"""

import html
import os
import re

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECTS = {}
RUSSIAN = re.compile(r"(^|/)ru/|-ru\.md$")


def on_config(config):
    with open(os.path.join(HERE, "projects.yml"), encoding="utf-8") as f:
        PROJECTS.update(yaml.safe_load(f)["projects"])


def title(path, heading, site_name):
    """The title of the page at a path of the site, or None for a page of the site itself."""
    section, _, rel = path.partition("/")
    project = PROJECTS.get(section)
    if project is None:
        return None
    ru = bool(RUSSIAN.search(rel))
    name = ru and project.get("name_ru") or project["name"]
    if rel in ("index.md", "ru/index.md"):
        return f"{name}: {project['about_ru' if ru else 'about']}"
    of = []
    # "boards" in a heading is the word, not the component
    if name.islower() or name not in heading:
        of.append(name)
    if rel.startswith("examples/") and "example" not in heading.lower():
        of.append("example")
    if not of:
        return f"{heading} - {site_name}"
    if "ESP32" not in heading:
        of.append("для ESP32" if ru else "for ESP32")
    return f"{heading} - {' '.join(of)}"


def on_page_context(context, page, config, nav):
    heading = html.unescape(re.sub(r"<[^>]+>", "", page.title or ""))
    context["head_title"] = title(page.file.src_uri, heading, config.site_name)
    return context

"""Sphinx configuration copied into the generated documentation source tree."""
project = "EUSkaRA"
author = "EUSkaRA contributors"
extensions = ["myst_parser", "sphinx.ext.mathjax", "sphinxcontrib.mermaid"]
source_suffix = {".md": "markdown"}
root_doc = "index"
exclude_patterns = ["site/**"]
html_theme = "furo"
html_title = project
html_static_path = ["_static"]
html_css_files = ["euskara.css"]
html_theme_options = {
    "light_css_variables": {"color-brand-primary": "#176b70", "color-brand-content": "#176b70"},
    "dark_css_variables": {"color-brand-primary": "#71d5c4", "color-brand-content": "#71d5c4"},
}
myst_enable_extensions = ["colon_fence", "dollarmath", "amsmath"]
myst_heading_anchors = 6
myst_fence_as_directive = ["mermaid"]
# Existing documents use GitHub-style anchors; preserve them in the web edition.
html_copy_source = False
html_show_sourcelink = False
mermaid_version = "11.12.0"
mermaid_height = "auto"

# Markdown anchors remain local HTML IDs; the builder validates all destinations.
myst_all_links_external = True

templates_path = ["_templates"]
html_sidebars = {"**": [
    "sidebar/brand.html", "sidebar/search.html", "sidebar/scroll-start.html",
    "sidebar/euskara-navigation.html", "sidebar/scroll-end.html",
]}


def setup(app):
    import json
    from pathlib import Path

    navigation = json.loads((Path(__file__).parent / "_navigation.json").read_text())

    gallery = json.loads((Path(__file__).parent / "_gallery.json").read_text())

    def page_context(app, pagename, templatename, context, doctree):
        locale = "es" if pagename.startswith("es/") else "en"
        other = pagename.removeprefix("es/") if locale == "es" else "es/" + pagename
        if other not in app.env.found_docs:
            other = "index" if locale == "es" else "es/index"
        context.update(
            euskara_locale=locale, euskara_other=other,
            euskara_home="es/index" if locale == "es" else "index",
            euskara_navigation=navigation[locale], language=locale,
        )
        if pagename == context["euskara_home"]:
            context["gallery_thumbs"] = {k: v["thumb"] for k, v in gallery["videos"].items()}
            return "landing.html"
        short = pagename.removeprefix("es/")
        if short == "gallery" or short.startswith("gallery/"):
            context.update(gallery=gallery, page=short)
            return "gallery.html"

    app.connect("html-page-context", page_context)

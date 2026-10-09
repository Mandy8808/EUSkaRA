# Documentation website

**English** · [Español](es/website.md)

[Documentation home](index.md) · [Development](development.md)

The website is built from the Markdown guides in `docs/`. Edit those guides;
there is no second copy of their content to maintain. English and Spanish pages
share one searchable site and retain their reciprocal language links. Specialized
and historical pages remain in their original language.

## Build and preview

Use Python 3.11 or newer and a separate environment for documentation; the numerical `ciencia` environment
is not required. From the repository root:

```bash
python -m venv .venv-docs
.venv-docs/bin/python -m pip install -r docs/site/requirements.txt
.venv-docs/bin/python scripts/build_docs.py
.venv-docs/bin/python -m http.server 8000 --directory build/documentation/html
```

Open `http://localhost:8000/` for English or `http://localhost:8000/es/` for Spanish.
Stop the preview server with Ctrl+C. On Windows use `.venv-docs/Scripts/python.exe`.
The builder treats Sphinx warnings as errors and checks generated local links and
section anchors. It does not execute notebooks or import the numerical package.

The generated HTML includes search, navigation, mathematical typesetting and
Mermaid diagrams. MathJax and Mermaid load from their configured CDNs, so these
features require an internet connection in the browser. The manuals are bundled
as PDF downloads; fetch `references/*.pdf` with Git LFS before building from a
fresh clone. A pointer file causes a clear build error.

## Content and source links

`scripts/build_docs.py` prepares a temporary Sphinx source tree, preserving code
examples. It adds navigation, adapts anchors and redirects links to source code,
notebooks and external catalogues to GitHub. Documentation links remain inside
the website. Download links retain the PDF files locally.

Navigation groups live in `GROUPS` in the builder. Add a new guide to the relevant
group and, when translated, to `docs/languages.json`. Other Markdown pages are
included under additional references. Run the existing documentation checks as
well as the website build after editing. Use `--revision COMMIT` to pin GitHub
source links; Read the Docs uses the revision being built automatically.

The first version uses the existing API guide, inventory and module map. Worked extension tutorials cover initial models, time integrators, gravitational
boundaries and absorbing profiles. The [API reference](reference-api.md) is generated from source signatures and
docstrings at every build, without importing the numerical package.
`scripts/generate_api_reference.py` uses the public symbol list maintained in
`scripts/audit_api_surface.py`; update source docstrings to improve a symbol page.

## Publication

The repository includes `.readthedocs.yaml` with a custom build that downloads
only the PDF LFS assets and installs documentation dependencies. The CI website
job builds the same site and saves an HTML artifact for review.

To publish, import the GitHub repository into a Read the Docs account, confirm
access to the repository and enable the desired branches/versions. This setup
requires account access; adding the configuration does not publish a site or
reserve its URL. Keep the GitHub documentation URL until the first public build
has been verified.

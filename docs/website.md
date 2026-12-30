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
.venv-docs/bin/python -m http.server 8000 --bind 127.0.0.1 --directory build/documentation/html
```

Open `http://127.0.0.1:8000/` for English or `http://127.0.0.1:8000/es/` for Spanish.
Stop the preview server with Ctrl+C. On Windows use `.venv-docs/Scripts/python.exe`.
The builder treats Sphinx warnings as errors and checks generated local links and
section anchors. It does not execute notebooks or import the numerical package.

The generated HTML includes search, navigation, mathematical typesetting and
Mermaid diagrams. MathJax and Mermaid load from their configured CDNs, so these
features require an internet connection in the browser. The manuals are bundled
as PDF downloads. The manuals and web previews are stored in regular Git. A pointer file causes a clear build error.

## Project home page

The two home pages share `docs/site/templates/landing.html` and the files in
`docs/site/landing/`. **Documentation** opens the full searchable Markdown index
at `documentation.html` in the selected language. Rebuild after changing either
the template or the guides.

The opening movie shows six interacting solitons. Drag the slider to pause and
select a simulation time. The animation starts paused if the browser requests
reduced motion. The site uses the bundled MP4 and poster. The
[rendering notes](assets/simulations/README.md#six-solitons) describe the source
fields, interpolation and optional regeneration.

## Simulation gallery

Open `gallery.html` or `es/gallery.html` in the local preview. The image opens
the player and the title opens the scientific notes. A short silent preview
starts on pointer hover unless reduced motion or data saving is enabled.
Filtering by topic (for example `?filter=collisions`) survives a language change.
Each video has a permanent relative path `gallery/<id>.html`. The two exports
of the Proca soliton share a card and retain separate downloads and checksums.

The catalogue in `docs/site/gallery.json` links the nine historical movies
to their [Zenodo originals](https://doi.org/10.5281/zenodo.25803911).
Seven entries identify both a campaign and a historical notebook. The head-on
collision and the 800 × 350 export lack a confirmed match. The six-soliton
movie has its own local MP4, simulation notebook and rendering notes.
The builder reads [campaign parameters](../runs/catalog.csv) and the two
[archive](../runs/archives.json) [manifests](../notebooks/legacy-archive.json).
It does not need the large archives. Time in simulation units is separate
from playback duration. Polarization appears only when specified.

### Replotting historical data

Seven videos use new renderings from the [archived data](https://doi.org/10.5281/zenodo.25796655).
The [historical players](archive.md#videos) preserve all nine original views.
Each new frame uses one saved XY plane and its matching X line. The dashed line marks
the actual positive central grid coordinate. Time is reconstructed from the saved
index and the classic uniform sampling interval. A fixed logarithmic scale spans six
decades below the maximum density over all frames of that movie. The linear and
circular Proca views show the central region within ±12 simulation units.
Only vector configurations have [polarization arrows](visualization.md#optional-polarization).

To regenerate a view from a verified campaign, install EUSkaRA, Matplotlib and FFmpeg
with libx264 and WebP support. Run from the repository root.

```bash
python scripts/fetch_data.py --campaign halo_0
python -m docs.site.render_gallery halo-boson
```

Omit the ID to rebuild all seven after restoring their campaigns. The renderer
checks the input hashes, calendars, profiles and, for vector fields, the density
calculated from the complex field. The new views and thumbnails in `docs/site/replots/`
are adaptations of the archived data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Credit G. Diaz-Andrade, A. Diez-Tejedor, J. L. Medina-Garcia and A. A. Roque.
The video DOI identifies the original movies. The renderings introduce new axes,
colour scales and playback speeds without changing the numerical evolution.

### Adding a published collection

1. Place an H.264 preview and WebP poster with the same base name in
   `docs/site/gallery/`. Add a `videos` entry with a stable `id`, `asset`
   (`gallery/<id>` without extension), `duration` (`m:ss`), `tags`, and
   `title`, `summary` and `notes` in `en` and `es`. Put the field first in
   `tags`. Supply the HTTPS download of the original in `original` and
   a repository-relative `notebook` if available. Reserve `legacy` for the
   historical record. The default layout preserves the whole image.
2. In `papers` add `id`, `title`, `doi` or `arxiv`, `video_doi` for the video
   collection and, where available, `data_doi` and `code_doi`. Use bare
   identifiers. Each `figures` entry has a `label` and a `videos` list of
   video IDs. A label such as `4a` gives `gallery/papers/<id>.html#figure-4a`.
   For a label with spaces, supply a short unique `id` for its anchor.
3. Rebuild and check both languages. The gallery lists only populated
   categories and hides the publication section until the first entry.
   Adding metadata neither uploads files nor registers DOIs.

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
`scripts/audit_api_surface.py` and its own curated advanced selection; update
source docstrings to improve a symbol page.

## Publication

The GitHub Pages site uses the project path `/EUSkaRA/`.
The [Zenodo community](https://zenodo.org/communities/euskara/) hosts the historical records.

- [English](https://mandy8808.github.io/EUSkaRA/)
- [Español](https://mandy8808.github.io/EUSkaRA/es/)

In repository **Settings → Pages**, choose **GitHub Actions** as the source.
After Pages is available, set the repository Actions variable
`EUSKARA_PAGES_ENABLED` to `true` in **Settings → Secrets and variables → Actions → Variables**.
Until then, upload/deployment are skipped and CI still builds a downloadable HTML
artifact. With the variable enabled, the deployment job publishes on pushes to
`main` or manual CI runs on `main`. Pull requests build
an HTML artifact for review and do not publish. Only the deployment job receives
Pages write permission; repository contents remain read-only for the workflow.
Links and assets are relative, so the site works under the `/EUSkaRA/` project path.

The repository also includes `.readthedocs.yaml` as an optional alternative.
It installs the documentation dependencies and builds the same catalogue and gallery.
Using Read the Docs requires importing the repository into a Read the Docs
account and enabling the desired branches/versions there.

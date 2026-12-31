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
the player and the title opens the scientific notes. Local videos offer a short silent
preview on hover unless reduced motion or data saving is enabled.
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

Under **By publication**, open *Beyond the ground state* to browse Figures 3–12.
Use `?filter=publication` to see 14 cards for 17 files. For each case in
Figure 12 choose the full evolution or the two-panel view of the late-time
remnant in 3D. Share this section with `gallery/papers/proca-stars.html#figure-12`.

The WebP posters are downscaled frames from the [original videos](https://doi.org/10.5281/zenodo.25808881)
by G. Diaz-Andrade, A. Diez-Tejedor, J. L. Medina-Garcia, A. A. Roque and O. Sarbach
(CC BY 4.0). Playback requests the MP4 from Zenodo. Posters, notes and citations
work offline. Use **Copy video BibTeX** for the collection and **Copy link** to
share a video page. The software citation is in the footer.

[Add a paper’s videos](gallery-publications.md) for a worked example from the Zenodo record to the live website.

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

Follow the [pull request workflow](development.md#pull-requests) for every
site update, including [a new paper](gallery-publications.md). Collaborators
need one independent approval. The owner (`Mandy8808`) can waive that review
when merging a PR. Everyone needs an up-to-date branch and a successful
`ci-gate`. After merging, check the **new run on main** in
[GitHub Actions](https://github.com/Mandy8808/EUSkaRA/actions). The site
changes only after `ci-gate` and `deploy-documentation` both succeed.

In repository **Settings → Pages**, choose **GitHub Actions** as the source.
After Pages is available, set the repository Actions variable
`EUSKARA_PAGES_ENABLED` to `true` in **Settings → Secrets and variables → Actions → Variables**.
CI builds a downloadable HTML preview even when Pages is disabled. Pull requests
produce a preview for review. Only a push to `main` or a manual CI run on
`main` can publish it.

The `ci-gate` check waits for every Python version, both minimum-dependency
configurations, the notebooks, the package builds and the documentation.
If any job fails, is cancelled or is skipped, Pages keeps the previous site.
After fixing the problem, rerun the failed jobs or push the fix through a pull
request. Keep `ci-gate` required on `main` and add new validation jobs to its
`needs` list in the [CI workflow](../.github/workflows/ci.yml).
Only the deployment job has Pages write permission. The workflow has read-only
access to repository contents.
Links and assets are relative, so the site works under the `/EUSkaRA/` project path.

The repository also includes `.readthedocs.yaml` as an optional alternative.
It installs the documentation dependencies and builds the same catalogue and gallery.
Using Read the Docs requires importing the repository into a Read the Docs
account and enabling the desired branches/versions there.

# Scripts

## Selective downloads and offline restoration

Use `python scripts/fetch_data.py --help` in a Git checkout. Groups can be
combined, for example `python scripts/fetch_data.py tests archive notebooks`.
Use `python scripts/fetch_data.py workflow` for the
[complete Proca example](../notebooks/workflows/00_complete_scientific_workflow.ipynb) alone.
Add `--campaign DIRECTORY` only for a named [historical run](../runs/README.md).
Run `python scripts/fetch_data.py archive` to restore the twelve legacy notebooks.
The campaign and archive commands use only the standard library, including
when invoked from a source ZIP. Both accept `--from-dir DIRECTORY` for offline use.
Grouped checks of bundled files use the Git index. The [archive guide](../docs/archive.md)
covers the local ZIP and Zenodo backends in [campaign_archive.py](campaign_archive.py).
The local ZIP backend works from a source ZIP without a Git index.
It verifies the complete package before installing any missing files.

With `--check`, the command prints a count and the original size of pending
objects without downloading them. Exit code 0 means no pending pointer,
1 means pending data in check mode, and 2 means an error. The size estimate
includes any objects already cached locally. Verify campaign integrity with
the [checksums](../runs/README.md#checksums).

## Theory PDF build

Run `conda run -n ciencia python scripts/build_theory.py` to regenerate all three
versioned PDFs in `references/`. The builder requires `latexmk`, pdfLaTeX, PGFPlots 1.18 or later and
BibTeX; no scientific Python packages. It keeps auxiliary files in ignored
`build/theory/` and rejects unresolved references, duplicate labels and overfull
boxes. See [edition, reproducibility and visual checks](../references/README.md).

## Executable code guide

Run `conda run -n ciencia python scripts/run_code_guide.py` to execute the actual
Python examples in the three [pipeline guides](../docs/code-guide/index.md).
By default all six examples (three pipelines in each language) run. Select
`--language en` or `--language es` for one edition. Each example runs in a separate interpreter, with a noninteractive plotting
backend and a 120-second timeout. Evolution uses temporary output. The runner
requires exactly one complete Python fence per pipeline page; edits to a guide
therefore change the example being checked, without maintaining a second copy.
Use the interpreter of another installed environment to check the NumPy fallback.

## API boundaries and consumers

Run `python scripts/audit_api_surface.py` to regenerate
[`docs/api-inventory.md`](../docs/api-inventory.md). Use `--check` to compare
without writing. The script inventories locally defined functions/classes,
resolves package re-exports and records static cross-file consumers in code,
tests and notebook cells. It does not execute EUSkaRA or notebooks. Notebook
imports carry across cells; dynamic imports and name rebinding are not resolved.
Editorial classifications live in the script and follow the
[API policy](../docs/api-policy.md). Review that policy when changing a level.

## Package map

Run `python scripts/generate_package_map.py` to regenerate the navigable module
and public-symbol map. Use `--check` to verify it without writing files. Review
`docs/package-map.md` after adding or removing public modules or symbols.

## Notebook execution checks

Run `python scripts/run_notebook_smoke.py --collection all` for all automated
examples, or select `workflows` (default), `didactics`, `backgrounds` or
`angular_momentum_study`. Each notebook runs in a fresh kernel. Use
`--output-dir` to retain results. Angular momentum examples 04 and 05 share
one new simulation directory per invocation and run the full six cases.
The reduced didactic runs check execution only.

## Distribution validation

After `python -m build`, run `python scripts/check_distribution.py dist` to
verify both archives include the package and required license notices, without
bundling research data. CI also installs and tests the wheel and source archive
outside the checkout. See [release preparation](../docs/releasing.md).

## Bilingual documentation checks

Run `python scripts/check_documentation.py` to check local file/section links,
reciprocal language selectors, reachability of all maintained EN/ES page pairs,
Python/shell example parity, and matching manual equation/source-link environments.
Language coverage is recorded in `docs/languages.json`; see the
[maintenance guide](../docs/languages.md). Historical/specialized originals and
generated references are explicitly distinguished from translated guides.

- `build_docs.py`: build the bilingual Sphinx/MyST website and validate generated local links. See the [website guide](../docs/website.md).
- `generate_api_reference.py`: called by the website builder to extract the audited
  public signatures, dataclass fields and docstrings without importing EUSkaRA.
  See the [API reference](../docs/reference-api.md). Edit source docstrings to update
  the pages; keep the public symbol list in `audit_api_surface.py` current.

`run_code_guide.py` executes the three pipeline examples and four extension tutorials
in both languages; use `--section extensions` for the extension group alone.

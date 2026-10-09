# Release preparation

**English** · [Español](es/releasing.md)

Euskera currently declares version `1.2.0rc1`. Preparing a distribution does not
publish it, create a tag, or change repository visibility.

## Verification

Before tagging a release, require a successful CI run for the exact commit.
CI tests Python 3.10–3.14 without pyFFTW, checks analytic regressions with
pyFFTW, executes the automatic notebook collections, and builds distributions.
Reference profiles and notebook sources used by tests are fetched explicitly
from Git LFS. Full research studies remain manual.

For local validation:

```bash
python -m pip install ".[test,notebooks,fftw]" build twine
python -m pytest
python scripts/check_markdown_links.py
python scripts/generate_package_map.py --check
python -m build
python -m twine check --strict dist/*
python scripts/check_distribution.py dist
```

Also run the tests in an environment without pyFFTW to exercise automatic NumPy
fallback. The distribution CI job installs the wheel and then the source
archive outside the source checkout and runs analytic/gravity tests there.
This prevents an editable source installation from masking missing files.

The wheel and source archive include both the project license and the existing
PyUltraLight BSD notice. Repository integration tests, notebooks, profiles and
simulation outputs are not part of the distribution; obtain them from the
repository with Git LFS. Source archives can build the package independently.

## Release decisions still requiring maintainer input

- Complete the author list in `CITATION.cff`; placeholder names must not be
  presented as a finished software citation. The maintainer has deferred this.
- Choose whether to release the current candidate or a final version, and keep
  `pyproject.toml`, `euskera/__init__.py`, and `CITATION.cff` consistent.
- Decide the distribution channel and repository visibility. The repository
  was private when reviewed on 2026-10-05; no GitHub releases existed.
- Configure publication credentials or a trusted publisher if publishing to
  an index. CI currently creates downloadable artifacts only.

After those decisions, update the changelog, verify CI for the chosen commit,
then tag and publish the exact checked artifacts. Do not reuse a published
version number for changed files.

## Scientific scope

Passing tests establishes the checks encoded by the tests, not convergence of
arbitrary research runs. The completed six-soliton study exhibits momentum
drift. Independent Fourier diagnostics reproduce it; sampled periodic net
forces do not explain it as a net image force. Spatial/temporal convergence
and the role of aliasing remain unresolved. The isolated run has smaller drift
but combines isolated gravity with periodic kinetic FFTs.

The [validation notebook](../notebooks/gravity_boundary_study/06_numerical_validation.ipynb)
records these limitations. Absorber calibration also remains dependent on
wave incidence and resolution. Release notes must preserve these limitations.

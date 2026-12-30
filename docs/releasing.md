# Release preparation

**English** · [Español](es/releasing.md)

The planned EUSkaRA version is `2.0.0`. Preparing a distribution does not
publish it, create a tag, or change repository visibility.

## Verification

Before tagging a release, require a successful CI run for the exact commit.
Push the candidate to a `review/` branch to run CI before integration.
The Python 3.10–3.14 matrix checks the NumPy fallback. The
[notebook job](development.md) runs the complete test suite with pyFFTW,
including static checks of historical notebooks, then runs the automatic
examples. Full research studies remain manual.

For local validation:

```bash
python -m pip install ".[test,notebooks,fftw]" build twine
python scripts/check_release.py
python scripts/fetch_data.py tests archive
EUSKARA_REQUIRE_LFS=1 python -m pytest
python scripts/check_markdown_links.py
python scripts/generate_package_map.py --check
python -m build
python -m twine check --strict dist/*
python scripts/check_distribution.py dist
```

Also run the tests in an environment without pyFFTW to exercise automatic NumPy
fallback. The distribution CI job installs the wheel and then the source
archive outside the source checkout and tests backgrounds, spectral modes, evolution, diagnostics and the quickstart there.
This prevents an editable source installation from masking missing files.

The [installation guide](installation.md) describes the separate Python 3.10
lower-bound check for NumPy 1.26.1 / SciPy 1.15.0. The release identity checker
requires the project, runtime, citation and changelog to agree; archive validation
also compares their packaged versions. Keep the existing `v1.2.0rc1` tag intact.
Only create a new `v2.0.0` tag after CI succeeds for the chosen commit.

The wheel and source archive include both the project license and the existing
PyUltraLight BSD notice. Repository integration tests, notebooks, profiles and
simulation outputs are not part of the distribution; obtain them from the
repository. Restore archived notebooks from [Zenodo](archive.md) for the full suite. Source archives can build the package independently.

## Release decisions still requiring maintainer input

- Review the software credits and both license notices before publishing `2.0.0`.
- Verify the [installed example](quickstart.md) from both distribution formats.
- Decide the distribution channel and repository visibility. The repository
  was private when reviewed on 2026-10-05; no GitHub releases existed.
- Configure publication credentials or a trusted publisher if publishing to
  an index. CI currently creates downloadable artifacts only.

After those decisions, update the changelog, verify CI for the chosen commit,
then tag and publish the exact checked artifacts. Do not reuse a published
version number for changed files.

## Scientific scope

The [2026-10-10 audit](reports/repository-package-audit-2026-10-10.md) records
R1 and R2. Before release, run the [regression tests](../tests/test_radial_solvers.py) for all three methods and review the comparison across domains. Check [tail matching and profile loading](../tests/test_profile_io.py) against both installed distributions.

Passing tests establishes the checks encoded by the tests, not convergence of
arbitrary research runs. The completed six-soliton study exhibits momentum
drift. Independent Fourier diagnostics reproduce it; sampled periodic net
forces do not explain it as a net image force. Spatial/temporal convergence
and the role of aliasing remain unresolved. The isolated run has smaller drift
but combines isolated gravity with periodic kinetic FFTs.

The [validation notebook](../notebooks/gravity_boundary_study/06_numerical_validation.ipynb)
records these limitations. Absorber calibration also remains dependent on
wave incidence and resolution. Release notes must preserve these limitations.

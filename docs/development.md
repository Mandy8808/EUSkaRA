# Development and validation

**English** · [Español](es/development.md)

## Pull requests

Use a separate branch for each change to the package, notebooks, documentation
or gallery. From a clean checkout, replace the example branch name with yours.

```bash
git switch main
git pull --ff-only origin main
git switch -c docs/update-examples
```

1. Edit and test your changes. Stage the intended files with `git add`, check
   `git diff --cached`, commit and run `git push -u origin HEAD`.
2. Open a [pull request](https://github.com/Mandy8808/EUSkaRA/pulls) (PR)
   with `main` as the base. Describe the change and how you tested it.
3. Keep the branch up to date with `main`. If GitHub shows **Update branch**,
   update it and wait for `ci-gate` on the latest revision. Fix any failures
   on the same branch. The PR builds a preview and leaves the live site unchanged.
4. **Collaborators** need one approval from another contributor with write
   access. Ask for a fresh review if new commits change the diff.
   **The owner** (`Mandy8808`) may merge a PR without another approval using
   the review exception. It applies to the person merging the PR. It does
   not allow direct pushes, force pushes or skipping `ci-gate`.
5. After merging, GitHub Actions runs the checks again on `main`. Follow
   [the deployment](website.md#publication) and update your local `main` with
   `git switch main` and `git pull --ff-only origin main`.

For a new paper, follow the [gallery guide](gallery-publications.md) for the
Zenodo record, metadata, posters and preview.

## Local validation

Read the [code guide](code-guide/index.md) before changing a pipeline. Its three pipeline examples and four extension tutorials
are executed directly from Markdown, without separate copies:

```bash
python scripts/run_code_guide.py
```

Use a Python environment without pyFFTW to exercise the NumPy fallback.
These small examples verify contracts, not physical convergence. Regenerate
the package map after source changes, then check it without writing:

```bash
python scripts/generate_package_map.py
python scripts/generate_package_map.py --check
```

The package-map test only checks freshness; it does not regenerate its input.

Follow the [API boundaries](api-policy.md) when adding or changing entry points.
The inventory counts archived notebook cells. Restore the 12 legacy notebooks
before regenerating the inventory and checking its accuracy.

```bash
python scripts/fetch_data.py archive
python scripts/audit_api_surface.py
python scripts/audit_api_surface.py --check
```

The generator parses source and notebook cells without importing EUSkaRA or
executing notebooks. Its classifications describe intended usage; they do not
remove exports. Review the compatibility matrix before withdrawing an interface.

See [release preparation](releasing.md) for distribution checks and publication prerequisites.

Install the editable package with the test extra:

```bash
python -m pip install -e ".[test]"
```

Run these commands from the repository root, even in a minimal checkout.
The regular suite uses bundled inputs. Offline runs skip checks for missing
historical notebooks listed in the archive manifest or valid older LFS pointers.
Other missing or corrupt files can still fail a test. Tests never download data.

```bash
python -m pytest
python -m pytest -m scientific
python -m compileall euskara
```

The lightweight Markdown link check is:

```bash
python scripts/check_markdown_links.py
```

It verifies relative Markdown file targets and this repository’s GitHub
`blob/main` and `tree/main` targets. Mermaid `click` links must use absolute HTTPS
URLs so they work inside GitHub’s diagram viewer. Other external URLs and
anchor fragments are not validated. Documentation changes should preserve the
dictionary-based model API, link to notebooks without moving them, and avoid
committing generated simulation output. The CI workflow is documented in
[`.github/workflows/ci.yml`](../.github/workflows/ci.yml).


The Python and minimum-dependency matrices use the `tests` group from
[selective downloads](installation.md#notebook-and-reference-data). CI sets
`EUSKARA_REQUIRE_LFS=1` to fail when a required input is missing. This variable
and the `lfs_archive` marker retain their original names. Run the first two
commands for the regular matrix. Add the last two for the complete suite,
including [archived notebooks](archive.md) from Zenodo.

```bash
python scripts/fetch_data.py tests
EUSKARA_REQUIRE_LFS=1 python -m pytest -q -m "not lfs_archive"
python scripts/fetch_data.py archive
EUSKARA_REQUIRE_LFS=1 python -m pytest -q
```

The `lfs_archive` checks cover historical hashes, configuration equivalence,
probe signs and saved errors. They read archived notebooks without running the
research campaigns. The `notebooks` job runs the complete suite with pyFFTW
and executes the automatic examples.

## Expected warnings

Tests check the two intentional warning contracts explicitly, without adding
ignore filters or changing runtime behavior:

- Incremental consolidation emits a `RuntimeWarning` about deleting snapshots
  before final publication. Storage and run tests check the full message and
  count for each publication/retry; `after_success` must emit no warning.
- Halo analysis emits a `UserWarning` when the detected density peak leaves the
  fixed core aperture. Synthetic saved-stream tests check both the warning and
  a centered peak without it. A uniform field has no unique peak: `argmax`
  selects a corner, deliberately exercising the outside-core branch.

The shared [storage expectation](../tests/conftest.py) records every warning
inside each checked call and fails on missing, additional or different notices.
[Halo tests](../tests/test_absorber_halo_study.py) likewise check the complete
warning list. These assertions do not remove the data-loss risk of incremental
cleanup or validate core-mass interpretation when its peak lies outside.

To make uncaught warnings fail the suite, run:

```bash
python -m pytest -W error
```

## Scientific regression checks

`tests/test_scientific_regressions.py` compares kinetic energy and momentum
against plane-wave formulas, checks the external potential's full weight and
the self-potential's half weight, and compares the assembled linear spectrum
against the union of all three diagonal-sector spectra. Nyquist modes are
included for energy; momentum checks avoid the sign ambiguity at Nyquist.
Eigenvalues are matched without relying on their ordering. Tests use explicit
tolerances and small grids. FFT tests run on NumPy and pyFFTW when installed;
missing pyFFTW is reported as a skip, and the notebook CI job installs it.

### Gravity solver backends

From the repository root, run the full suite in the local environment with
pyFFTW installed:

```bash
python -m pytest -q
```

To target periodic/VGF solvers and their backend behavior:

```bash
python -m pytest tests/test_gravity_solvers.py -q -ra
```

In a separate environment without pyFFTW, the same file verifies the NumPy
path and automatic fallback. Activate that environment before running the command.

```bash
python -m pytest tests/test_gravity_solvers.py -q -ra
```

The six FFTW-specific cases skip only in the environment without pyFFTW.
Use `-ra` to see the reason for each skipped case. The recorded
337-test full-suite result and 19-passed/6-skipped focused result have different
scopes. See the [gravity validation record](temporal-evolution/gravity-solvers.md#validation)
for versions, coverage and the breakdown of those six cases.

VGF tests cover kernel preparation and repeated updates using the same backend,
release of temporary 4N storage, reuse of persistent 2N plans, and independent
ownership of the kernel and returned potential arrays.

### Run preparation

`tests/test_run_preparation.py` checks that invalid inputs create no output,
checks physical times and legacy counters in both storage formats, and verifies
metadata and profile copies. These are regression checks, not a substitute
for resolution studies of a physical solution.

## Executable notebook examples

The default run covers thirteen automated workflows, including the Nyquist
check in `postprocessing.ipynb`. Choose a command after installation.
The `all` collection used in CI adds three didactic examples, thirteen background
notebooks, two parity examples, four [Proca spectra](spectral-stability/index.md#quick-start) and five [angular momentum examples](../notebooks/angular_momentum_study/README.md).

```bash
python -m pip install -e ".[test,notebooks,fftw]"
python scripts/fetch_data.py notebooks
python scripts/run_notebook_smoke.py
python scripts/run_notebook_smoke.py --output-dir notebook-results
python scripts/run_notebook_smoke.py --collection spectral --output-dir spectral-results
python scripts/run_notebook_smoke.py --collection angular_momentum_study --output-dir angular-results
python scripts/run_notebook_smoke.py --collection all --output-dir all-notebook-results
```

Each notebook runs in a fresh kernel using the current Python interpreter.
The timeout is 120 seconds per cell, 300 for `spectral` and 900 seconds for angular momentum
notebooks 04 and 05. These two examples share a fresh output directory for
the six full 3D runs, even when `EUSKARA_SMOKE_TEST=1` reduces other examples.
Each notebook gets a separate temporary working/output directory. The runner
fails on cell errors and never writes execution outputs into source notebooks.
Without `--output-dir`, all generated outputs are temporary. CI runs the full
collection and retains executed notebooks and output files as artifacts.

These new self-contained examples complement the existing research notebooks;
the runner does not claim to execute the large research notebooks. The
background example illustrates initial-value profile integration, not a
converged bound-state solution. No video encoder is needed. The self-gravity
calibration requires the trusted radial profile included in the checkout. see the
[workflow catalogue](../notebooks/workflows/README.md).

## Output planning and reader regression checks

`tests/test_resource_planning.py` verifies budget rejection before model allocation,
free-disk checks, preservation of existing results, exclusive destination reservation,
and estimates against actual field payloads. `tests/test_unified_reading.py` compares
classic/selective NPZ/HDF5, physical times, diagnostics, aliases and video loading.
Four small Gaussian simulations exercise the shared analysis helper in
`notebooks/simulations/_common.py` for both formats and both output layouts.
They run independently of the archived notebook files.

## Manual absorption studies

The convergence, warning-analysis and 3D-incidence notebooks under `notebooks/workflows` are
marked with `metadata.euskara.execution = "manual"`. The notebook smoke runner
skips them by default. Use `--include-manual` only when explicitly intending to
run the full study, or open them with your EUSkaRA kernel and execute chosen
cells. Their preparation included schema and syntax checks, not execution.
See the [study guide](temporal-evolution/absorbing-boundaries.md#manual-convergence-study).

### Evolution backend verification

Activate an environment with pyFFTW installed for the full suite.

```bash
python -m pytest -q --disable-warnings
```

To exercise the complete NumPy fallback in the same dependency environment,
block the optional FFTW import before importing the package:

```bash
python - <<'PY'
import sys
sys.modules['pyfftw'] = None
import pytest
raise SystemExit(pytest.main(['-q', '--disable-warnings']))
PY
```

This simulates missing pyFFTW; it does not uninstall the package. Tests requiring
FFTW explicitly skip in this run. `tests/test_fft_backend.py` checks odd-grid
round trips, normalization, component axes and plan reuse. It also compares
saved fields and diagnostics across NumPy and FFTW for periodic/VGF gravity,
PKP, symmetric absorption and post-step absorption. Existing output tests cover
NPZ/HDF5, sparse schedules and failure-before-output behavior.

Verification on 2026-10-04 in `ciencia`: 398 passed with pyFFTW available;
373 passed and 25 FFTW-dependent cases skipped with its import blocked.
Both runs reported 29 warnings. These counts include the working tree's
existing spectral tests; the evolution-only commit excludes unrelated spectral
work. The six direct evolution comparisons passed at `rtol=atol=1e-11`.

### Static checks for evolution modules

With Ruff available, check unused imports/locals/arguments and ineffective
expressions before reviewing a refactor:

```bash
python -m ruff check euskara/evolution --select F,ARG,B018
```

NumExpr can read locals from expression strings, so apparent unused-variable
reports need manual review. PKP passes its kinetic multiplier inputs explicitly
through `local_dict`; do not remove values referenced by NumExpr expressions.

## Mathematical documentation

Keep operational recipes and API contracts in Markdown, and mathematical
explanations in the [versioned theory sources](../references/README.md).
To rebuild all three PDFs with TeX Live/MacTeX installed:

```bash
python scripts/build_theory.py
```

Review all rendered pages after changing LaTeX. The builder rejects overfull
boxes and unresolved references, but cannot judge mathematical correctness or
page composition. The coefficient bridge has independent checks:

```bash
python -m pytest tests/test_theory_conventions.py -q
```

These tests check transformations against the radial equations and radial mass;
they do not replace physical convergence studies or validate every theory sector.

[Bilingual navigation and maintenance](languages.md). Run
`python scripts/check_documentation.py` after editing either language.

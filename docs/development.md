# Development and validation

See [release preparation](releasing.md) for distribution checks and publication prerequisites.

Install the editable package with the test extra:

```bash
python -m pip install -e ".[test]"
```

Run the focused and scientific tests from the repository root:

```bash
python -m pytest
python -m pytest -m scientific
python -m compileall euskera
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
conda run -n ciencia python -m pytest -q
```

To target periodic/VGF solvers and their backend behavior:

```bash
conda run -n ciencia python -m pytest tests/test_gravity_solvers.py -q -ra
```

In a separate environment without pyFFTW, the same file verifies the NumPy
path and automatic fallback. The local `.venv` used for this check has no pyFFTW:

```bash
.venv/bin/python -m pytest tests/test_gravity_solvers.py -q -ra
```

The six FFTW-specific cases skip only in the environment without pyFFTW.
They run in `ciencia`; `-ra` lists the reason for each skipped case. The recorded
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

Install the notebook extra and run all four small workflows:

```bash
python -m pip install -e ".[test,notebooks]"
python scripts/run_notebook_smoke.py
# Retain executed notebooks and generated outputs for inspection:
python scripts/run_notebook_smoke.py --output-dir notebook-results
```

The runner executes every cell of each notebook under `notebooks/workflows/`
in a fresh kernel using the current Python interpreter, with a 120-second
per-cell timeout. `EUSKERA_SMOKE_TEST=1` reduces numerical parameters only.
Each notebook gets a separate temporary working/output directory. The runner
fails on cell errors and never writes execution outputs into source notebooks.
Without `--output-dir`, all generated outputs are temporary. CI runs the same
command and retains executed notebooks and output files as artifacts.

These new self-contained examples complement the existing research notebooks;
the runner does not claim to execute the large research notebooks. The
background example illustrates initial-value profile integration, not a
converged bound-state solution. No video encoder or external datasets are needed.

## Output planning and reader regression checks

`tests/test_resource_planning.py` verifies budget rejection before model allocation,
free-disk checks, preservation of existing results, exclusive destination reservation,
and estimates against actual field payloads. `tests/test_unified_reading.py` compares
classic/selective NPZ/HDF5, physical times, diagnostics, aliases and video loading.
It also executes the Gaussian notebook's actual configuration/analysis cells around
a tiny simulation. Those four notebook cases skip if only the Git LFS pointer is
present; the notebook CI job downloads that notebook and runs them explicitly.

## Manual absorption studies

The convergence and warning-analysis notebooks under `notebooks/workflows` are
marked with `metadata.euskera.execution = "manual"`. The notebook smoke runner
skips them by default. Use `--include-manual` only when explicitly intending to
run the full study, or open them with the `ciencia` kernel and execute chosen
cells. Their preparation included schema and syntax checks, not execution.
See the [study guide](temporal-evolution/absorbing-boundaries.md#manual-convergence-study).

### Evolution backend verification

Use the `ciencia` Python environment with pyFFTW installed for the full suite:

```bash
MPLCONFIGDIR=/private/tmp/euskera-mpl python -m pytest -q --disable-warnings
```

To exercise the complete NumPy fallback in the same dependency environment,
block the optional FFTW import before importing the package:

```bash
MPLCONFIGDIR=/private/tmp/euskera-mpl python - <<'PY'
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
python -m ruff check euskera/evolution --select F,ARG,B018
```

NumExpr can read locals from expression strings, so apparent unused-variable
reports need manual review. PKP passes its kinetic multiplier inputs explicitly
through `local_dict`; do not remove values referenced by NumExpr expressions.

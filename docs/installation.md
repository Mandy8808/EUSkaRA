# Installation

**English** · [Español](es/installation.md)

Download the wheel from the [2.0.0 release](https://github.com/Mandy8808/EUSkaRA/releases/tag/v2.0.0)
to install the package in an environment with Python 3.10 or later.
From the download directory, run

```bash
python -m pip install ./euskara-2.0.0-py3-none-any.whl
```

To include profiles, notebooks and tests, download the [complete ZIP](https://doi.org/10.5281/zenodo.25809677).
Extract the archive and run these commands from its root directory.

```bash
python -m pip install .
python -c "import euskara; print(euskara.__version__)"
```

For an editable development installation with tests:

```bash
python -m pip install -e ".[test]"
```

The runtime dependencies are declared in [`pyproject.toml`](../pyproject.toml).
The numerical lower bounds are NumPy 1.26.1 and SciPy 1.15.0. SciPy 1.15
introduced `sph_harm_y`, imported by the ell-boson model; its
[release notes](https://docs.scipy.org/doc/scipy-1.15.1/release/1.15.0-notes.html)
specify NumPy >=1.23.5. EUSkaRA requires NumPy >=1.26.1 because maintained
reference profiles include arrays pickled by NumPy 2; the required compatibility
stubs were added in [NumPy 1.26.1](https://numpy.org/doc/stable/release/1.26.1-notes.html).
Other dependencies retain unconstrained versions:
no newer API requirement has been established for them. This is not a claim
that every historical version of those libraries has been tested.

CI separately tests these exact numerical lower bounds on Python 3.10, with
and without pyFFTW, using [numerical constraints](../requirements/minimum-numerical.txt).
To reproduce that check, use a clean Python 3.10 environment:

```bash
python -m pip install ".[test]" -c requirements/minimum-numerical.txt
python -m pip check
python scripts/fetch_data.py tests
EUSKARA_REQUIRE_LFS=1 python -m pytest -q -m "not lfs_archive"
```

To repeat with pyFFTW, install `".[test,fftw]"` with the same constraints.
The constraints test numerical compatibility; they do not lock all packages
for reproducing research results. See [release preparation](releasing.md).
The local macOS lower-bound check uses conda-forge binaries: the PyPI SciPy
1.15.0 wheel failed to load a compiled module on this machine. CI uses PyPI
on Ubuntu to check that installation path separately.

NumPy FFTs are always available. Install the optional `pyFFTW` extra for FFT
acceleration:

```bash
python -m pip install ".[fftw]"
```

On Apple Silicon, some macOS pip installations of Numba and pyFFTW load two
copies of OpenMP. If thread initialization reports `OMP: Error #15`, try the
following command in a fresh process. It selects Numba's `workqueue` layer
for this invocation only. For Jupyter, set the variable before starting the
kernel. Use it for one simulation at a time. The `workqueue` layer does not
support simultaneous parallel calls from multiple Python threads. The base
NumPy installation also runs the example.

```bash
NUMBA_THREADING_LAYER=workqueue python -m euskara.quickstart runs/example-workqueue
```

FFmpeg is only needed when exporting animations. HDF5 output uses the
`h5py` dependency installed with the package.

Verify the installation with:

```bash
python -c "import euskara; print(euskara.evolve)"
```

## Notebook and reference data

Use a shallow clone to download the current revision. The
[installed example](quickstart.md) runs without Git LFS.

```bash
git clone --depth 1 https://github.com/Mandy8808/EUSkaRA.git
cd EUSkaRA
```

The GitHub ZIP and a shallow checkout include active notebooks and all six profiles. For historical
campaigns see the [verification instructions](../runs/README.md#checksums).

```bash
python -m pip install -e ".[notebooks]"
```

The `notebooks` extra installs the kernel and execution tools. Select that
environment in VS Code or install JupyterLab with `python -m pip install jupyterlab`
and run `jupyter lab`.

To restore a single campaign or the historical notebooks, follow the
[archive guide](archive.md). These two downloads also work in a source ZIP.
In a Git checkout, [fetch_data.py](../scripts/fetch_data.py) can check several
groups together. The regular groups are bundled in the current revision.

| Group | Contents |
| --- | --- |
| `workflow` | [One Proca experiment](../notebooks/workflows/00_complete_scientific_workflow.ipynb) from equilibrium to remnant. No external data. |
| `soliton` | One notebook and its reference profile. |
| `profiles` | All six reference profiles. |
| `analysis` | Six notebooks for analysing saved runs. |
| `tests` | Bundled inputs for the regular test suite. |
| `archive` | 12 historical notebooks from Zenodo (184 MiB). |
| `notebooks` | Automated example collections and their profiles. |

Use `--check` to report the size of pending inputs without downloading them.
The exit code is 0 for complete inputs, 1 for pending data and 2 for an
error. The last command also fetches one named [campaign](../runs/catalog.csv).
It is independent of the tests.

```bash
python scripts/fetch_data.py tests --check
python scripts/fetch_data.py tests
python scripts/fetch_data.py analysis --campaign profile_multifrequency_0
```

No group includes videos or simulation campaigns. Fetch a campaign explicitly
with `--campaign` and its exact directory name. Use `--campaign NAME --check` to verify local SHA-256 digests before analysis.
See [development](development.md) for offline and complete test runs.

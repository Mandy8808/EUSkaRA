# Installation

**English** · [Español](es/installation.md)

EUSkaRA supports Python 3.10 or newer. Install the package from the repository
root and verify that Python can import `euskara`.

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
python -m pytest -q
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

Skip large files during checkout with this command. The
[installed example](quickstart.md) runs without Git LFS.

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/Mandy8808/EUSkaRA.git
cd EUSkaRA
```

The soliton example needs only one profile and notebook. For historical
campaigns see the [verification instructions](../runs/README.md#checksums).

```bash
git lfs install
git lfs pull --include="profiles/profiles_const_lam_0_n_0_1.npz,notebooks/simulations/scalar/soliton_lambda_0.ipynb" --exclude=""
python -m pip install -e ".[notebooks]"
```

Executed notebooks may contain large embedded videos. Fetch narrower paths when
you only need one study. Historical videos in `galleries/` and simulation data
in `runs/` are separate from the installable package.

Continue with the [quickstart](quickstart.md), or install the test extra and
read [development](development.md).

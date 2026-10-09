# Installation

**English** · [Español](es/installation.md)

Euskera supports Python 3.10 or newer. From a clone of the repository:

```bash
python -m pip install .
```

For an editable development installation with tests:

```bash
python -m pip install -e ".[test]"
```

The runtime dependencies are declared in [`pyproject.toml`](../pyproject.toml).
NumPy FFTs are always available. Install the optional `pyFFTW` extra for FFT
acceleration:

```bash
python -m pip install ".[fftw]"
```

FFmpeg is only needed when exporting animations. HDF5 output uses the
`h5py` dependency installed with the package.

Verify the installation with:

```bash
python -c "import euskera; print(euskera.evolve)"
```

## Notebook and reference data

The Python package can be installed without downloading research data. To use
repository notebooks that load reference profiles, install Git LFS and fetch
the required paths from the repository root:

```bash
git lfs install
git lfs pull --include="profiles/*,notebooks/*" --exclude=""
python -m pip install -e ".[notebooks]"
```

Executed notebooks may contain large embedded videos. Fetch narrower paths when
you only need one study. Historical videos in `galleries/` and simulation data
in `runs/` are separate from the installable package.

Continue with the [quickstart](quickstart.md), or install the test extra and
read [development](development.md).

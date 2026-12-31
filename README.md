<p align="center">
  <img src="docs/assets/euskara-logo.png" width="100%" alt="EUSkaRA — Evolution of Ultralight Self-gravitating fields using a k-space and Real-space Algorithm. A 3D density map of six interacting solitons at t = 43 appears on the left. Schematic plots of the potential and density appear on the right.">
</p>

<p align="center">
  <a href="https://doi.org/10.5281/zenodo.25809677">
    <img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25809677.svg" alt="Software DOI 10.5281/zenodo.25809677">
  </a>
  <a href="LICENSE.txt">
    <img src="https://img.shields.io/badge/license-MIT%20AND%20BSD--3--Clause-green" alt="MIT and BSD-3-Clause licenses">
  </a>
  <a href="https://www.python.org">
    <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10 or newer">
  </a>
  <a href="https://github.com/Mandy8808/EUSkaRA/actions/workflows/ci.yml">
    <img src="https://github.com/Mandy8808/EUSkaRA/actions/workflows/ci.yml/badge.svg" alt="Continuous integration">
  </a>
</p>


[Website](https://mandy8808.github.io/EUSkaRA/) · [Español](https://mandy8808.github.io/EUSkaRA/es/) · [Simulation gallery](https://mandy8808.github.io/EUSkaRA/gallery.html) · [Zenodo](https://zenodo.org/communities/euskara/)

[English documentation](docs/index.md) · [Documentación en español](docs/es/index.md)

**EUSkaRA** is a Python package for the numerical study of self-gravitating quantum fields governed by the Schrödinger–Poisson and Gross–Pitaevskii–Poisson equations.

It provides a common framework for studying stationary configurations, their linear spectral stability, and their nonlinear time evolution.

The name `EUSkaRA` stands for **E**volution of **U**ltralight **S**elf-gravitating fields using a ***k***-space **a**nd **R**eal-space **A**lgorithm, reflecting the alternation between Fourier and real space in the numerical scheme. The acronym is also a tribute to the Basque language, known as *euskara* by its speakers.

## Features

EUSkaRA provides tools to:

- construct radial stationary solutions,
- analyze their linear spectral stability,
- perform three-dimensional numerical time evolutions,
- work with different configurations and initial-data profiles,
- compute simulation diagnostics, and
- manage numerical output for large simulations.

Supported configurations and initial-data profiles include solitons, Gaussian profiles, boson stars, and Proca stars.

## Installation

EUSkaRA requires **Python 3.10 or newer**. The Python import name is `euskara`.

Download the wheel from the [2.0.0 release](https://github.com/Mandy8808/EUSkaRA/releases/tag/v2.0.0) and run
`python -m pip install ./euskara-2.0.0-py3-none-any.whl` in the download directory.
For the notebooks, profiles and tests, extract the [complete source ZIP](https://doi.org/10.5281/zenodo.25809677)
or clone the corresponding tag. If upgrading from 1.x, read the [migration guide](docs/migration.md).

To start from the tag, run the following commands in a new environment.

```bash
git clone --depth 1 --branch v2.0.0 https://github.com/Mandy8808/EUSkaRA.git
cd EUSkaRA
python -m pip install .
python -m euskara.quickstart runs/example
```

The [quickstart](docs/quickstart.md) saves `runs/example/density.png` using an
analytic initial field. See [selective downloads](docs/installation.md#notebook-and-reference-data)
for historical outputs. The GitHub source ZIP includes the six initial profiles,
the active notebooks and the [simulation gallery](docs/archive.md).
The [Zenodo community](https://zenodo.org/communities/euskara/) collects
the [ten campaigns](https://doi.org/10.5281/zenodo.25796655), [nine original videos](https://doi.org/10.5281/zenodo.25803911)
and [93 notebook snapshots](https://doi.org/10.5281/zenodo.25804041) from revision `4edda47`.
Use the DOI of the material you reuse. These records are separate from the software.
The quickstart and regular tests run offline with the bundled inputs.

For Figures 3–12 of *Beyond the ground state: Formation and stability of
nonrelativistic Proca stars*, see the [17 supplementary videos](https://doi.org/10.5281/zenodo.25808881)
by G. Diaz-Andrade, A. Diez-Tejedor, J. L. Medina-Garcia, A. A. Roque and O. Sarbach.
The [gallery guide](docs/website.md#simulation-gallery) explains the two views of Figure 12.

To follow one star through all three solvers, open the
[complete scientific workflow](notebooks/workflows/00_complete_scientific_workflow.ipynb).
It computes its own profile, compares a linear mode with the density FFT and
measures the core and halo. Section 9 of the [manuals](references/README.md)
walks through the results.

```bash
python -m pip install -e ".[notebooks]"
```

From a Git checkout, reproduce the regular [development checks](docs/development.md) with the following commands.

```bash
python -m pip install -e ".[test]"
python scripts/fetch_data.py tests
EUSKARA_REQUIRE_LFS=1 python -m pytest -m "not lfs_archive"
```

For historical checks, run `python scripts/fetch_data.py archive` once (184 MiB),
then `EUSKARA_REQUIRE_LFS=1 python -m pytest`. Tests never start a download.

[`pyFFTW`](https://github.com/pyfftw/pyfftw) is optional (`python -m pip install pyfftw`); NumPy FFTs are the
fallback. See [installation](docs/installation.md) for details.

For evolution, [gravitational potential solvers](docs/temporal-evolution/gravity-solvers.md)
include periodic gravity and isolated VGF gravity. Automatic FFT backend selection
applies to VGF kernel preparation and subsequent updates; the guide includes
module flow diagrams and explains plan reuse.


## Scientific components

EUSkaRA covers four scientific workflows.

| Area | Description | Documentation |
|---|---|---|
| **Stationary solutions** | Construction of radial equilibrium configurations | [Guide](docs/stationary-solutions/index.md) |
| **Spectral stability** | Linear perturbations, [mode components and eigenvectors](docs/spectral-stability/index.md#mode-components-and-eigenvectors) | [Guide](docs/spectral-stability/index.md) |
| **Temporal evolution** | Nonlinear numerical simulations, diagnostics, and output | [Guide](docs/temporal-evolution/index.md) |
| **Postprocessing** | Radial profiles, enclosed particle numbers, frequencies and comparisons with equilibrium solutions | [Guide](docs/analysis.md#postprocessing) |

[Create scientific videos](docs/visualization.md#scientific-videos) from saved
planes and volumes. The [camera transition example](notebooks/workflows/03_video_cinematic_transition.ipynb)
starts with a scalar density slice and rotates around the final 3D state.
Polarization arrows are optional for vector fields.

The [remnant guide](docs/analysis.md#remnant-characterization) explains core
and halo particle budgets, time-window diagnostics and equilibrium comparisons.
[Validate the four core definitions](notebooks/workflows/core_stability.ipynb)
on a short evolution and check the relaxation estimator with known signals.
Try the [self-contained example](notebooks/workflows/remnant_characterization.ipynb)
or [analyse an existing run](notebooks/analysis/06_remnant_characterization.ipynb).

The [postprocessing workflow](notebooks/workflows/postprocessing.ipynb)
shows how to analyse one saved run at several radii and check component
profiles with a two-field example. For your own data, start with the
[radial notebook](notebooks/analysis/02_radial_profiles.ipynb).

Each area connects practical notebooks with the underlying theory, numerical methods, and source routines.

Use the [radial solver guide](docs/workflows/background-fitting.md) to construct
backgrounds by shooting, Newton fitting or collocation. The
[comparison notebook](notebooks/backgrounds/04_solver_comparison.ipynb) checks
the same two-component branch at several outer radii.
The [tail matching example](notebooks/backgrounds/05_asymptotic_matching.ipynb) follows a signed profile
through asymptotic extension, numeric export and initialization on a 3D grid.

The [radial initialization example](notebooks/backgrounds/08_radial_initialization.ipynb)
checks the initial particle number on a fixed grid. EUSkaRA uses linear interpolation
by default. Choose `left` to reproduce earlier sampling with the original tables.
See [profile coverage and truncation](docs/simulations.md#sampling-radial-amplitudes).

For a free scalar multiplet, start with the [ℓ-boson solver](docs/workflows/background-fitting.md#ell-boson-backgrounds).
The [background example](notebooks/backgrounds/06_ell_boson_backgrounds.ipynb)
compares three normalizations. The [3D example](notebooks/backgrounds/07_ell_boson_3d.ipynb)
checks the tail at ℓ = 6 and evolves all five components at ℓ = 2.

For [linear, circular and radial Proca stars](docs/spectral-stability/index.md#proca-background),
pass a converged solution or a saved profile to `ProcaBackground`.
The [circular notebook](notebooks/spectral/proca_circular.ipynb) compares a direct call
with the individual operators and shows how spin changes the spectrum at fixed equilibrium.

For multifrequency Proca stars, [pass a radial solution directly to the spectral solver](docs/spectral-stability/index.md#multifrequency-background).
The [fixed-mass notebook](notebooks/backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb)
checks the bound modes of the unoccupied component and growth in the occupied sector.

For linear perturbations, [select parity and extract eigenvectors by orbital channel](notebooks/spectral/01_ell_boson_parity.ipynb).
The [validation notebook](notebooks/spectral/02_ell_boson_validation.ipynb) reproduces the even spectra in
[arXiv:2310.18405](https://arxiv.org/abs/2310.18405) and checks odd frequencies by finite differences.

## Documentation

The complete documentation starts at the [documentation home](docs/index.md).

The mathematical manual is available in [English](references/EUSkaRA_manual_en.pdf)
and [Spanish](references/EUSkaRA_manual.pdf). Section 8 covers saved simulation
outputs, core and halo measurements, spectra and remnant identification.
See the [LaTeX sources and PDF build instructions](references/README.md)
and the practical [code and extension guide](docs/code-guide/index.md).

Additional guides include:

- [Package structure](docs/package-structure.md) — organization of the Python modules and links to their implementations.
- [Migration notes](docs/migration.md) — differences between the old and current APIs.
- [Selective output](docs/selective-output.md) — retaining planes and lines throughout an evolution while storing full three-dimensional volumes only during a selected final time window.
- [Output planning](docs/output-planning.md) — estimating disk and memory requirements before running a simulation.

## Simulation data

The [campaign catalogue](runs/README.md) records ten historical datasets.
[New simulation cases](docs/simulations.md#campaign-labels) can record node counts
and grid variants for [selection by physical parameters](docs/analysis.md#campaign-inventory).

## Validation

EUSkaRA includes numerical validation and regression tests for its scientific components.
See the validation documentation for details.

## Scientific background

The numerical evolution component of EUSkaRA originated from and extends ideas implemented in [PyUltraLight](https://github.com/auckland-cosmo/PyUltraLight), a pseudo-spectral solver for ultralight dark-matter dynamics. EUSkaRA extends this framework with additional physical configurations, self-interactions, stationary-solution tools, spectral-stability analysis, diagnostics, and more flexible simulation-output management.

Scientific background and references are collected in [`references/`](references/).

## Citation

Cite the version used for your calculations and the relevant scientific papers.

> G. Diaz-Andrade, A. Diez-Tejedor, J. L. Medina-Garcia and A. A. Roque (2026).
> *EUSkaRA: Evolution of Ultralight Self-gravitating fields using a k-space and Real-space Algorithm*
> (2.0.0) [Software]. Zenodo. [10.5281/zenodo.25809677](https://doi.org/10.5281/zenodo.25809677)

See [CITATION.cff](CITATION.cff) for machine-readable metadata. Cite historical
data, movies and notebooks separately when reusing them.

## Acknowledgements

Parts of the numerical evolution framework build on ideas and code developed for [PyUltraLight](https://github.com/auckland-cosmo/PyUltraLight). We thank the PyUltraLight authors and contributors for making their implementation publicly available.

See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for licensing and attribution details.

## License

Original EUSkaRA code is covered by the [MIT License](LICENSE.txt).
Portions derived from PyUltraLight retain the [BSD 3-Clause License](THIRD_PARTY_NOTICES.md).
Both notices ship with the distribution (`MIT AND BSD-3-Clause`).
The [historical videos](https://doi.org/10.5281/zenodo.25803911),
the [Proca videos and their downscaled stills](https://doi.org/10.5281/zenodo.25808881) and
[renderings derived from archived data](docs/website.md) retain
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Contact

For questions about the code or its scientific applications:

- alberto.diez(at)fisica.ugto.mx
- arestrada(at)fisica.uaz.edu.mx
- arestrada(at)fisica.ugto.mx

See the [website guide](docs/website.md) or follow the steps to [add a paper’s videos](docs/gallery-publications.md) ([español](docs/es/gallery-publications.md)).

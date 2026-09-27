<p align="center">
  <img src="galleries/encabezado.png" width="760" alt="Euskera">
</p>

<p align="center">
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/license-GNU%20GPL-green" alt="GNU GPL license"></a>
  <a href="https://www.python.org"><img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10 or newer"></a>
  <a href="https://github.com/Mandy8808/Euskera/actions/workflows/ci.yml"><img src="https://github.com/Mandy8808/Euskera/actions/workflows/ci.yml/badge.svg" alt="Continuous integration"></a>
</p>

# Euskera

**Euskera** is a Python package for studying self-gravitating quantum fields described by the Schrödinger–Poisson and Gross–Pitaevskii–Poisson equations.

It provides tools to:

- construct radial stationary solutions,
- analyze their spectral linear stability,
- perform numerical time evolutions, and
- work with different configurations and initial-data profiles, including solitons, Gaussian profiles, boson stars, and Proca stars.


## Install

Euskera requires Python 3.10 or newer:

```bash
python -m pip install .
# development and tests
python -m pip install -e ".[test]"
```

`pyFFTW` is optional (`python -m pip install ".[fftw]"`); NumPy FFTs are the
fallback. See [installation](docs/installation.md) for details.

## Quickstart

```python
import euskera

model_parameters = {
    "gaussian_function": [{
        "positions_gaussiana": [0.0, 0.0, 0.0],
        "amplitude": 1.0,
        "sigma": [1.0, 1.0, 1.0],
    }]
}

euskera.evolve(
    model_parameters,
    simulation_parameters_update={"gridlength": 4.0, "resol": 32, "tmax": 0.1},
    salva_data_update={"address": "runs/quickstart", "save_number": 2},
)
```

`model_parameters` intentionally remains a dictionary-based API in this
version. Typed configuration is currently limited to `EvolutionConfig`,
`OutputConfig` and `DiagnosticsConfig`; it does not replace model
configuration. See the [quickstart](docs/quickstart.md) and
[migration notes](docs/migration.md).

## Documentation

Explore the documentation by scientific area:

- [Stationary solutions](docs/stationary-solutions/index.md): radial profiles, theory and numerical construction.
- [Spectral stability](docs/spectral-stability/index.md): perturbation operators and eigenvalue analysis.
- [Temporal evolution](docs/temporal-evolution/index.md): simulations, diagnostics and output.
- [Package structure](docs/package-structure.md): module diagram and links to implementations.

Each area connects practical notebooks with theory, methods and source routines.
The [documentation home](docs/index.md) provides installation and shared resources.

## Project

The project is distributed under the [MIT license](LICENSE.txt). Scientific
background and references are in [`references/`](references/).

See the [selective output guide](docs/selective-output.md) to retain planes and lines throughout evolution while saving volumes only in a final window.

## Simulation data

Reference datasets are in [`runs/`](runs/README.md). Research notebooks save new
experiments in `runs/local/`, and small workflows use `runs/workflows/`.
Generated outputs are ignored by Git; the original reference files are preserved.

See [output planning](docs/output-planning.md) to preview disk/RAM needs, configure
the default 2 GiB output budget and read classic or selective simulation results.

## Citation and contact

The project is distributed under the GNU GPL license; see
[`LICENSE.txt`](LICENSE.txt).

If Euskera contributes to a project that leads to a publication, please
acknowledge the authors and cite the associated scientific work.

Contact:

- alberto.diez(at)fisica.ugto.mx
- arestrada(at)fisica.uaz.edu.mx
- arestrada(at)fisica.ugto.mx
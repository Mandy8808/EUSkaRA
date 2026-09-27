# Euskera

Euskera is a Python package for numerical evolution of self-gravitating
quantum fields (Schrödinger–Poisson and Gross–Pitaevskii–Poisson), including
soliton, Gaussian, boson-star and Proca-star models.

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

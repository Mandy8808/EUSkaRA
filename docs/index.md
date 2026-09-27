# Euskera documentation

Start with the [repository README](../README.md) for installation and the
shortest possible example. This index groups the longer guides by task.

## Getting started

- [Installation](installation.md): dependencies, optional acceleration and
  development setup.
- [Quickstart](quickstart.md): the smallest dictionary-based simulation and
  how to choose an example notebook.
- [Migration](migration.md): compatibility guidance and the deliberately
  limited typed configuration API.

## Understanding the package

- [Package map](package-map.md): navigable modules and public symbols.
- [Background overview](backgrounds.md): physical context and background
  module overview.
- [Architecture](architecture.md): package boundaries and simulation data
  flow.
- [API guide](api.md): public functions, models, grids and diagnostics.
- [Output planning](output-planning.md): resource budgets, result protection and common readers.
- [Simulations](simulations.md): reproducible run configuration and output.
- [Visualisation](visualization.md): inspecting saved data and exporting
  figures or videos.
- [Practical workflows](workflows.md): notebook-oriented usage.

## Theory and methods

- [Background solutions](theory/background-solutions.md): equations and
  radial background families from arXiv:2412.06901.
- [Spectral method](theory/spectral-method.md): Chebyshev discretisation and
  stability analysis from arXiv:2512.04376.
- [Spectral stability notebook](../notebooks/spectral/proca.ipynb):
  executable linear-polarization Proca background spectrum example.
- [Spectral stability notebook (radial)](../notebooks/spectral/proca_radial.ipynb):
  same workflow for a radial-polarization background.
- [Spectral stability notebook (multifrequency)](../notebooks/spectral/proca_multifrequency.ipynb):
  same workflow for a multifrequency-polarization background (three Cartesian components).
- [Boundary-value method](methods/boundary-value-method.md): numerical
  parameter correction from arXiv:2208.13221.

## Workflows

- [Background shooting](workflows/background-shooting.md): node and frequency
  selection for radial solutions.
- [Background fitting](workflows/background-fitting.md): independent
  boundary-condition parameter correction.
- [Dynamical simulation](workflows/simulation.md): three-dimensional time
  evolution and diagnostics.

## Contributing

- [Development](development.md): tests, link checking and contribution
  conventions.
- [Repository review](reports/repository-review.md): cleanup, notebook inventory and prioritized improvements (September 2026).

## Repository resources

- [Examples and notebooks](../notebooks/)
- [Profiles](../profiles/)
- [Representative simulation data](../runs/)
- [Scientific references](../references/)

- [Executable workflow notebooks](../notebooks/workflows/README.md)

## Angular and temporal averages

See [angular and temporal density averages](radial-averages.md) for
`angular_average`, `temporal_average`, their numerical implementation, and
examples using full density volumes and physical output times.

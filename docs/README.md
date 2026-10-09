# Documentation overview

**English** · [Español](es/README.md)

Start at the [documentation home](index.md). The main sections are:

- [Stationary solutions](stationary-solutions/index.md).
- [Spectral stability](spectral-stability/index.md).
- [Temporal evolution](temporal-evolution/index.md).
- [Package structure](package-structure.md).
- [Code guide: pipelines, contracts and extensions](code-guide/index.md).

The temporal-evolution section includes [absorbing boundaries](temporal-evolution/absorbing-boundaries.md),
with the step sequence, profiles and saved mass balance.

Each scientific section connects quick usage and notebooks with theory, numerical
methods, implementation and validation. The package structure page provides a
module diagram and links to the generated symbol reference.

The initial-model API remains dictionary-based; typed configuration covers
`EvolutionConfig`, `OutputConfig` and `DiagnosticsConfig`. See the [API guide](api.md).
For documentation checks, see [development](development.md).

The [completed 3D absorber report](reports/absorber-3d-report.md) connects measured
results with a recommended simulation workflow. It includes English and
[Spanish](reports/absorber-3d-report-es.md) editions. PDF and LaTeX exports are local artifacts, not repository downloads.

The [saved-simulation analysis guide](analysis.md) connects inspection, radial
profiles, frequencies, multi-run comparison and visualization notebooks.

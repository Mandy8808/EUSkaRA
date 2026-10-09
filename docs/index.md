# Euskera documentation

**English** · [Español](es/index.md)

Euskera connects stationary backgrounds, their linear perturbations and their
three-dimensional time evolution. Choose the scientific task you want to explore;
each area links practical examples, theory, numerical methods and implementation.

| Area | Start here |
| --- | --- |
| [Stationary solutions](stationary-solutions/index.md) | Construct radial profiles and calculate their physical quantities. |
| [Spectral stability](spectral-stability/index.md) | Build perturbation operators and inspect eigenvalues and modes. |
| [Temporal evolution](temporal-evolution/index.md) | Prepare initial fields, evolve them and analyse saved results. |
| [Package structure](package-structure.md) | Navigate modules, data flow and source implementations. |

## Introduction

The [code guide](code-guide/index.md) traces all three pipelines, their array
contracts and extension points, with small executable examples.
The [mathematical manual](../references/Euskera_manual_en.pdf) explains equations
and conventions in English and Spanish. See [normalizations and verification](theory/conventions.md)
and [theory sources and build instructions](../references/README.md).

Start with [installation](installation.md) and the [quickstart](quickstart.md).
The [API guide](api.md) explains configuration conventions: initial models use
dictionaries, while evolution, output and diagnostics also offer typed configurations.
See [migration](migration.md) for compatibility details. Physical conventions are
explained in the theory pages linked from each scientific area.


The [audit closure and remaining work](api-policy.md#audit-closure-and-remaining-work)
separate completed cleanup from retained compatibility and research/release decisions.

## Examples and development

- [Notebook catalogue](../notebooks/README.md) and [small executable workflows](../notebooks/workflows/README.md).
- [Development and validation](development.md).
- [API boundaries and compatibility policy](api-policy.md), with the
  [definition and consumer inventory](api-inventory.md).
- [Generated module and symbol reference](package-map.md).
- [Reference profiles](../profiles/README.md) and [simulation datasets](../runs/README.md).
- [Release preparation](releasing.md).
- [Historical reviews and experiment reports](reports/README.md).

The [saved-simulation analysis guide](analysis.md) connects inspection, radial
profiles, frequencies, multi-run comparison and visualization notebooks.

[Documentation overview](README.md) · [Language coverage and maintenance](languages.md).

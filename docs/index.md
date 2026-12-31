# EUSkaRA documentation

**English** · [Español](es/index.md)

EUSkaRA connects stationary backgrounds, their linear perturbations and their
three-dimensional time evolution.

The name `EUSkaRA` stands for **E**volution of **U**ltralight **S**elf-gravitating
fields using a ***k***-space **a**nd **R**eal-space **A**lgorithm. The evolution
scheme applies the kinetic step in Fourier space and the potential step in
real space. The acronym is also a tribute to the Basque language, known as
*euskara* by its speakers.

[EUSkaRA 2.0.0](https://github.com/Mandy8808/EUSkaRA/releases/tag/v2.0.0) · [Cite the software · 10.5281/zenodo.25809677](https://doi.org/10.5281/zenodo.25809677)

<div class="landing-visual">

![Historical montage of EUSkaRA visualizations](../galleries/encabezado.png)

*Fields, potentials and profiles: a visual sample from the historical gallery.*

</div>

<div class="landing-actions">

[First simulation](quickstart.md) · [Data and videos](archive.md) · [Understand the code](code-guide/index.md) · [Extend EUSkaRA](code-guide/extensions.md)

</div>

| Area | Start here |
| --- | --- |
| [Stationary solutions](stationary-solutions/index.md) | Construct radial profiles and calculate their physical quantities. |
| [Spectral stability](spectral-stability/index.md) | Build perturbation operators and inspect eigenvalues and modes. |
| [Temporal evolution](temporal-evolution/index.md) | Prepare initial fields, evolve them and analyse saved results. |
| [Postprocessing](analysis.md#postprocessing) | Measure profiles, radii and frequencies from saved outputs. |
| [Package structure](package-structure.md) | Navigate modules, data flow and source implementations. |

## Simulation gallery

Frames from videos preserved in the repository. These are historical examples;
they do not certify reproducibility with current parameters.

<div class="simulation-grid">

<div class="simulation-card">

![Frontal collision](assets/simulations/collision.webp)

**Frontal collision**

An encounter of Proca and soliton configurations.

[Play video](archive.md#front-coll-proca-solit)

</div>

<div class="simulation-card">

![Scalar halo](assets/simulations/halo.webp)

**Scalar halo**

Spatial structure during halo evolution.

[Play video](archive.md#halo-boson)

</div>

<div class="simulation-card">

![Circular Proca](assets/simulations/proca.webp)

**Circular Proca**

A configuration with circular polarization.

[Play video](archive.md#proca-circularp-0)

</div>

</div>

## Introduction

The [code guide](code-guide/index.md) traces all three pipelines, their array
contracts and extension points, with small executable examples.
The [mathematical manual](../references/EUSkaRA_manual_en.pdf) explains equations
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

[Website preview and publication](website.md) · [Add a paper’s videos](gallery-publications.md).

- [API reference from source](reference-api.md)

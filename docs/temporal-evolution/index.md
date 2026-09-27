[Documentation home](../index.md) · [Package structure](../package-structure.md)

# Temporal evolution

Prepare a three-dimensional initial field, evolve it and inspect physical
diagnostics and saved outputs.

## Quick start

Follow the [minimal simulation](../quickstart.md) or run the
[Gaussian workflow notebook](../../notebooks/workflows/gaussian_simulation.ipynb).
The [visualization notebook](../../notebooks/workflows/visualize_generated_data.ipynb)
and [selective-output notebook](../../notebooks/workflows/selective_output.ipynb)
show how to inspect results and control what is saved.

## Theory and numerical methods

The [simulation workflow](../workflows/simulation.md) and
[architecture guide](../architecture.md) introduce model construction, Fourier
potential solving and split-step evolution.
`Upotential` solves the periodic Poisson problem in Fourier space, setting the
zero mode to zero. `PKP` alternates potential updates in physical space with
kinetic evolution in Fourier space. Self-interaction is included when configured.

## Implementation

```mermaid
flowchart LR
    C[Configuration] --> M[Models and grids]
    M --> P[Initial field and potential]
    P --> T[PKP time integration]
    T --> D[Diagnostics]
    T --> S[Saved fields]
    S --> V[Reading and visualization]
```

A conceptual full step is potential half-step → Fourier kinetic step → recompute
density and potential → potential half-step. The implementation combines adjacent
potential kicks and closes the pending half-step when sampling outputs.

| Routine | Role | Implementation |
| --- | --- | --- |
| `evolve` | Coordinate configuration and simulation | [Source](../../euskera/evolution/evolve.py#L35) |
| `Models` | Validate and construct initial fields | [Source](../../euskera/models/models.py#L22) |
| `RealGrid` | Spatial grid | [Source](../../euskera/core/grids.py#L17) |
| `KGrid` | Fourier grid | [Source](../../euskera/core/grids.py#L47) |
| `Upotential` | Compute potential and total density | [Source](../../euskera/evolution/potential.py#L18) |
| `PKP` | Advance fields and sample results | [Source](../../euskera/evolution/evolut_routines.py#L25) |
| `Conserv` | Dispatch requested diagnostics | [Source](../../euskera/observables/simulation_conserv_quant.py#L15) |
| `StoreSolution` | Persist simulation samples | [Source](../../euskera/io/save_data.py#L123) |

## Conserved quantities and diagnostics

`Npar` computes each component norm as
$N_a=\Delta V\sum_{ijk}|\psi_{a,ijk}|^2$, with
$\Delta V=(\mathrm{gridlength}/\mathrm{resol})^3$.
It returns both the total norm and component norms.
`Energ` sums kinetic, external-potential, self-gravitational and self-interaction
contributions and applies the cell volume. `Pi` computes momentum using Fourier
derivatives. Their implementations are in
[simulation observables](../../euskera/observables/simulation_conserv_quant.py).
`Ji` angular-momentum diagnostics are currently unimplemented and rejected.

Track changes relative to the initial value when it is nonzero; use absolute
changes for quantities initially zero. Conservation expectations depend on the
configured equations and external potential. A small drift does not by itself
establish spatial or temporal convergence.

## Outputs and visualization

- [Simulation configuration and storage](../simulations.md).
- [Output planning and common readers](../output-planning.md).
- [Selective saving](../selective-output.md).
- [Visualization](../visualization.md).
- [Angular and temporal averages](../radial-averages.md): definitions and numerical calculation.

## Validation

See [convergence tests](../../tests/test_convergence.py),
[kinetic-energy tests](../../tests/test_kinetic_energy.py) and
[scientific regressions](../../tests/test_scientific_regressions.py).
The [development guide](../development.md) explains how to run these checks and
the small executable notebooks.

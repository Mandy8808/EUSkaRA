[Documentation home](../index.md) · [Package structure](../package-structure.md)

# Spectral stability

Study linear perturbations around a stationary background by discretizing radial
operators and solving the resulting eigenvalue problem.

## Quick start

Use the [linear Proca notebook](../../notebooks/spectral/proca.ipynb),
[radial Proca notebook](../../notebooks/spectral/proca_radial.ipynb), or
[multifrequency notebook](../../notebooks/spectral/proca_multifrequency.ipynb).
Follow the setup and background construction in the chosen notebook before
assembling the spectrum; these are research examples, separate from the small
[workflow smoke tests](../development.md#executable-notebook-examples).

## Theory and numerical methods

The [spectral method guide](../theory/spectral-method.md) connects background
profiles, Chebyshev discretisation, polarization blocks and eigenvalue analysis.
For the input profiles, see [stationary solutions](../stationary-solutions/index.md).

## Implementation

```mermaid
flowchart LR
    P[Background profile functions] --> O[Radial operators]
    C[Chebyshev differentiation] --> O
    O --> B[Polarization blocks]
    B --> E[Eigenvalues and eigenvectors]
    E --> D[Residual checks and plots]
```

| Routine | Role | Implementation |
| --- | --- | --- |
| `cheb` | Chebyshev grid and differentiation | [Source](../../euskera/spectral/chebyshev.py#L7) |
| `backgroundOper` | Discretized background operators | [Source](../../euskera/spectral/operators.py#L8) |
| `linBlock` | Linear-polarization blocks | [Source](../../euskera/spectral/blocks.py#L9) |
| `radBlock` | Radial-polarization blocks | [Source](../../euskera/spectral/blocks.py#L117) |
| `multBlock` | Multifrequency blocks | [Source](../../euskera/spectral/blocks.py#L202) |
| `spectrum` | Assemble and solve the eigenproblem | [Source](../../euskera/spectral/eigensolver.py#L50) |
| `Organize` | Organize spectral results | [Source](../../euskera/spectral/analysis.py#L5) |
| `plotImag` | Plot spectral results | [Source](../../euskera/visualization/spectral_plot.py#L6) |

## Results and validation

Interpret eigenvalues using the perturbation convention of the selected problem;
a complex eigenvalue alone should not be assigned a growth rate without that
convention. Numerical residuals test the discrete eigenproblem, while changes in
resolution and radial domain test whether a mode persists under discretization.

The eigensolver contains residual diagnostics for $Mv-\mu v$. See the
[spectral numerical tests](../../tests/test_spectral_numerics.py),
[structural tests](../../tests/test_spectral_structure.py) and
[scientific regressions](../../tests/test_scientific_regressions.py).
Conserved background quantities belong to the stationary calculation; spectral
residuals are numerical diagnostics, not conserved quantities.

[Documentation home](../index.md) · [Package structure](../package-structure.md)

# Spectral stability

**English** · [Español](../es/spectral-stability/index.md)

Study linear perturbations around a stationary background by discretizing radial
operators and solving the resulting eigenvalue problem.

The [spectral code walkthrough](../code-guide/spectral.md) specifies operator
dimensions, return alignment and the conversion from matrix eigenvalues to modes.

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
| `cheb` | Chebyshev grid and differentiation | [Source](../../euskara/spectral/chebyshev.py#L7) |
| `backgroundOper` | Discretized background operators | [Source](../../euskara/spectral/operators.py#L8) |
| `linBlock` | Linear-polarization blocks | [Source](../../euskara/spectral/blocks.py#L9) |
| `radBlock` | Radial-polarization blocks | [Source](../../euskara/spectral/blocks.py#L117) |
| `multBlock` | Multifrequency blocks | [Source](../../euskara/spectral/blocks.py#L202) |
| `spectrum` | Assemble and solve the eigenproblem | [Source](../../euskara/spectral/eigensolver.py#L50) |
| `Organize` | Organize spectral results | [Source](../../euskara/spectral/analysis.py#L5) |
| `plotImag` | Plot spectral results | [Source](../../euskara/visualization/spectral_plot.py#L6) |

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

## Shared mode classification

Import `classify_modes` from `euskara.spectral`. It assumes perturbations
proportional to `exp(lambda*t)`, as reconstructed in the Proca notebooks:
`Re(lambda)` is the growth rate and `Im(lambda)` the angular frequency.
Pass the returned `Lambda` values, not the raw matrix eigenvalues `mu`;
`spectrum` already converts them with `Lambda = 1j * mu`.

```python
from euskara.spectral import classify_modes

groups = classify_modes([0.05 + 1j], [1e-12],
                        residual_tol=1e-8, near_zero_threshold=1e-2,
                        oscillation_tol=1e-8)
assert groups["growing"][0] and groups["oscillatory"][0]
```

| Flag | Criterion for a reliable mode |
| --- | --- |
| `growing` | `Re(lambda) >= near_zero_threshold` |
| `decaying` | `Re(lambda) <= -near_zero_threshold` |
| `oscillatory` | `abs(Im(lambda)) >= oscillation_tol` |
| `near_zero` | `abs(lambda) < near_zero_threshold` |

A mode is unreliable when its residual is at least `residual_tol` or either
its eigenvalue or residual is nonfinite. All other flags are false for it.
Inputs must be aligned one-dimensional arrays with nonnegative residuals and
positive finite tolerances. Empty spectra are supported.

Flags overlap: oscillation can accompany growth, decay or near-zero magnitude.
Oscillation alone does not establish stability, and near-zero magnitude does not
establish a symmetry or discretization artifact. The magnitude threshold also
sets the minimum reported growth/decay rate; rates below it remain unresolved
by that classification. Choose tolerances for the problem and verify convergence.

The three spectral notebooks import this implementation. Their plots prioritize
unreliable modes, growth/decay, near-zero magnitude, then oscillation, drawing
each point once. Their convergence summaries exclude full magnitudes below the
threshold, including small-frequency oscillations, while reporting those values
separately. All growing candidates, including oscillatory ones, enter the
resolution/domain cross-check. Saved notebook outputs were cleared after this
change; rerun the notebooks before interpreting counts and plots. Full physical
spectra have not been recomputed as part of this classification change.

Synthetic regressions and notebook consumers are covered by
[the classification tests](../../tests/test_spectral_classification.py).

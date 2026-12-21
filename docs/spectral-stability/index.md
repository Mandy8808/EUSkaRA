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
| `match_eigenvalues` | Pair eigenvalues between two runs | [Source](../../euskara/spectral/analysis.py#L9) |
| `mode_report` | Identify components and weights | [modes.py](../../euskara/spectral/modes.py) |
| `extract_mode` | Extract the eigenvector and radial pairs | [modes.py](../../euskara/spectral/modes.py) |
| `compare_mode_reports` | Compare convergence by sector and band | [modes.py](../../euskara/spectral/modes.py) |
| `Organize` | Align the spectral columns of a table | [Source](../../euskara/spectral/analysis.py#L55) |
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

The three spectral notebooks plot a sample of reliable modes per sector and
band. They draw each mode once, prioritizing growth and decay.

## Mode components and eigenvectors

`mode_report` uses the eigenvectors in `extra` and the residuals in `diagnostics`
from the same `LamJval(..., real=False, diagnostics=True)` call. Each row keeps
the original column index `mode`. Choose the polarization and angular sector
used for that solve. The column index can change when the grid, filtering or
ordering changes.

| Polarization | Components in solver order | Sectors used for comparison |
| --- | --- | --- |
| Linear | `x`, `y`, `z` | Longitudinal along the background $x$ axis, transverse in $y,z$ |
| Circular | `x`, `y`, `z` | In-plane $x,y$ and normal $z$ |
| Radial | `radial`, `poloidal`, `toroidal` | Coupled radial and poloidal coefficients form the polar sector. The toroidal sector decouples. |
| Multifrequency | `x`, `y`, `z` | Pass `occupied=("x", "y")` for the supplied two-field example. The default assumes all three fields are occupied. |

For a radial background, $J$ labels total angular momentum. Only the radial
harmonic exists at $J=0$. The full matrix still contains the other blocks,
which the report marks as auxiliary. For Cartesian expansions, $J$ labels
the orbital harmonic of each component.

The [spectral formulation](https://arxiv.org/abs/2512.04376) gives the bases
in Eqs. (27) and (32) and the column layout in Eq. (C11). Each pair stores
$rA_c,rB_c$. The weight `w_` for component $c$ is its integral of
$|rA_c|^2+|rB_c|^2$ divided by the sum over components. The trapezoidal rule
uses the nonuniform Chebyshev grid and zero endpoint values. A plus sign
joins the smallest set of components accounting for at least 99.9% of the
norm by default (`component_tol=1e-3`). The report keeps all three weights.
These are basis-dependent diagnostics. A rotation within a degenerate
eigenspace can redistribute them without changing the eigenvalue.

### Extract one column

This small synthetic example illustrates the data layout. For a computed
background, use the [radial notebook](../../notebooks/spectral/proca_radial.ipynb).
Use `polar.index[0]` to keep the solver index after filtering.

```python
import numpy as np
from euskara.spectral import LamJval, mode_report, extract_mode

functions = ([lambda r: r*np.exp(-r*r)], [lambda r: -0.3*np.ones_like(r)])
_, extra, diagnostics = LamJval(
    functions, 4.0, (0.0, 0.0), 0, "radial", Jval=[1], Nptos=12,
    real=False, diagnostics=True,
)
table = mode_report(extra, diagnostics, J=1, polarization="radial")
polar = table.loc[(table["sector"] == "polar") & ~table["unreliable"]]
i = polar.index[0]
mode = extract_mode(extra, J=1, mode=i, polarization="radial")
A_r, B_r = mode["components"]["radial"]
A_p, B_p = mode["components"]["poloidal"]
r = mode["radii"]
np.testing.assert_allclose(r * A_r, mode["vector"][:len(r)], atol=1e-14)
print(table.loc[i, ["eigenvalue", "component", "w_radial", "w_poloidal"]])
```

`mode["vector"]` is the complete complex column. `mode["components"]` contains
$(A_c,B_c)$ on the positive interior radii. The code preserves the solver phase
and normalization. In the notebooks, set `J_MODE`, `COMPONENT` and optionally
`MODE_ID` to inspect the real and imaginary parts and the reconstructed radial
coefficient from Eq. (20). The spatial perturbation also requires an angular
basis and a choice of $M$.

![A radial and poloidal mode, its two coefficients and its perturbation at t=1](figures/radial-mode-j1.png)

The plotted radial $n=1$ example uses $J=1$, $N=96$ and $R=100$. One growing
candidate has 40.02% radial and 59.98% poloidal weight. This is a linear
eigenvector calculation. The nonlinear 3D growth rate requires independent
validation.

## Matching eigenvalues across runs

Compare runs for the same background, polarization and angular sector $J$.
Sorting by magnitude can change the order of nearly equal modes.
`match_eigenvalues` pairs entries one-to-one, minimizing the sum of distances
$|\lambda_i-\lambda'_j|$ in the complex plane. Each occurrence of a repeated
eigenvalue counts separately.

In this example the mode at $2i$ moves from the last position to the first.
The indices also tell us which residual belongs to each matched mode.

```python
import numpy as np
from euskara.spectral import match_eigenvalues

previous = np.array([1j, 1.008j, 2j])
current = np.array([2j, 1.001j, 1.007j])
residuals = np.array([3e-12, 1e-12, 2e-12])
rows, cols = match_eigenvalues(previous, current, return_indices=True)
np.testing.assert_array_equal(rows, [0, 1, 2])
np.testing.assert_array_equal(cols, [1, 2, 0])
np.testing.assert_array_equal(residuals[cols], [1e-12, 2e-12, 3e-12])
```

By default the function returns two arrays of matched values in reference
order. Use finite one-dimensional inputs. With no distance cutoff, every entry
of the shorter array is matched, even if the shift is large. An empty input
gives two empty arrays.

To limit the shifts, pass `rtol` or `atol`. The omitted tolerance defaults to
zero. The real and imaginary parts must **each** satisfy
`abs(current - previous) <= atol + rtol * abs(previous)`. The assignment first
maximizes the number of admissible pairs, then minimizes their total distance.
The returned arrays omit unmatched entries.

`Organize(data, Rtol=1e-2, Atol=1e-3)` uses this rule on a copy of a DataFrame.
It preserves the first column as metadata and aligns the remaining columns to
the first complete row with finite modes. Unmatched entries, including missing
values, fill unused columns in their original order. If no reference exists,
the copy stays unchanged. Use the indices above to distinguish actual matches
from entries kept for completeness.

### Comparing mode reports

Continue the synthetic example above with the same background, angular
sector and outer radius. Only the Chebyshev degree changes. For a profile
from the repository, use the notebooks' `nptos_runs` and `r_max_runs` tables.

```python
from euskara.spectral import compare_mode_reports

_, fine_extra, fine_checks = LamJval(
    functions, 4.0, (0.0, 0.0), 0, "radial", Jval=[1], Nptos=18,
    real=False, diagnostics=True,
)
fine = mode_report(fine_extra, fine_checks, J=1, polarization="radial")
changes = compare_mode_reports(table, fine, n_modes=4, rtol=1e-4)
print(changes[["sector", "near_zero", "pairs", "max_relative", "status"]])
```

The Proca notebooks use `compare_mode_reports` for consecutive runs of
the same background and angular sector. The comparison filters unreliable
rows first and matches each sector separately. It measures absolute shifts
for the near-zero band and relative shifts for the eight lowest remaining
magnitudes per sector, using the current magnitude as denominator.
The growth check also matches candidates
within their sector. Inspect the shifts and residuals. Identifying a physical
branch at a crossing may require comparing eigenvectors or subspaces.

| Status | Interpretation |
| --- | --- |
| `within tolerance` / `above tolerance` | The largest relative change of the complete sample is at most `rtol` or exceeds it, respectively. |
| `absolute only` | Read `max_absolute` for the near-zero band. A tiny denominator can exaggerate the relative change. |
| `band changed` | The number of near-zero modes changed. Inspect the threshold crossings before comparing the remaining modes. |
| `incomplete` / `unavailable` | The sample is partial or contains no pairs. A missing change is different from zero. |

In the supplied multifrequency example, the archive sets both the amplitude
and the effective potential of $z$ to zero. With zero interactions the $J=0$
block gives $|\lambda_n|=(n\pi/R)^2$ for the finite interval. These values
depend on the outer radius. Interpreting unoccupied perturbations physically
requires specifying the reference frequency and common potential for $z$.

See the [matching tests](../../tests/test_spectral_numerics.py) and
[notebook tests](../../tests/test_spectral_classification.py).

See [ell-boson scope](../simulations.md#ell-boson-scope) for the distinction between 3D initialization and perturbation sectors.

[Documentation home](../index.md) · [Package structure](../package-structure.md)

# Spectral stability

**English** · [Español](../es/spectral-stability/index.md)

Study linear perturbations around a stationary background by discretizing radial
operators and solving the resulting eigenvalue problem.

The [spectral code walkthrough](../code-guide/spectral.md) specifies operator
dimensions, return alignment and the conversion from matrix eigenvalues to modes.

## Quick start

For a free scalar multiplet, see [both parities and their eigenvectors](#ell-boson-spectrum).
For vector fields use the [linear Proca notebook](../../notebooks/spectral/proca.ipynb),
[circular Proca notebook](../../notebooks/spectral/proca_circular.ipynb),
[radial Proca notebook](../../notebooks/spectral/proca_radial.ipynb), or
[multifrequency notebook](../../notebooks/spectral/proca_multifrequency.ipynb).
Start with a [single-frequency](#proca-background) or a [multifrequency](#multifrequency-background)
solution. All four notebooks run in the
[spectral smoke tests](../development.md#executable-notebook-examples).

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
| `ProcaBackground`, `MultifrequencyBackground` | Prepare equilibrium functions for perturbations | [One frequency](../../euskara/spectral/proca.py) and [multiple frequencies](../../euskara/spectral/multifrequency.py) |
| `backgroundOper` | Discretized background operators | [Source](../../euskara/spectral/operators.py#L8) |
| `linBlock` | Linear-polarization blocks | [Source](../../euskara/spectral/blocks.py#L9) |
| `circBlock` | Circular-polarization blocks | [Source](../../euskara/spectral/blocks.py#L56) |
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

For the discrete problem $Mv_i=\mu_i v_i$ with $\lambda_i=i\mu_i$, the report retains two errors for each column.

$$
r_i=\|Mv_i-\mu_i v_i\|_2,\qquad
\epsilon_i=\frac{r_i}{\|M\|_2\,\|v_i\|_2}.
$$

`absolute_residual` gives $r_i$ in operator units. `scaled_residual` gives the dimensionless error $\epsilon_i$. Only $\epsilon_i$ is compared with `residual_tol` ($10^{-8}$ by default). At or above the threshold, the mode is `unreliable`. Invalid eigenvectors and nonfinite values also fail the check. All other flags are false for a rejected mode.

When calling `classify_modes` directly, pass `diagnostics["scaled_residuals"]` in eigenvalue order. Empty arrays are allowed. Residuals must be nonnegative and tolerances positive and finite. Small errors establish algebraic accuracy on this grid. Check convergence in degree and radius separately.

Flags overlap: oscillation can accompany growth, decay or near-zero magnitude.
Oscillation alone does not establish stability, and near-zero magnitude does not
establish a symmetry or discretization artifact. The magnitude threshold also
sets the minimum reported growth/decay rate; rates below it remain unresolved
by that classification. Choose tolerances for the problem and verify convergence.

The four Proca notebooks plot a sample of reliable modes per sector and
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
| Multifrequency | `x`, `y`, `z` | Use `occupied=bg.occupied`. In the two-field example this gives `("x", "y")`. Omitting the argument treats all three fields as occupied. |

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
and normalization. In the linear, radial and multifrequency notebooks, set `J_MODE`, `COMPONENT` and optionally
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

At fixed background and $J$, near-zero modes are compared by absolute shift within each sector. Outside this band, `n_modes` is a minimum target per sector. The final family is included in full, with multiplicities. Families tied in magnitude at the cutoff within `family_rtol` are retained and matched separately.

- Real and imaginary-axis eigenvalues usually occur in pairs $\pm\lambda$. Complex eigenvalues can form a quartet $\{\lambda,-\lambda,\lambda^*,-\lambda^*\}$.
- `mode_report` groups $(|\Re\lambda|,|\Im\lambda|)$ in the first quadrant. The distance from the representative must be at most `family_rtol` (default $10^{-7}$) times its magnitude. `family` is the smallest column index **in this report**. `family_size` counts the columns and `family_complete` flags rejected partners or unbalanced multiplicities. Near-zero rows have `family=-1`. Use `real=False` to retain both branches.
- `compare_mode_reports` first pairs centres of equal-size families and then matches individual members in the complex plane. `max_relative` uses the current magnitude as denominator. `rtol` tests convergence between grids. Inspect eigenvectors as well near a crossing.

For even $\ell=J=3$, a pair separates the first two quartets. With degrees 120 and 150, `n_modes=8` compares ten eigenvalues and recovers the result for `n_modes=10`. Read `previous`, `current` and `pairs` for the actual counts.

| Status | Interpretation |
| --- | --- |
| `within tolerance` / `above tolerance` | The largest relative change of the complete sample is at most `rtol` or exceeds it, respectively. |
| `absolute only` | Read `max_absolute` for the near-zero band. A tiny denominator can exaggerate the relative change. |
| `band changed` | The number of near-zero modes changed. Inspect the threshold crossings before comparing the remaining modes. |
| `incomplete` / `unavailable` | The sample is partial or contains no pairs. A missing change is different from zero. |

<a id="proca-background"></a>

## From a single-field equilibrium to a Proca spectrum

After checking the branch, residuals and tail of a shooting, fitting or collocation
result, use `bg = ProcaBackground(result, "linear")` and `bg.spectrum(0, points=96)`.
You can also pass a saved profile with its gravitational potential. Choose the
polarization explicitly. A constant profile alone cannot distinguish linear from
circular polarization.

| Polarization | Solver input | Block to inspect | Background amplitude |
| --- | --- | --- | --- |
| `"linear"` | $\gamma=0$ | `linBlock` | $f$ along $x$ |
| `"circular"` | $\gamma=0$ | `circBlock` | $f$ for the full rotating vector |
| `"radial"` | $\gamma=1$ | `radBlock` | $\sigma=rf$ |

By default `couplings=(background coupling, 0)` assumes zero spin interaction.
If spin is present, pass `couplings=(lambda_n, lambda_s)`, following the
[normalization of both coefficients](../theory/spectral-method.md#proca-equilibrium).

Run this example from the repository root with the reference collection available
through Git LFS. Reserve `trusted=True` for trusted historical archives.
For a numeric single-profile export use `load_profile(path)`.

```python
from euskara.backgrounds import load_profile
from euskara.spectral import (
    ProcaBackground, LamJval, match_eigenvalues, mode_report, extract_mode,
)

profile = load_profile("profiles/profiles_const_lam_0_n_0_1.npz", index=0, trusted=True)
bg = ProcaBackground(profile, "circular")
values, extra, checks = bg.spectrum([0, 1], points=96, r_max=60.)

manual, _, _ = LamJval(
    bg.functions, 60., bg.couplings, bg.alpha, bg.polarization,
    Nptos=96, Jval=[0], real=False, diagnostics=True,
)
a, b = match_eigenvalues(dict(values)[0], dict(manual)[0])
print(len(a), max(abs(a - b)))

table = mode_report(extra, checks, J=0, polarization=bg.polarization)
selected = table.loc[~table.unreliable & ~table.near_zero & (table.sector == "in-plane")
                     & (table.eigenvalue.to_numpy().imag > 0)]
k = abs(selected.eigenvalue).idxmin()
mode = extract_mode(extra, J=0, mode=k, polarization=bg.polarization)
A_x, B_x = mode["components"]["x"]
print(k, mode["eigenvalue"])
```

The direct call computes $J=0,1$. The explicit `LamJval` call repeats $J=0$,
giving 570 matched eigenvalues for degree 96. The last lines select the
lowest positive in-plane frequency outside the near-zero band and recover
the $x$ coefficients of its eigenvector. The [circular notebook](../../notebooks/spectral/proca_circular.ipynb)
also builds the interpolants, calls `backgroundOper` and assembles `circBlock`.

The default outer radius is the profile endpoint in background units.
For a larger interval, prepare `result.to_profile(outer_radius=...)` with
[asymptotic matching](../../notebooks/backgrounds/05_asymptotic_matching.ipynb)
before constructing `bg`. Repeat at higher degree and a different radius
to check convergence.

<a id="multifrequency-background"></a>

## From a radial solution to a multifrequency spectrum

`MultifrequencyBackground(result)` accepts a validated `shooting`, `fitting` or `collocation` result directly. Use a Cartesian background with $\gamma=0$, $\lambda_s=0$ and density coupling normalized to $0,\pm1$. Check the branch, residuals and tail before interpreting a spectrum. A shooting seed that passes the node test may need further refinement.

From the repository root you can also load the numeric fixed-mass profile. The adapter converts it to background units. For $N=43.5$ and $N_y/N=0.6$, a threshold of $10^{-4}$ resolves a growth rate below $10^{-2}$.

```python
from euskara.backgrounds import load_profile
from euskara.spectral import MultifrequencyBackground, mode_report, extract_mode

profile = load_profile("profiles/multifrequency_N43p5_fraction0p6.npz")
bg = MultifrequencyBackground(profile, reference_energy=0.)
values, extra, checks = bg.spectrum([0, 1], points=96)
modes = mode_report(extra, checks, J=0, polarization="multifrequency",
                    occupied=bg.occupied, near_zero_threshold=1e-4)
z = modes.loc[(modes.sector == "unoccupied") & ~modes.unreliable]
for energy in bg.energies[:2]:
    target = 1j * abs(energy - bg.energies[2])
    k = abs(z.eigenvalue - target).idxmin()
    mode = extract_mode(extra, J=0, mode=k, polarization="multifrequency")
    A_z, B_z = mode["components"]["z"]
    print(k, mode["eigenvalue"], abs(mode["eigenvalue"] - target))
```

Rows are ordered $x,y,z$. Zero rows keep their position and missing trailing rows receive zero amplitudes. `bg.occupied` identifies the populated fields. `bg.functions` contains the two groups of callables for `LamJval`. The `spectrum` method returns the three collections from `LamJval` with `real=False` and `diagnostics=True`. `points` is the Chebyshev degree and `r_max` defaults to the profile endpoint in background units.

At $J=0$, the two bound frequencies of $z$ associated with the occupied profiles are $0.45730273$ and $0.26405784$ at the default reference. Other levels exist. Target the values predicted by the [empty-component equation](../theory/spectral-method.md#empty-component) and check the eigenvectors.

To increase the radius, use `MultifrequencyBackground(result.to_profile(outer_radius=200.))` on a converged result. The adapter rejects samples outside the mesh. The [fixed-mass example](../../notebooks/backgrounds/profile_multifrequency_N43p5_fraction0p6.ipynb) compares the original domain with [asymptotic matching](../../notebooks/backgrounds/05_asymptotic_matching.ipynb). The growing pair of $x,y$ gives

| Radius | Degree | $\Gamma$ | $\lvert\omega\rvert$ |
| --- | --- | --- | --- |
| 60 | 64, 96 | 0.00706679 | 0.20827013 |
| 120, 160, 200 | 160, 192, 224 respectively | 0.00564622 | 0.20771301 |

Agreement between degrees at fixed radius can hide a domain error. The [spectral notebook](../../notebooks/spectral/proca_multifrequency.ipynb) shows how to separate the sectors even with the historical collection.

See the [matching tests](../../tests/test_spectral_numerics.py) and
[notebook tests](../../tests/test_spectral_classification.py).

See [ell-boson scope](../simulations.md#ell-boson-scope) for the distinction between 3D initialization and perturbation sectors.

<a id="ell-boson-spectrum"></a>

## Free ℓ-boson spectra by parity

Pass the [radial solution](../workflows/background-fitting.md#ell-boson-backgrounds)
directly to `ell_boson_spectrum`. The background fixes $\ell$ and the radial
node count. Choose the perturbation's total angular momentum $J$ and one
parity per call. `ell_boson_channels(ell, J, parity)` lists orbital indices
$L$ by increasing value. When $J=0$ or $\ell=0$ the odd tuple is empty.
Skip it in a scan. Solving an empty sector raises `ValueError`.

```python
from euskara.backgrounds import solvers
from euskara import spectral as sp

b = solvers.ell_boson(2, nodes=0, normalization="ags")
even = sp.ell_boson_spectrum(b, J=2, parity="even", points=150, r_max=200.)
odd = sp.ell_boson_spectrum(b, J=2, parity="odd")
report = sp.mode_report(even)
growing = report.loc[report["growing"]]
print(growing[["eigenvalue", "absolute_residual", "scaled_residual", "w_L0", "w_L2", "w_L4"]])
if not growing.empty:
    mode = sp.extract_mode(even, mode=growing.index[0])
    A2, B2 = mode["components"][2]
    r = mode["radii"]
print(sp.mode_report(odd).head(6))
```

For $\ell=J=2$ the even channels $L=0,2,4$ mix. The growing mode has
$\Gamma\simeq0.00644373$ in AGS units. The three integrated norm weights
are approximately 24.48%, 75.22% and 0.30%. The odd channels $L=1,3$ have
first positive angular frequencies 0.05971010 and 0.06401174. Each has
a single nonzero channel. The weights describe the eigenvector in the chosen
basis and carry no particle-number interpretation.

`EllBosonSpectrum` stores all eigenvalues, sorted by magnitude, and aligned
eigenvectors and residuals. Use the original `mode` index from the report.
The raw vector stacks all $rA_L$ followed by all $rB_L$. The integer keys
in `components` select physical coefficients on the interior radii.
The overall phase is arbitrary. No $M$ degeneracy is repeated.

The three background normalizations work without conversion to 3D units.
The default `points=150` is the Chebyshev degree. For scale
$s=N_B/[4\pi(2\ell+1)]$, the default radius is $200(n+1)/s$ for $n$
radial nodes. An explicit `r_max` uses the input units. Beyond the computed
profile the solver matches the decaying tail. Vary radius and degree
independently, especially for extended states. Use `compare_mode_reports`
at the same $\ell,n,J$, parity and particle number. The automatic thresholds are $10^{-4}s^2$ for `near_zero_threshold` (also the growth cutoff) and $10^{-8}s^2$ for `oscillation_tol`. Explicit values use the input units. To compare normalizations, hold $sR$ fixed and compare $\lambda/s^2$. The $\ell=J=2$ example recovers $\Gamma/s^2\simeq0.006443733$ even at $s=200$. Proca keeps thresholds of $10^{-2}$ and $10^{-8}$.

See the [radial equations and conventions](../theory/spectral-method.md#ell-boson-equations),
[parity and eigenvector example](../../notebooks/spectral/01_ell_boson_parity.ipynb)
and [numerical validation](../../notebooks/spectral/02_ell_boson_validation.ipynb).
The [reference CSV](../../notebooks/spectral/ell_boson_reference.csv) transcribes
the even modes of [Tables 1 and 2](https://arxiv.org/html/2310.18405#S5.T1).
At $N=150$, $R=200$ in AGS units, one-to-one matching gives a maximum
absolute difference of $1.58\times10^{-8}$ for 53 entries away from zero.
For the seven stationary entries the maximum computed $|\lambda|$ is
$2.30\times10^{-6}$ or less. Check their eigenvector overlap with the
stationary solution. The odd test uses an independent tridiagonal
finite-difference calculation for the first three frequencies in each
of $L=1,3$ at $\ell=J=2$.

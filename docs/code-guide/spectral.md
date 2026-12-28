# Spectral pipeline: profiles to perturbation modes

**English** · [Español](../es/code-guide/spectral.md)

[Code guide](index.md) · [Spectral stability](../spectral-stability/index.md)

The spectral calculation discretizes a linear perturbation problem around
supplied radial profiles. It does not determine whether those profiles solve
the stationary equations. Validate that background independently before
interpreting a spectrum physically.

The [scalar multiplet solver](../spectral-stability/index.md#ell-boson-spectrum)
takes the result of `solvers.ell_boson`. [ell_boson.py](../../euskara/spectral/ell_boson.py)
shares the grid, radial operators, eigensolve and residual checks with `spectrum`.
For $q$ channels, `ell_boson_spectrum` returns columns of length $2q(N-1)$.
The even sector solves one coupled system. The odd sector solves $q$ systems
of size $2(N-1)$ and sorts their columns in the full basis, preserving the
index $L$ across degeneracies. Column storage grows quadratically with $q(N-1)$.

The following walkthrough covers vector polarizations.

```mermaid
flowchart LR
    F[Amplitude and effective potential callables] --> O[backgroundOper]
    C[chevQuant and cheb] --> O
    O --> B[Polarization block builder]
    B --> M[Assembled complex matrix]
    M --> E[scipy.linalg.eig]
    E --> L[Lambda equals i times mu]
    E --> R[Residuals of M v minus mu v]
    L --> S[Sort by magnitude]
    R --> S
    S --> A[classify_modes and convergence analysis]
```

## Responsibilities and contracts

| Function | Source | Contract |
| --- | --- | --- |
| `cheb(N)` | [chebyshev.py](../../euskara/spectral/chebyshev.py) | Returns differentiation matrix and points on `[-1,1]`, including endpoints: `(N+1,N+1)` and `(N+1,)`. |
| `chevQuant([J,N,R])` | [chebyshev.py](../../euskara/spectral/chebyshev.py) | Returns mapped radii, the differentiation matrix in the original coordinate, and Chebyshev points. Mapping is `r=(1-x)*R/2`; the derivative matrix itself is not the physical first radial derivative. |
| `backgroundOper(datFunc, util, lamV, alp)` | [operators.py](../../euskara/spectral/operators.py) | `datFunc=(f_callables,u_callables)`, `util=[J,N,R]`, `lamV=(ln,ls)`. Callables accept the interior radius array and return aligned samples. Returns seven objects: amplitude diagonal matrices, effective potential matrices, inverse radial operator, `1/r²` diagonal matrix, second derivative matrix, interior radii and `lamStar`. |
| `linBlock`, `circBlock`, `radBlock`, `multBlock` | [blocks.py](../../euskara/spectral/blocks.py) | Construct polarization-specific blocks from the prepared operators; called by `spectrum`. Their number and placement depend on polarization. |
| `spectrum(...)` | [eigensolver.py](../../euskara/spectral/eigensolver.py) | Assembles a square complex matrix of size `6*(N-1)` and solves its dense eigenproblem. Returns four objects, or five with `diagnostics=True`. |
| `LamJval(...)` | [eigensolver.py](../../euskara/spectral/eigensolver.py) | Calls `spectrum` for each `J`. Returns per-J eigenvalues and extra data; adds aligned diagnostics when requested. |
| `classify_modes(...)` | [analysis.py](../../euskara/spectral/analysis.py) | Takes aligned one-dimensional `Lambda` and scaled residual arrays with explicit tolerances; returns overlapping boolean flags for unreliable, growing, decaying, oscillatory and near-zero modes. |
| `match_eigenvalues(previous, current, ...)` | [analysis.py](../../euskara/spectral/analysis.py) | Returns two arrays of matched values in reference order. Pass `return_indices=True` to align residuals and eigenvector columns by index. |
| `mode_report`, `compare_mode_reports` | [modes.py](../../euskara/spectral/modes.py) | Identify component weights and compare spectra within each sector and band. |
| `extract_mode` | [modes.py](../../euskara/spectral/modes.py) | Retrieve the original column and the radial $(A,B)$ pair for each component. See the [example](../spectral-stability/index.md#mode-components-and-eigenvectors). |
| `Organize(data, Rtol, Atol)` | [analysis.py](../../euskara/spectral/analysis.py) | Aligns the spectral columns of a copy of the table. The first column holds metadata. |

There are `N-1` interior radii. Endpoint removal implements the homogeneous
Dirichlet perturbation conditions used by these operators. Each radial matrix
has shape `(N-1,N-1)`; each eigenvector has `6*(N-1)` entries, containing six
radial sectors. It is not a three-dimensional wavefunction.

The potential callables represent the background `u=E-phi` convention used in
the spectral equations. Do not substitute a raw dynamical `phi` array.
`lamStar` is `abs(ln + alp**2*ls)`, replaced by one when that expression is zero.
Use the selected polarization's background and normalization; passing validation
does not establish that the inputs describe a consistent physical solution.

[ProcaBackground](../../euskara/spectral/proca.py) exposes one signed amplitude
and one $u=E-\Phi$ in `bg.functions`. Call `bg.spectrum(J, points=96)` or inspect
`backgroundOper`, then `linBlock`, `circBlock` or `radBlock`. Both paths use
the same `bg.couplings` and `bg.alpha`. See the [side-by-side example](../spectral-stability/index.md#proca-background).

[MultifrequencyBackground](../../euskara/spectral/multifrequency.py) prepares `functions=(sigma, u)` with three callables per group. It uses cubic Hermite interpolation with derivatives and cubic splines otherwise. `reference_energy` applies only to empty rows. See the [complete example](../spectral-stability/index.md#multifrequency-background).

## Return ordering and time convention

`spectrum` returns `(LambdaSorted, Lambda, eigenvectorsSorted, rInner)` and,
with `diagnostics=True`, a fifth residual dictionary.

- `LambdaSorted` has shape `(6*(N-1),)` and is sorted by absolute magnitude.
- `Lambda` contains the same values in the original eigensolver order.
- Columns of `eigenvectorsSorted`, and every diagnostic array, align with
  `LambdaSorted`, **not** with the second return value.
- The conversion is `Lambda=1j*mu`. Residuals check `M*v=mu*v`; mode
  classification uses `Lambda` with the convention `exp(Lambda*t)`.

In `LamJval`, `real=True` selects values with an exactly nonzero real part.
It does not return the real part of every eigenvalue, and it does not apply a
numerical tolerance. Use `real=False` and explicit classification tolerances
when inspecting the full spectrum.

These routines construct new operators/results and do not write simulation
files. `info` prints diagnostics, `fplot` requests plots, and `LamJval` displays
progress. Dense matrices and all eigenvectors can become expensive as `N`
increases; the small example below is intentionally inexpensive.

## Minimal executable example

The analytic profiles below are synthetic inputs for checking dimensions and
residual alignment. They are not a computed equilibrium or evidence of physical
stability. The independent polynomial check verifies the differentiation matrix.

```python
import numpy as np
from euskara.spectral import cheb, spectrum, classify_modes, match_eigenvalues
from euskara.spectral import LamJval, mode_report, extract_mode

D, x = cheb(8)
np.testing.assert_allclose(D @ x**2, 2*x, atol=1e-12)

functions = (
    [lambda r: np.exp(-r*r)],
    [lambda r: -0.3*np.ones_like(r)],
)
N = 6
values, unsorted_values, vectors, radii, residuals = spectrum(
    functions, [0, N, 4.0], (1.0, 0.2), 0, "linear", diagnostics=True,
)
assert radii.shape == (N-1,)
assert vectors.shape == (6*(N-1), 6*(N-1))
assert np.isfinite(values).all()
assert np.isfinite(residuals["absolute_residuals"]).all()
assert np.all(residuals["scaled_residuals"] < 1e-8)
np.testing.assert_allclose(np.sort(abs(unsorted_values)), abs(values))

groups = classify_modes(
    values, residuals["scaled_residuals"], residual_tol=1e-8,
    near_zero_threshold=1e-2, oscillation_tol=1e-8,
)
assert not groups["unreliable"].any()

rows, cols = match_eigenvalues(values, unsorted_values, atol=0, return_indices=True)
assert len(rows) == len(values)
np.testing.assert_array_equal(values[rows], unsorted_values[cols])
_, extra, checks = LamJval(
    functions, 4.0, (1.0, 0.2), 0, "linear", Nptos=N, Jval=[0],
    real=False, diagnostics=True,
)
table = mode_report(extra, checks, J=0, polarization="linear")
np.testing.assert_array_equal(table["absolute_residual"], checks[0][1]["absolute_residuals"])
np.testing.assert_array_equal(table["scaled_residual"], checks[0][1]["scaled_residuals"])
index = table.loc[table["sector"] == "longitudinal"].index[0]
mode = extract_mode(extra, J=0, mode=index, polarization="linear")
A_x, B_x = mode["components"]["x"]
np.testing.assert_allclose(mode["radii"] * A_x, mode["vector"][:N-1], atol=1e-14)
print("Spectral dimensions, differentiation and residual alignment: OK")
```

A small residual checks the discrete eigenproblem only. Repeat with increasing
resolution and radial domain, [match modes](../spectral-stability/index.md#matching-eigenvalues-across-runs)
and validate background
accuracy before interpreting growth or oscillation. See the
[spectral notebooks](../../notebooks/spectral/) and
[classification criteria](../spectral-stability/index.md#shared-mode-classification).

See the [API reference contracts](../reference-api.md#advanced-spectral) for signatures, shapes and limitations of these functions.

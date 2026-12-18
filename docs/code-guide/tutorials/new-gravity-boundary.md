# Add a gravitational boundary

**English** · [Español](../../es/code-guide/tutorials/new-gravity-boundary.md)

[Extension guide](../extensions.md) · [Code guide](../index.md)

Build a small cell-centered finite-difference Poisson solver with homogeneous
Dirichlet values at the box faces. A sine transform solves the discrete operator.
This is a different gravitational boundary from periodic or isolated VGF;
it is not an open/isolated-space approximation, and it does not change the
periodic Fourier boundary of the wavefunction.

## 1. Implement the solver contract

A permanent implementation belongs in `euskara/evolution/gravity/dirichlet.py`.
The constructor accepts `(grid, backend, threads)`; `solve(rho)` receives total
real finite density `(N,N,N)` and returns a new owned float64 potential of the
same shape. [Implementation](../../../euskara/evolution/gravity/base.py) defines the contract. Keep precomputed eigenvalues on the
instance and validate input every time. This example uses SciPy transforms and
reports the NumPy backend; it rejects explicit pyFFTW selection.

## 2. Match the cell-centered boundary

With spacing `h=L/N`, centers lie half a cell inside the walls. Odd ghost values
`phi[-1]=-phi[0]` and `phi[N]=-phi[N-1]` enforce zero wall values. DST-II diagonalizes
this stencil with 1D eigenvalues `-4*sin(pi*m/(2*N))**2/h**2`, `m=1,...,N`.
Add the three axis eigenvalues and solve `laplacian(phi)=4*pi*rho`. Do not impose
zero on the first/last cell centers or discard a zero mode as in the periodic solver.
A central external potential remains the responsibility of `Upotential`.

## 3. Register and run both routes

Register `("dirichlet", "dst_fd")` in `gravity/factory.py:SOLVERS` and select both
strings explicitly through `potential_boundary` and `potential_solver`.
Existing `EvolutionConfig` validation queries that factory. Supporting `auto`
also requires adding its boundary-to-method mapping in `validate_selection`.
The temporary registration below restores the original factory afterward.
Both conservative and absorbing integrators consume the same solver contract.
Damping the field and specifying gravitational wall values are independent choices.

## 4. Check scientific meaning and resources

The example checks an independent ghost-cell stencil residual, second-order
convergence toward a continuous sine-mode solution, linear scaling, array ownership,
and saved potential/density in both integration routes. It checks recorded boundary
and method names. Before shipping, review `io/planning.py`: its extra gravity
allocation allowance currently specializes isolated VGF, not arbitrary new solvers.
Measure/precompute a suitable memory estimate for this method, test invalid input
and supported backends, and document the physical choice of wall values.
These Poisson tests do not establish convergence of the complete coupled evolution.

## Complete executable example

Run this entire block in one fresh process from the repository root. Temporary registration and output are restored/removed at the end.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import numpy as np
from scipy.fft import dstn, idstn
import euskara as eu
from euskara.evolution.gravity import GravityGrid, build_potential_solver
from euskara.evolution.gravity.factory import SOLVERS


class CellCenteredDirichlet:
    """Second-order finite-difference Poisson with zero values at the box faces."""
    def __init__(self, grid, backend="numpy", threads=1):
        if backend not in ("auto", "numpy"):
            raise ValueError("This teaching solver supports only the numpy backend")
        self.grid, self.backend = grid, "numpy"
        self.method, self.boundary = "dst_fd", "dirichlet"
        n = grid.resolution
        eigenvalues = -4 * np.sin(np.pi * np.arange(1, n+1)/(2*n))**2 / grid.spacing**2
        self.eigenvalues = (eigenvalues[:, None, None] + eigenvalues[None, :, None]
                            + eigenvalues[None, None, :])

    def solve(self, rho):
        rho = np.asarray(rho)
        if (rho.shape != self.grid.shape or np.iscomplexobj(rho)
                or not np.isfinite(rho).all()):
            raise ValueError("Expected a finite real total density on the solver grid")
        coefficients = dstn(rho.astype(np.float64), type=2, norm="ortho")
        return idstn(4*np.pi*coefficients/self.eigenvalues, type=2, norm="ortho")


def discrete_laplacian(phi, spacing):
    # Odd ghost values put zero potential halfway between ghost/interior centers.
    result = np.zeros_like(phi)
    for axis in range(3):
        padding = [(0, 0)] * 3
        padding[axis] = (1, 1)
        padded = np.pad(phi, padding, mode="symmetric")
        first, last = [slice(None)]*3, [slice(None)]*3
        first[axis], last[axis] = 0, -1
        padded[tuple(first)] *= -1
        padded[tuple(last)] *= -1
        result += np.diff(padded, n=2, axis=axis)/spacing**2
    return result


with patch.dict(SOLVERS, {("dirichlet", "dst_fd"): CellCenteredDirichlet}):
    errors = []
    for n in (8, 16, 32):
        grid = GravityGrid(n, 4.)
        solver = build_potential_solver(grid, boundary="dirichlet", method="dst_fd", backend="numpy")
        axis = (np.arange(n)+.5)*grid.spacing
        mode = np.sin(np.pi*axis/grid.length)
        rho = mode[:, None, None]*mode[None, :, None]*mode[None, None, :]
        phi = solver.solve(rho)
        # Independent stencil residual tests the actual discrete boundary condition.
        np.testing.assert_allclose(discrete_laplacian(phi, grid.spacing), 4*np.pi*rho, atol=1e-10)
        exact_continuous = -4*np.pi*rho/(3*(np.pi/grid.length)**2)
        errors.append(np.max(np.abs(phi-exact_continuous)))
        saved = phi.copy()
        second = solver.solve(2*rho)
        np.testing.assert_array_equal(phi, saved)
        assert not np.shares_memory(phi, second)
        np.testing.assert_allclose(second, 2*phi)
    assert errors[0]/errors[1] > 3.5 and errors[1]/errors[2] > 3.5

    models = {"gaussian_function": [dict(positions_gaussiana=[0., 0., 0.],
                                        sigma=[.5, .5, .5], amplitude=1.)]}
    with TemporaryDirectory() as directory:
        for absorption in (False, True):
            address = str(Path(directory)/str(absorption))
            eu.evolve(models, evolution_config=eu.EvolutionConfig(
                resol=8, gridlength=4., tmax=.02,
                potential_boundary="dirichlet", potential_solver="dst_fd", potential_backend="numpy",
                absorber_enabled=absorption, absorber_width=1., absorber_strength=.2,
                absorber_min_width_cells=None),
                output_config=eu.OutputConfig(address=address, save_number=2,
                    rules=[eu.SaveRule("volume", ["phi", "rho"], selection=eu.Final())]),
                diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False))
            phi = eu.read_output(address, "volume_phi")["data"][-1]
            rho = eu.read_output(address, "volume_rho")["data"][-1]
            np.testing.assert_allclose(discrete_laplacian(phi, .5), 4*np.pi*rho, atol=1e-10)
            metadata = json.loads((Path(address)/"run_metadata.json").read_text())
            assert "dst_fd" in json.dumps(metadata) and "dirichlet" in json.dumps(metadata)
print("Gravity: boundary stencil, order, ownership and both evolution routes passed.")
```

See the [API reference contracts](../../reference-api.md#advanced-gravity) for signatures, shapes and limitations of these functions.

"""The original Upotential periodic Poisson calculation, shared by both APIs."""
import numpy as np
import numexpr as ne

from ...core.grids import KGrid
from .base import validate_density
from ..fft_backend import resolve_backend, real_forward_plan, real_inverse_plan

try:
    import pyfftw
except ImportError:
    pyfftw = None


def periodic_poisson(rho, rkarray2, num_threads, *, backend, plans=None):
    """Return (phi, FFT plans) using the original periodic operations.

    Accept the caller's k² grid and existing FFTW plans unchanged. NumPy returns
    (None, None) as its plan pair. The FFTW result may alias its inverse plan's
    output; the prepared solver below copies it to satisfy its ownership contract.
    """
    if backend not in ("numpy", "pyfftw"):
        raise ValueError(f"Unknown potential backend: {backend}")
    use_fftw = backend == "pyfftw"
    if use_fftw and pyfftw is None:
        raise ImportError("potential_backend='pyfftw' requires the optional pyfftw package")
    use_cached_fftw = plans is not None and use_fftw
    if use_cached_fftw:
        rfft_rho, irfft_phi = plans

    if not use_cached_fftw:
        if use_fftw:
            rfft_rho = real_forward_plan(rho, threads=num_threads)
            phik = rfft_rho(rho)
        else:
            phik = np.fft.rfftn(rho, axes=(0, 1, 2))
    else:
        phik = rfft_rho(rho)

    # Preserve the original division and NumExpr evaluation order.
    with np.errstate(divide='ignore', invalid='ignore'):
        phik = ne.evaluate("-4 * pi * phik / rkarray2",
                           local_dict={'rkarray2': rkarray2, 'phik': phik, 'pi': np.pi})
    phik[0, 0, 0] = 0

    if not use_cached_fftw:
        if use_fftw:
            irfft_phi = real_inverse_plan(phik, rho.shape, threads=num_threads)
            phisp = irfft_phi(phik)
        else:
            phisp = np.fft.irfftn(phik, s=rho.shape, axes=(0, 1, 2))
    else:
        phisp = irfft_phi(phik)

    fft_objects = (rfft_rho, irfft_phi) if use_fftw else (None, None)
    return phisp, fft_objects


class PeriodicSolver:
    """Prepared wrapper around the same kernel used by legacy Upotential calls."""
    def __init__(self, grid, backend="numpy", threads=1):
        self.grid = grid
        self.backend = resolve_backend(backend)
        self.threads = threads
        _, self.rkarray2 = KGrid(gridlength=grid.length, resol=grid.resolution, realspace=True)
        self.plans = None

    def solve(self, rho):
        phi, self.plans = periodic_poisson(
            validate_density(rho, self.grid), self.rkarray2, self.threads,
            backend=self.backend, plans=self.plans)
        return phi.copy()

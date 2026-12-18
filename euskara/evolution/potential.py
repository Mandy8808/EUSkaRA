"""Combine component density, self-gravity and the prescribed central potential."""
import numpy as np
import numexpr as ne

from .gravity.periodic import periodic_poisson, pyfftw

# Retained for callers that explicitly select the legacy NumPy fallback.
pyfftwOpt = pyfftw is not None


def Upotential(field_components, rho_i, distarray, rkarray2, num_threads, cmass=0, resol=128, obj=None, check=True):
    """Calculate total potential and density through a shared gravity solver.

    rho_i contains component densities with shape (field_components, N, N, N).
    This adapter sums them, delegates self-gravity, and adds -cmass/r with zero
    central contribution at r=0, preserving the original convention.

    obj may be a prepared solver exposing solve(rho), or the legacy pair of
    FFTW plans. With no prepared solver, the periodic kernel uses the supplied
    rkarray2 (k² grid), including when legacy FFTW plans are reused.

    Returns (phi, rho, fft_objects) when obj is None, otherwise (phi, rho).
    The NumPy legacy plan pair is (None, None). Prepared solvers return owned
    potentials; legacy FFTW calls may return their inverse plan's output buffer.
    """
    if check:
        if not isinstance(rho_i, np.ndarray) or not isinstance(distarray, np.ndarray) or not isinstance(rkarray2, np.ndarray):
            raise TypeError("The elements `rho`, `distarray` or `rkarray2` must be NumPy arrays.")
        if rho_i.shape != (field_components, resol, resol, resol):
            raise ValueError(f"`rho` must have shape ({field_components}, {resol}, {resol}, {resol}).")

    rho = np.sum(rho_i, axis=0)
    if obj is not None and callable(getattr(obj, "solve", None)):
        phisp = obj.solve(rho)
    else:
        phisp, fft_objects = periodic_poisson(
            rho, rkarray2, num_threads,
            backend="pyfftw" if pyfftwOpt else "numpy", plans=obj)

    if cmass != 0:
        radio = np.where(distarray == 0, np.inf, distarray)
        phisp = ne.evaluate("phisp - cmass / radio",
                            local_dict={"phisp": phisp, "cmass": cmass, "radio": radio})

    return (phisp, rho) if obj is not None else (phisp, rho, fft_objects)

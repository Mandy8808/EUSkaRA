"""Shared FFT preparation; complex wave transforms and real potential transforms."""
from importlib import import_module
import numpy as np


def resolve_backend(backend):
    """Select the optional backend before allocating large preparation arrays."""
    if backend not in ("auto", "numpy", "pyfftw"):
        raise ValueError(f"Unknown FFT backend: {backend}")
    if backend == "numpy":
        return backend
    try:
        # Import the optional module to detect a genuinely usable installation.
        import_module("pyfftw")
    except ImportError as exc:
        if backend == "pyfftw":
            raise ImportError("backend='pyfftw' requires the optional pyfftw package") from exc
        return "numpy"
    return "pyfftw"


def real_forward_plan(values, threads=1):
    """Build an FFTW real forward plan on the three spatial axes."""
    import pyfftw
    return pyfftw.builders.rfftn(values, axes=(0, 1, 2), threads=threads)


def real_inverse_plan(spectrum, shape, threads=1, **options):
    """Build an FFTW inverse plan with explicit physical shape and normalization."""
    import pyfftw
    return pyfftw.builders.irfftn(
        spectrum, s=shape, axes=(0, 1, 2), threads=threads, **options)


def inverse_real_once(spectrum, shape, backend, threads=1):
    """One inverse transform, retaining no plan after returning its output.

    FFTW's temporary plan uses ESTIMATE because it executes only once. Its
    real output stays alive for the caller; the plan and its input can be freed.
    Both backends apply the same inverse normalization as NumPy.
    """
    if backend == "numpy":
        return np.fft.irfftn(spectrum, s=shape, axes=(0, 1, 2))
    if backend != "pyfftw":
        raise ValueError(f"Unknown FFT backend: {backend}")
    plan = real_inverse_plan(
        spectrum, shape, threads=threads,
        planner_effort="FFTW_ESTIMATE")
    return plan()


class RealFFT:
    def __init__(self, shape, backend="numpy", threads=1):
        self.shape = shape
        self.backend = resolve_backend(backend)
        if self.backend == "pyfftw":
            import pyfftw
            self.forward = real_forward_plan(
                pyfftw.empty_aligned(shape, dtype="float64"), threads=threads)
            self.inverse = real_inverse_plan(
                pyfftw.empty_aligned(shape[:-1] + (shape[-1]//2+1,), dtype="complex128"),
                shape=shape, threads=threads)
        else:
            self.forward = np.fft.rfftn
            self.inverse = lambda a: np.fft.irfftn(a, s=shape, axes=(0, 1, 2))


class ComplexFFT:
    """Reusable wave FFT plans; component axis is never transformed.

    FFTW outputs reuse internal buffers. Callers must detach the live state
    before diagnostics reuse those plans, as in the existing integrators.
    NumPy and FFTW both normalize the inverse transform.
    """

    def __init__(self, psi, backend="auto", threads=1):
        self.backend = resolve_backend(backend)
        if self.backend == "pyfftw":
            import pyfftw
            self.forward = pyfftw.builders.fftn(psi, axes=(1, 2, 3), threads=threads)
            self.inverse = pyfftw.builders.ifftn(psi, axes=(1, 2, 3), threads=threads)
        else:
            self.forward = lambda a: np.fft.fftn(a, axes=(1, 2, 3))
            self.inverse = lambda a: np.fft.ifftn(a, axes=(1, 2, 3))

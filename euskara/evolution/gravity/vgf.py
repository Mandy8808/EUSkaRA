"""Vico–Greengard–Ferrando free-space Poisson quadrature.

Reference: https://arxiv.org/abs/1604.03155, equations 10 and 13,
sections 2 and 4. Cubic grids only; density is zero outside the box.
"""
import numpy as np
from .base import validate_density
from ..fft_backend import RealFFT, inverse_real_once, resolve_backend


class VGFSolver:
    def __init__(self, grid, backend="numpy", threads=1):
        self.grid = grid
        self.backend = resolve_backend(backend)
        n = grid.resolution
        m = 4*n
        # sqrt(3)*L < R < 3*L keeps the truncated kernel away from images
        # for source-target displacements in the original cube at period 4L.
        self.truncation_radius = 1.8*grid.length
        k = 2*np.pi*np.fft.fftfreq(m, d=grid.spacing)
        kr = 2*np.pi*np.fft.rfftfreq(m, d=grid.spacing)
        spectrum = np.empty((m, m, m//2+1), dtype=np.float64)
        yz = k[:, None]**2 + kr[None, :]**2
        # Slabs avoid several full 4N cubed temporary arrays.
        for i in range(m):
            radius_k = np.sqrt(k[i]**2 + yz)
            spectrum[i] = -2*np.pi*self.truncation_radius**2 * np.sinc(
                self.truncation_radius*radius_k/(2*np.pi))**2
        # These are quadrature weights, already including cell volume under
        # inverse-FFT normalization. Do NOT multiply by dx**3 again.
        weights = inverse_real_once(spectrum, (m,)*3, self.backend, threads)
        del spectrum
        # Map signed offsets of the 2N cyclic embedding into the 4N weights.
        offsets = np.concatenate((np.arange(n), np.arange(-n, 0))) % m
        kernel = weights[np.ix_(offsets, offsets, offsets)]
        del weights
        # The 4N arrays and temporary inverse plan are no longer retained.
        # Reuse the persistent 2N forward plan to transform the kernel once.
        self.fft = RealFFT((2*n,)*3, self.backend, threads)
        # FFTW reuses its forward output: the constant kernel must own a copy.
        self.kernel_fft = self.fft.forward(kernel).copy()
        self.padded = np.zeros((2*n,)*3, dtype=np.float64)
        self.interior = (slice(0, n),)*3

    def solve(self, rho):
        self.padded[self.interior] = validate_density(rho, self.grid)
        spectrum = self.fft.forward(self.padded)
        spectrum *= self.kernel_fft
        return self.fft.inverse(spectrum)[self.interior].copy()

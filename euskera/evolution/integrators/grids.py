"""Named grid arrays supplied to the evolution integrators."""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class EvolutionGrids:
    """References to the radial grid and complex/real Fourier k-squared grids.

    Replaces distDat = [distarray, karray2, rkarray2]:
    radius corresponds to distarray, the distance from the origin;
    k_squared corresponds to karray2 for complex wave FFTs;
    real_fft_k_squared corresponds to rkarray2 for real potential FFTs.
    Retains the original arrays without copying or recomputing them. frozen
    prevents attribute reassignment but does not make NumPy arrays immutable.
    Fourier coordinates kvec are still supplied separately.

    radius and k_squared have shape (N, N, N); real_fft_k_squared has shape
    (N, N, N//2+1), with the final spatial axis compressed by the real FFT.
    Radius uses evolution length units and k_squared inverse length squared.
    These prepared references are not validated by this dataclass.
    """

    radius: np.ndarray
    k_squared: np.ndarray
    real_fft_k_squared: np.ndarray

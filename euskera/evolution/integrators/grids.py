"""Named grid arrays supplied to the evolution integrators."""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class EvolutionGrids:
    """References to the radial grid and complex/real Fourier k-squared grids.

    Sustituye distDat = [distarray, karray2, rkarray2]:
    radius equivale a distarray, la distancia al origen;
    k_squared equivale a karray2, para la FFT compleja de la onda;
    real_fft_k_squared equivale a rkarray2, para la FFT real del potencial.
    Conserva los arrays originales sin copias ni recalculo. frozen impide
    reasignar los atributos, pero no hace inmutables los arrays de NumPy.
    Las coordenadas de Fourier kvec siguen viajando por separado.
    """

    radius: np.ndarray
    k_squared: np.ndarray
    real_fft_k_squared: np.ndarray

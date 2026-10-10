"""Contract for prepared self-gravity solvers on a uniform cubic grid."""
from dataclasses import dataclass
from typing import Protocol
import math
import numpy as np


@dataclass(frozen=True)
class GravityGrid:
    """Uniform cubic grid metadata in evolution code units.

    resolution is a positive Python int, length a positive finite box side.
    shape is (resolution, resolution, resolution); spacing is length/resolution.
    Invalid metadata raises ValueError. No coordinates or field arrays are
    allocated, and no physical-unit conversion is performed.
    """
    resolution: int
    length: float

    def __post_init__(self):
        if isinstance(self.resolution, bool) or not isinstance(self.resolution, int) or self.resolution < 1:
            raise ValueError("resolution must be a positive integer")
        if isinstance(self.length, bool) or not math.isfinite(self.length) or self.length <= 0:
            raise ValueError("length must be positive and finite")

    @property
    def shape(self):
        """Spatial density/potential shape (N, N, N); access without calling."""
        return (self.resolution,) * 3

    @property
    def spacing(self):
        """Cell size length/resolution in evolution length units."""
        return self.length / self.resolution


class PotentialSolver(Protocol):
    """solve returns an owned float64 array; solves ∇²φ = 4πρ (G=1).

    Input is total real density in grid order, without component axis. Solvers
    are reusable but not thread safe. External potentials are added by callers.
    """
    grid: GravityGrid
    backend: str
    method: str
    boundary: str

    def solve(self, rho: np.ndarray) -> np.ndarray:
        """Map real finite density of shape grid.shape to owned float64 phi.

        Both arrays have shape (N, N, N), with axes (x, y, z) and no component
        axis. Density is sum(abs(psi)**2, axis=0). Implementations define their
        gravitational boundary convention and must not return a reused FFT
        scratch buffer. Built-in solvers reject invalid density with ValueError.
        No external/central potential or extra cell-volume factor is added here.
        """
        ...


def validate_density(rho, grid):
    rho = np.asarray(rho)
    if rho.shape != grid.shape or np.iscomplexobj(rho):
        raise ValueError(f"density must be real with shape {grid.shape}")
    if not np.all(np.isfinite(rho)):
        raise ValueError("density must be finite")
    return np.asarray(rho, dtype=np.float64)

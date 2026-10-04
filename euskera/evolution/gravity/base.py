"""Contract for prepared self-gravity solvers on a uniform cubic grid."""
from dataclasses import dataclass
from typing import Protocol
import math
import numpy as np


@dataclass(frozen=True)
class GravityGrid:
    resolution: int
    length: float

    def __post_init__(self):
        if isinstance(self.resolution, bool) or not isinstance(self.resolution, int) or self.resolution < 1:
            raise ValueError("resolution must be a positive integer")
        if isinstance(self.length, bool) or not math.isfinite(self.length) or self.length <= 0:
            raise ValueError("length must be positive and finite")

    @property
    def shape(self):
        return (self.resolution,) * 3

    @property
    def spacing(self):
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

    def solve(self, rho: np.ndarray) -> np.ndarray: ...


def validate_density(rho, grid):
    rho = np.asarray(rho)
    if rho.shape != grid.shape or np.iscomplexobj(rho):
        raise ValueError(f"density must be real with shape {grid.shape}")
    if not np.all(np.isfinite(rho)):
        raise ValueError("density must be finite")
    return np.asarray(rho, dtype=np.float64)

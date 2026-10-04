"""Selection of prepared solvers, independent of time integrators."""
from .base import GravityGrid
from .periodic import PeriodicSolver
from .vgf import VGFSolver


SOLVERS = {("periodic", "periodic"): PeriodicSolver,
           ("isolated", "vgf"): VGFSolver}


def validate_selection(boundary, method, backend):
    if method == "auto":
        method = {"periodic": "periodic", "isolated": "vgf"}.get(boundary)
    if (boundary, method) not in SOLVERS:
        raise ValueError(f"Unsupported potential boundary/solver: {boundary}/{method}")
    if backend not in ("auto", "numpy", "pyfftw"):
        raise ValueError(f"Unknown potential backend: {backend}")
    return method


def build_potential_solver(grid: GravityGrid, *, boundary="periodic", method="auto",
                           backend="auto", threads=1):
    method = validate_selection(boundary, method, backend)
    if isinstance(threads, bool) or not isinstance(threads, int) or threads < 1:
        raise ValueError("threads must be a positive integer")
    solver = SOLVERS[boundary, method](grid, backend, threads)
    solver.method = method
    solver.boundary = boundary
    return solver

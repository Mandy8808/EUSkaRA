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
    """Prepare a reusable solver for Laplacian(phi) = 4*pi*rho (G=1).

    Parameters
    ----------
    grid : GravityGrid
        Uniform cubic geometry in evolution code units.
    boundary : {'periodic', 'isolated'}
        Gravitational boundary only; kinetic evolution remains periodic FFT.
    method : {'auto', 'periodic', 'vgf'}
        auto selects periodic or vgf according to boundary. Only registered
        pairs in SOLVERS are accepted; this is not a runtime plugin loader.
    backend : {'auto', 'numpy', 'pyfftw'}
        FFT implementation; auto falls back to NumPy if pyFFTW is unavailable.
    threads : int
        Positive Python integer for FFT planning.

    Returns
    -------
    PotentialSolver
        Prepared object exposing solve(rho), grid, backend, method and boundary.
        Periodic phi has zero Fourier mean. Isolated VGF assumes density zero
        outside the box and includes quadrature volume weights internally.

    Raises
    ------
    ValueError
        Unsupported boundary/method/backend or invalid thread count.
    ImportError
        Explicit pyfftw backend requested without that optional dependency.

    Notes
    -----
    Preparation allocates FFT work arrays; isolated VGF uses padded grids.
    Instances reuse buffers and are not thread safe. They write no files and
    do not add central/external potentials. Extending selection also requires
    updating configuration validation and tests, as described in the tutorial.
    """
    method = validate_selection(boundary, method, backend)
    if isinstance(threads, bool) or not isinstance(threads, int) or threads < 1:
        raise ValueError("threads must be a positive integer")
    solver = SOLVERS[boundary, method](grid, backend, threads)
    solver.method = method
    solver.boundary = boundary
    return solver

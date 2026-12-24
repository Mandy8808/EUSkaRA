"""Free scalar multiplets, following arXiv:2310.18405, Eqs. (74)–(81).

The even block uses the channel and eigenvector conventions of
rutinasLE_Arb.espectro. The odd channels have no linear density source.
"""
from dataclasses import dataclass
from math import exp, fsum, lgamma, sqrt
from numbers import Integral, Real

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.linalg import block_diag

from .eigensolver import _solve_modes
from .operators import _radial_operators


@dataclass
class EllBosonSpectrum:
    """One (ell, J, parity) spectrum in the input background units.

    Eigenvalues are exponents for exp(lambda*t), sorted by magnitude.
    Each matching column stacks all a_L=r*A_L followed by all b_L=r*B_L,
    in increasing L. The interior grid excludes both Dirichlet endpoints.
    Use mode_report(result) and extract_mode(result, mode=i) for diagnostics
    and physical radial coefficients. M degeneracy is not repeated.
    """
    ell: int
    J: int
    parity: str
    channels: tuple[int, ...]
    radii: np.ndarray
    eigenvalues: np.ndarray
    eigenvectors: np.ndarray
    diagnostics: dict
    r_max: float
    normalization: str
    total_particles: float
    nodes: int


def ell_boson_channels(ell, J, parity="even"):
    """Return all allowed orbital L with even or odd J+ell+L.

    The odd tuple is empty if ell=0 or J=0.
    """
    for name, value in (("ell", ell), ("J", J)):
        if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    if parity not in ("even", "odd"):
        raise ValueError("parity must be 'even' or 'odd'")
    ell, J = int(ell), int(J)
    return tuple(range(abs(J-ell) + (parity == "odd"), J+ell+1, 2))


def _angular_weight(ell, J, L):
    """sqrt((2L+1)/(2J+1)) * <L0 ell0 | J0>, evaluated in log space."""
    if not abs(J-ell) <= L <= J+ell or (ell+J+L) % 2:
        return 0.
    g = (J + L + ell) // 2
    # Zero-m Clebsch–Gordan coefficient. Form ratios before exponentiating.
    log_weight = fsum([lgamma(g+1), -.5*lgamma(2*g+2)] + [
        .5*lgamma(2*d+1) - lgamma(d+1) for d in (g-L, g-ell, g-J)])
    return (-1)**(g-J) * sqrt(2*L+1) * exp(log_weight)


def _sample_background(background, r, r_max):
    # The spectrum requires sigma (not the reduced field) and u=E_B-Phi_B.
    # Match the decaying solution before interpolation beyond the last point.
    outer = r_max if r_max > background.r[-1] else None
    profile = background.to_profile(units="background", outer_radius=outer)
    sigma = CubicHermiteSpline(profile.r, profile.profiles[0], profile.derivatives[0],
                               extrapolate=False)(r)
    phi = CubicHermiteSpline(profile.r, profile.potential, profile.potential_derivative,
                             extrapolate=False)(r)
    return sigma, background.energies[0] - phi


def _even_modes(ell, J, channels, r, blocks, sigma, inverse):
    # Eq. (81): Z=c c^T. All channels see the same J-pole Green function.
    # Form Sigma G_J Sigma just once, without inverting a repeated block.
    c = np.array([_angular_weight(ell, J, L) for L in channels])
    gravity = sigma[:, None] * inverse * sigma[None, :]
    H = block_diag(*blocks)
    source = np.kron(np.outer(c, c), gravity)
    zero = np.zeros_like(H)
    operator = np.block([[zero, H], [H - 2*source, zero]])
    values, _, vectors, _, checks = _solve_modes(operator, r)
    return values, vectors, checks


def _odd_modes(r, blocks):
    # Independent solves keep each L pure even across accidental degeneracies.
    n = len(blocks) * len(r)
    columns = np.zeros((2*n, 2*n), complex)
    values = np.empty(2*n, complex)
    checks = {}
    for i, H in enumerate(blocks):
        zero = np.zeros_like(H)
        operator = np.block([[zero, H], [H, zero]])
        v, _, X, _, diagnostics = _solve_modes(operator, r)
        a = slice(i*len(r), (i+1)*len(r))
        b = slice(n+a.start, n+a.stop)
        dest = slice(2*a.start, 2*a.stop)
        values[dest] = v
        columns[a, dest], columns[b, dest] = np.split(X, 2)
        for key, data in diagnostics.items():
            checks.setdefault(key, []).append(data)
    order = np.argsort(abs(values), kind="stable")
    return (values[order], columns[:, order],
            {k: np.concatenate(parts)[order] for k, parts in checks.items()})


def ell_boson_spectrum(background, J, *, parity="even", points=150, r_max=None):
    """Compute one parity sector of a free ell-boson background.

    Pass a BackgroundResult from solvers.ell_boson, in any normalization.
    J is the total angular momentum. points is the Chebyshev degree N, so
    each radial coefficient has N-1 interior samples. The default radius is
    200*(nodes+1) in AGS units, rescaled to the input normalization. Explicit
    r_max uses the input background units. A larger interval invokes the
    background's checked asymptotic matching before sampling the coefficients.

    A sector with no harmonics raises ValueError. Use ell_boson_channels to
    skip such sectors in a scan. The result includes every eigenpair and
    residual, with no stability threshold or selection by sign applied.
    """
    from ..backgrounds.solvers import BackgroundResult

    if not isinstance(background, BackgroundResult) or background.ell is None:
        raise ValueError("Expected a free background from solvers.ell_boson")
    background.validate()
    ell = int(background.ell)
    channels = ell_boson_channels(ell, J, parity)
    if not channels:
        raise ValueError(f"No odd channels for ell={ell}, J={J}")
    if isinstance(points, bool) or not isinstance(points, Integral) or points < 3:
        raise ValueError("points must be an integer Chebyshev degree of at least 3")
    J, points = int(J), int(points)
    nodes = background.nodes[0]
    total = background.total_particles
    if r_max is None:
        r_max = 200.*(nodes+1) * (4*np.pi*(2*ell+1)/total)
    if (isinstance(r_max, bool) or not isinstance(r_max, Real)
            or not np.isfinite(r_max) or r_max <= 0):
        raise ValueError("r_max must be positive and finite")
    r, second, radial, inverse = _radial_operators(
        J, points, float(r_max), gravity=parity == "even")
    sigma, u = _sample_background(background, r, r_max)
    free = second + np.diag(u)
    blocks = [free - L*(L+1)*radial for L in channels]
    if parity == "even":
        values, vectors, diagnostics = _even_modes(ell, J, channels, r, blocks, sigma, inverse)
    else:
        values, vectors, diagnostics = _odd_modes(r, blocks)
    return EllBosonSpectrum(ell, J, parity, channels, r, values, vectors, diagnostics,
                            float(r_max), background.normalization, total, nodes)


__all__ = ["ell_boson_channels", "ell_boson_spectrum", "EllBosonSpectrum"]

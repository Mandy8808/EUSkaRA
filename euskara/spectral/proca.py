"""Single-frequency Proca backgrounds and shared spectral sampling."""
from numbers import Integral, Real

import numpy as np
from scipy.interpolate import CubicHermiteSpline, CubicSpline

from .eigensolver import LamJval


def _as_profile(source, gamma, polarization):
    from euskara.backgrounds import RadialProfile
    from euskara.backgrounds.solvers import BackgroundResult

    if isinstance(source, BackgroundResult):
        if source.gamma != gamma:
            raise ValueError(f"{polarization} backgrounds require gamma={gamma}")
        # Validates the branch and converts f and f' to sigma and sigma' once.
        profile = source.to_profile(units="background")
    elif isinstance(source, RadialProfile):
        profile = source.to_units("background")
    else:
        raise TypeError("Expected a BackgroundResult or RadialProfile")
    if profile.ell is not None:
        raise ValueError("Use ell_boson_spectrum for a scalar multiplet")
    if profile.potential is None:
        raise ValueError("The common gravitational potential is required")
    if profile.coupling not in (-1., 0., 1.):
        raise ValueError("Use a background normalized to coupling -1, 0 or 1")
    return profile


def _interpolator(r, values, slopes):
    if slopes is None:
        spline = CubicSpline(r, values, extrapolate=False)
    else:
        spline = CubicHermiteSpline(r, values, slopes, extrapolate=False)

    def evaluate(x):
        x = np.asarray(x)
        if not np.all((0 <= x) & (x <= r[-1] * (1 + 8*np.finfo(float).eps))):
            raise ValueError("Spectral radii must lie inside the background profile")
        return spline(np.minimum(x, r[-1]))

    return evaluate


def _full_spectrum(background, J, points, r_max):
    try:
        sectors = [J] if np.isscalar(J) else list(J)
    except TypeError as exc:
        raise ValueError("J must be an integer or a sequence of integers") from exc
    if (not sectors or any(isinstance(j, bool) or not isinstance(j, Integral)
                           or j < 0 for j in sectors) or len(set(sectors)) != len(sectors)):
        raise ValueError("Choose distinct nonnegative integer J sectors")
    if isinstance(points, bool) or not isinstance(points, Integral) or points < 3:
        raise ValueError("points must be an integer Chebyshev degree of at least 3")
    radius = background.r_max if r_max is None else r_max
    if (isinstance(radius, bool) or not isinstance(radius, Real)
            or not 0 < radius <= background.r_max * (1 + 8*np.finfo(float).eps)):
        raise ValueError("r_max must be positive and within the background profile")
    return LamJval(background.functions, min(radius, background.r_max), background.couplings,
                   background.alpha, background.polarization, Nptos=points, Jval=sectors,
                   real=False, diagnostics=True)


def _couplings(pair, alpha, coupling):
    if pair is None:
        return (float(coupling), 0.)
    values = np.asarray(pair)
    if (values.shape != (2,) or values.dtype.kind not in "iuf"
            or not np.isfinite(values).all() or any(isinstance(v, (bool, np.bool_)) for v in pair)):
        raise ValueError("couplings must be a finite real pair (lambda_n, lambda_s)")
    ln, ls = map(float, values)
    effective = ln + alpha**2 * ls
    # backgroundOper divides both coefficients by abs(effective) or 1.
    scale = abs(effective) or 1.
    if not np.isfinite(scale) or effective / scale != coupling:
        raise ValueError("Normalized effective coupling does not match the background")
    return ln, ls


class ProcaBackground:
    """Prepare a linear, circular or radial equilibrium for Proca perturbations.

    Pass a converged single-field BackgroundResult or a RadialProfile with
    a potential. Specify polarization explicitly. The normalized density and
    spin coefficients must reproduce the background coupling. By default
    couplings=(background coupling, 0). If spin is present supply both
    coefficients, since the equilibrium alone does not determine the split.

    The functions pair contains one signed amplitude and one u=E-Phi callable
    for use with backgroundOper, spectrum or LamJval. A radial solver result
    carries f, whereas a physical profile already carries sigma=r*f. Radii
    and energies are in background units. Use result.to_profile(outer_radius=...)
    for an asymptotically matched extension before increasing the domain.
    """

    def __init__(self, source, polarization, *, couplings=None):
        if polarization not in ("linear", "circular", "radial"):
            raise ValueError("Choose linear, circular or radial polarization")
        radial = polarization == "radial"
        profile = _as_profile(source, int(radial), polarization)
        if len(profile.betas) != 1:
            raise ValueError("Single-frequency Proca requires one radial amplitude")
        # A RadialProfile stores physical samples, without a gamma tag.
        if (profile.profiles[0, 0] == 0) != radial:
            raise ValueError("Amplitude at the origin is incompatible with the polarization")

        self.polarization = polarization
        self.alpha = float(polarization == "circular")
        self.coupling = profile.coupling
        self.couplings = _couplings(couplings, self.alpha, self.coupling)
        self.r_max = float(profile.r[-1])
        self.energy = float(profile.betas[0])
        df = None if profile.derivatives is None else profile.derivatives[0]
        sigma = _interpolator(profile.r, profile.profiles[0], df)
        self.potential = _interpolator(profile.r, profile.potential, profile.potential_derivative)
        energy, phi = self.energy, self.potential
        self.functions = ((sigma,), (lambda r: energy - phi(r),))

    def spectrum(self, J, *, points, r_max=None):
        """Return the full LamJval spectrum, eigenvectors and residuals.

        J is one angular sector or an iterable of distinct sectors. The
        Chebyshev degree is points. The default radius is the profile endpoint.
        Use mode_report(extra, checks, J=j, polarization=background.polarization)
        to interpret modes, including auxiliary radial blocks at J=0.
        """
        return _full_spectrum(self, J, points, r_max)

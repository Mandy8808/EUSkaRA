"""Cartesian Proca backgrounds for the blocks of arXiv:2512.04376, Eq. (35)."""
from numbers import Real

import numpy as np

from .proca import _as_profile, _full_spectrum, _interpolator


class MultifrequencyBackground:
    """Prepare a Cartesian BackgroundResult or RadialProfile for linear stability.

    Pass a validated shooting, fitting or collocation result with gamma=0, or
    a profile carrying the common potential. Profiles are converted to background
    units. Rows retain their x, y, z order and missing trailing rows are empty.
    An identically zero amplitude selects the unoccupied sector. Its reference
    energy defaults to zero independently of any placeholder in the input.

    The pair ``functions`` contains three signed amplitude interpolators and
    three functions u_i=E_i-Phi, suitable for spectrum or LamJval. The shared
    Phi includes the gravity of every occupied component. Interpolation uses
    cubic Hermite data when derivatives exist and cubic splines otherwise.
    For larger domains first extend the solution with result.to_profile.
    """

    def __init__(self, source, *, reference_energy=0.):
        if (isinstance(reference_energy, bool) or not isinstance(reference_energy, Real)
                or not np.isfinite(reference_energy)):
            raise ValueError("reference_energy must be a finite real number")
        self.polarization = "multifrequency"
        self.alpha = 0.
        profile = _as_profile(source, 0, self.polarization)
        if len(profile.betas) > 3:
            raise ValueError("Expected one to three Cartesian Proca fields")
        self.couplings = (profile.coupling, 0.)
        self.r_max = float(profile.r[-1])
        self.coupling = profile.coupling
        self.potential = _interpolator(profile.r, profile.potential, profile.potential_derivative)
        amplitudes = []
        energies = [float(reference_energy)] * 3
        occupied = []
        for i, name in enumerate("xyz"):
            if i < len(profile.betas) and np.any(profile.profiles[i]):
                occupied.append(name)
                energies[i] = float(profile.betas[i])
                df = None if profile.derivatives is None else profile.derivatives[i]
                amplitudes.append(_interpolator(profile.r, profile.profiles[i], df))
            else:
                amplitudes.append(np.zeros_like)
        self.occupied = tuple(occupied)
        self.energies = tuple(energies)
        phi = self.potential
        potentials = tuple(lambda r, e=e: e - phi(r) for e in self.energies)
        self.functions = (tuple(amplitudes), potentials)

    def spectrum(self, J, *, points, r_max=None):
        """Return full LamJval spectra, eigenvectors and diagnostics for one or more J.

        Use a Chebyshev degree of at least three. The radius defaults to the
        profile boundary in background units. Spin coupling vanishes. Pass
        occupied=self.occupied to mode_report to keep empty sectors separate.
        """
        return _full_spectrum(self, J, points, r_max)

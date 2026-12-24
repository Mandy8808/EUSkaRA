"""ENERGY AND MASS CALCULATIONS FOR RADIAL DENSITY PROFILES
The referred equations can be found at https://arxiv.org/pdf/2412.06901.
"""

import numpy as np

from scipy.integrate import quad, simpson, trapezoid
from scipy.interpolate import interp1d


def _exponent(gamma):
    # Older parameter arrays store integer exponents as floats.
    if isinstance(gamma, (float, np.floating)) and gamma.is_integer():
        gamma = int(gamma)
    if (isinstance(gamma, (bool, np.bool_)) or not isinstance(gamma, (int, np.integer))
            or gamma < 0):
        raise ValueError("gamma must be a nonnegative integer")
    return int(gamma)


## ENERGY'S EINGEVALUE
def energEng(r, sigtot, V0, gamma=0, kind='quadratic', fill_value="extrapolate"):
    """
    Calculates the energy eigenvalue (En) corresponding to the radial density profiles sigtot

    Parameters:
    - r: array-like, radial positions where `sigtot` is evaluated.
    - sigtot: array-like, density profiles as a function of `r`.
    - V0: float, value of u(r=0).
    - gamma: nonnegative integer, ell for a reduced scalar multiplet.
    - kind: string, interpolation method for `sigtot` (default is 'quadratic').

    Returns:
    - En: float, calculated energy after integration.

    Note:
    For multifrequency cases:
    sigtot = sigs[0]**2 + sigs[1]**2 + sigs[2]**2
    """

    # Ensure r and sigtot are sorted
    if not all(r[i] < r[i+1] for i in range(len(r)-1)):
        raise ValueError("Input array `r` must be strictly increasing.")

    gamma = _exponent(gamma)

    # Interpolate sigtot
    sigF = interp1d(r, sigtot, kind=kind, fill_value=fill_value)

    # Define the integrand Af(r)
    Af = lambda r: r**(2 * gamma + 1) * sigF(r)

    # Integration limits
    rmin, rmax = r[0], r[-1]

    # Perform the numerical integration
    integral_result, error = quad(Af, rmin, rmax)

    if error > 1e-5:  # Large error margin, can be adjusted
        print(f"Warning: The integral may not have converged well. Error estimate: {error}")

    # Calculate energy eingevalue (En)
    En = V0 - integral_result  # energía: (2c^2 m)/Lambda  -> Lambda=4pi m^3/Mp^2
    return En

## MASS VALUE
def massVal(r, sigtot, gamma=0, fac=4*np.pi,
            kind='quadratic', fill_value="extrapolate",
            integrationMetho='quad'):
    """Integrate radial DENSITY without squaring it again.

    Computes ``fac * integral(r**(2*(gamma+1)) * sigtot(r), dr)`` over
    [r[0], r[-1]]. No exterior tail or physical-unit conversion is inferred.

    Parameters
    ----------
    r : array-like, shape (N,)
        Finite, nonnegative, strictly increasing radial coordinates.
    sigtot : array-like, shape (N,)
        Finite, real, nonnegative density. For one amplitude s, pass abs(s)**2;
        for independent components pass sum(abs(s_j)**2). Coherent contributions
        to the same component must be summed BEFORE taking their modulus.
    gamma : nonnegative int
        Representation exponent. Use 0 for physical radial density. Use ell
        for squared reduced profiles whose physical amplitude is r**ell*s(r).
    fac : positive float
        Angular/normalization factor, normally 4*pi. Mass units are those of
        sigtot times radius**(2*gamma+3), multiplied by fac.
    kind, fill_value : interpolation settings
        Passed to interp1d for 'quad' only. Quadratic interpolation needs at
        least three samples; it need not preserve positivity between samples.
    integrationMetho : {'quad', 'simpson', 'trapz', 'trapezoid'}
        'quad' integrates interpolated density; Simpson and trapezoidal methods
        integrate weighted samples. 'trapz' remains an alias for 'trapezoid'.

    Returns
    -------
    float
        Finite-domain mass. Input arrays are not modified.

    Notes
    -----
    Density is formed BEFORE interpolation. This differs from the removed
    tools implementation, which interpolated amplitude and then squared it.
    """
    r = np.asarray(r)
    sigtot = np.asarray(sigtot)
    if (r.ndim != 1 or r.size < 2 or r.dtype.kind not in "ifu"
            or not np.isfinite(r).all() or np.any(r < 0)
            or np.any(np.diff(r.astype(float)) <= 0)):
        raise ValueError("r must contain at least two finite, nonnegative, strictly increasing radii")
    if (sigtot.shape != r.shape or sigtot.dtype.kind not in "ifu"
            or not np.isfinite(sigtot).all() or np.any(sigtot < 0)):
        raise ValueError("sigtot must be finite, real, nonnegative density matching r")
    gamma = _exponent(gamma)
    if (isinstance(fac, (bool, np.bool_)) or not isinstance(fac, (int, float, np.integer, np.floating))
            or not np.isfinite(fac) or fac <= 0):
        raise ValueError("fac must be a positive finite real scalar")
    if integrationMetho not in ("quad", "simpson", "trapz", "trapezoid"):
        raise ValueError("integrationMetho must be 'quad', 'simpson', 'trapz' or 'trapezoid'")
    r = r.astype(float)
    sigtot = sigtot.astype(float)
    power = 2 * (gamma + 1)
    if integrationMetho == 'quad':
        density = interp1d(r, sigtot, kind=kind, fill_value=fill_value)
        integral_result, error = quad(lambda radius: radius**power * density(radius), r[0], r[-1])
        if error > 1e-5:
            print(f"Warning: The integral may not have converged well. Error estimate: {error}")
    else:
        integrate = simpson if integrationMetho == 'simpson' else trapezoid
        integral_result = integrate(r**power * sigtot, x=r)
    return float(fac * integral_result)


########################################################
# IMPLEMENTATION OF THE ENERGY FUNCTIONAL
# Eqs. (11, 12, 25) # Equations (12a, 12b, 12c)
def Tf(datos, gamma, rlim=None):
    """Integrate the radial kinetic functional in background code units.

    Parameters
    ----------
    datos : tuple
        (r, sigma, unused), with real NumPy arrays r/sigma of shape (m,).
        r must increase and provide at least three samples for quadratic
        interpolation. The physical radial amplitude is s = r**gamma * sigma.
    gamma : nonnegative int
        Use ell for a reduced scalar multiplet, 1 for radial polarization.
    rlim : pair of float, optional
        Integration interval within the sampled radii; defaults to endpoints.

    Returns
    -------
    float
        2*pi * integral(r**2 * (ds/dr)**2 + gamma*(gamma+1)*s**2, dr).
        ds/dr is estimated by np.gradient before quadratic interpolation.

    Notes
    -----
    No input finiteness/convergence validation or tail extrapolation is
    performed. Interpolation/quadrature failures propagate; quadrature error
    estimates are discarded. rlim is intended as a tuple/list, not a NumPy
    array. No files or physical-unit conversion; input arrays are not modified.
    """
    # scaled variables
    gamma = _exponent(gamma)
    r, sigma, _ = datos
    r = r.astype('float64')
    sigma = sigma.astype('float64')
    sigma = r**gamma * sigma

    sigmaF = interp1d(r, sigma, kind='quadratic')
    dsigma = np.gradient(sigma, r)
    dsigmaF = interp1d(r, dsigma, kind='quadratic')

    if rlim:
        rmin, rfin = rlim
    else:
        rmin, rfin = r[0], r[-1]
    intf = lambda r: r**2 * dsigmaF(r)**2 + gamma*(gamma+1) * sigmaF(r)**2
    Tval = 4 * np.pi * quad(intf, rmin, rfin)[0]
    Tval = Tval/2
    return Tval


def Ff(datos, gamma, rlim=None):  # Fs and Fn
    """Integrate the quartic radial functional without its coupling coefficient.

    Parameters
    ----------
    datos : tuple
        (r, sigma, unused), with increasing real NumPy radius/amplitude arrays
        of shape (m,), m >= 3. Physical amplitude is s = r**gamma * sigma.
    gamma : nonnegative int
        Representation exponent as in Tf.
    rlim : pair of float, optional
        Subinterval of sampled radii, as a tuple/list; defaults to endpoints.

    Returns
    -------
    float
        pi * integral(r**2 * s**4, dr), in background code units. LambT is
        not included; EnFuncion applies the coupling separately.

    Notes
    -----
    Amplitude is quadratically interpolated BEFORE raising it to the fourth
    power. This differs from interpolating sampled density squared. No tail,
    convergence validation, physical-unit conversion or file output is added.
    Interpolation/quadrature failures propagate and error estimates are ignored.
    Input arrays are not modified.
    """
    # scaled variables
    gamma = _exponent(gamma)
    r, sigma, _ = datos
    r = r.astype('float64')
    sigma = sigma.astype('float64')
    sigma = r**gamma * sigma

    sigmaF = interp1d(r, sigma, kind='quadratic')

    if rlim:
        rmin, rfin = rlim
    else:
        rmin, rfin = r[0], r[-1]

    intf = lambda r: r**2 * sigmaF(r)**4
    Fval = 4 * np.pi * quad(intf, rmin, rfin)[0]
    Fval = Fval/4.
    return Fval


def EnFuncion(datos, arg, rlim=None):
    """Combine radial functionals using the implemented stationary identity.

    Parameters
    ----------
    datos : tuple
        (r, sigma, unused), following the array/interpolation contract of Tf/Ff.
    arg : pair
        (LambT, gamma): background coupling and representation exponent.
    rlim : pair of float, optional
        Integration interval forwarded to both functionals.

    Returns
    -------
    tuple of float
        (Enf, Tfval, Ffval), with Enf = -Tfval - 2*LambT*Ffval, in background
        code units. This is not energEng's eigenvalue or the evolution energy.

    Notes
    -----
    The identity assumes an appropriate stationary background; arbitrary
    samples are not checked for satisfying its equations or boundaries.
    Tf/Ff errors and limitations propagate. No files are written and no
    convergence, exterior-tail or physical-unit correction is performed.
    """
    LambT, gamma = arg
    Tfval = Tf(datos, gamma, rlim=rlim)
    Ffval = Ff(datos, gamma, rlim=rlim)

    Enf = - Tfval - 2 * LambT * Ffval
    return Enf, Tfval, Ffval

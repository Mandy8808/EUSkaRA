"""ASYMPTOTIC EXTENSION OF PROFILES"""
import warnings
import numpy as np
from scipy.special import hyperu
from euskara.observables import background_conserv_quant as em
from euskara.visualization import background_plots as cplot
from .profiles import profilesFromSolut

def mainExt(datos, mult=False, rmin=0, Nptos=2000, fac=1, info=False,
            met='DOP853', metExp=1, Rtol=1e-09, Atol=1e-10, deltaExt=100, indF=-160,
            xscale='linear', yscale='linear', sigfilt=1e-28):
    """
    Function to numerically solve and extend profiles.

    IMPORTANT: fac=4*np.pi give the "True" mass, but for the extention we need to used fac=1
    """

    # Solving numerically using datos
    En, Mas, rD, perfSig, perfdSig, perfU, perfdU, _, gamma = profilesFromSolut(
        datos, mult=mult, rmin=rmin, Nptos=Nptos, met=met, Rtol=Rtol, Atol=Atol, fac=fac, info=info)

    numFields = len(perfSig)

    # filtering data
    sigtot = sum([perfSig[i]**2 for i in range(numFields)])
    ind = sigtot/sigtot[0] > sigfilt
    rD = rD[ind]
    perfSig = [Sig[ind] for Sig in perfSig]
    perfdSig = [dSig[ind] for dSig in perfdSig]
    perfU = [fU[ind] for fU in perfU]
    perfdU = [dfU[ind] for dfU in perfdU]

    # Making a datosOrg matrix array
    datosOrg = np.empty((numFields, 6), dtype=object)  # Using object dtype to hold lists/arrays

    temp = [En, Mas, perfSig, perfdSig, perfU, perfdU]
    for i in range(6):
        datosOrg[:, i] = temp[i]

    # Extending profiles
    dataEx = []
    for i in range(numFields):
        Ei, Mi, sD, dsD, uD, duD = datosOrg[i]

        if not np.any(sD):  # Check if sD is all zeros
            continue  # Avoid extending a null profile

        Ext = (abs(sD[0]) * rD[-1]) + deltaExt
        Np = int(Ext / 2)

        rDnew, sDnew, dsDnew, uDnew, duDnew = extend(
            gamma=gamma, rD=rD, sD=sD, dsD=dsD, uD=uD, duD=duD,
            Ext=Ext, En=Ei, Mas=Mi, met=metExp, Np=Np, inf=info, indF=indF
        )

        if info:
            # Plotting profiles for debugging/visualization
            perf1 = [rDnew, sDnew, dsDnew, uDnew, duDnew]
            perf2 = [rD, sD, dsD, uD, duD]
            cplot.plotUsingDiscSol(perf1, perf2=perf2, xscale=xscale, yscale=yscale)

        dataEx.append([Ei, rDnew, sDnew, dsDnew, uDnew, duDnew])

    return dataEx

def extend(gamma, rD, sD, dsD, uD, duD, Ext, En=None, Mas=None,
           met=1, Np=1000, inf=False, fac=1, indF=-160):
    """
    Extend radial data by an additional segment using one of two methods.

    Parameters:
    - rD: Radial data (initial).
    - sD: Profile data for the initial segment.
    - dsD: Derivative of profile data for the initial segment.
    - uD: Another data set to extend.
    - duD: Derivative of uD.
    - Ext: Length to extend the radial data.
    - En: Energy in the exterior vacuum gauge.
    - Mas: Common monopole N/(4*pi) for all components.
    - met: Method selector (1 for Met1, 2 for Met2).
    - Np: Number of points for the extension.
    - inf: Information flag to control verbosity (for Met2).

    Returns:
    - rDnew: Extended radial data.
    - sDnew: Extended profile data.
    - dsDnew: Extended derivative of profile data.
    - uDnew: Extended data.
    - duDnew: Extended derivative of uD.

    IMPORTANT: fac=4*np.pi give the "True" mass, but for the extention we need to used fac=1
    """

    gamma = em._exponent(gamma)
    if met not in (1, 2):
        raise ValueError("Expected met=1 or 2")
    if En is None or Mas is None:
        warnings.warn("En and Mas are not provided. We computed them from the field profile.\n IMPORTANT: for multifrequency, this procedure is not correct.")

        sigtot = sD**2
        V0 = uD[0]

        # Compute `En` and `Mas`
        if En is None:
            En = em.energEng(rD, sigtot, V0, gamma=gamma, kind='quadratic', fill_value="extrapolate")
        if Mas is None:
            Mas = em.massVal(rD, sigtot, gamma=gamma, fac=fac, kind='quadratic', fill_value="extrapolate")

    method = extend_Met2 if met == 2 else extend_Met1
    options = dict(info=inf) if met == 2 else {}
    return method(En, Mas, rD[:indF], sD[:indF], dsD[:indF], uD[:indF],
                  duD[:indF], Ext, Np=Np, gamma=gamma, **options)


def _decay(r, field, B, gamma):
    """Infer k from two samples of r**(1+gamma)*f, including the radial step."""
    if len(r) < 2 or len(field) != len(r):
        raise ValueError("Need at least two aligned tail samples")
    a, b = r[-2:]
    x, y = field[-2:]
    if (not np.isfinite([a, b, x, y, B]).all() or not 0 < a < b or B < 0
            or x == 0 or y == 0 or np.signbit(x) != np.signbit(y)):
        raise ValueError("Use increasing positive radii and nonzero samples after the last node")
    log_step = np.log1p((b-a)/a)
    slope = (np.log(abs(x))-np.log(abs(y))-(1+gamma)*log_step)/(b-a)
    # k^2 - slope*k - (B/2)*log(b/a)/(b-a) = 0 for the Coulomb power.
    k = (slope + np.sqrt(slope*slope + 2*B*log_step/(b-a)))/2
    if not np.isfinite(k) or k <= 0:
        raise ValueError("The chosen samples do not yield a decaying tail")
    return k


def sParam(r, S, B=0):
    """Return C, k for S=C*exp(-k*r)*r**(B/(2*k)-1) from two samples."""
    k = _decay(r, S, B, 0)
    return S[-1]*np.exp(k*r[-1] + (1-B/(2*k))*np.log(r[-1])), k


def _anchored_tail(r, value, k, power):
    """Evaluate the signed tail from its match value without a large prefactor."""
    field = value*np.exp(-k*(r-r[0]) + power*np.log(r/r[0]))
    return field, field*(power/r-k)


def Asy_uProf(r, A, B):
    """
    Computes the asymptotic potential profile: U = A + B/r and its derivative dy.

    Parameters:
        r (float or np.ndarray): Radial coordinate (must be nonzero).
        A (float): Constant term (eingenvalue of the energy).
        B (float): Mass of the configuration.

    Returns:
        tuple: (y, dy), where
            - y  = A + B/r
            - dy = derivative of y with respect to r
    """
    # Avoid division by zero
    if np.any(r == 0):
        raise ValueError("r must be nonzero to avoid division by zero.")

    # Compute y and dy
    y = A + B/r
    dy = -B/r**2

    return y, dy

def Asy_sProf(r, C, k):
    """
    Computes the asymptotic field profile: sigma = C*exp(-k*r)/r and its derivative dy.

    Parameters:
        r (float or np.ndarray): Radial coordinate (must be nonzero).
        C (float): Scaling constant.
        k (float): Decay/growth rate.

    Returns:
        tuple: (y, dy), where
            - y  = C * exp(-k*r) / r
            - dy = derivative of y with respect to r
    """
    # Avoid division by zero
    if np.any(r == 0):
        raise ValueError("r must be nonzero to avoid division by zero.")

    # Compute y and dy
    exp_term = np.exp(-k * r)
    y = C * exp_term / r
    dy = -(C * exp_term * (1 + k * r)) / r**2

    return y, dy

def Asy_sProf_v2(r, C, En, M):
    """
    Computes a modified decaying exponential function with an additional power-law factor.

    Parameters:
    - r: float or np.array, radial coordinate (must be > 0 to avoid division errors)
    - C: float, amplitude constant
    - En: float, strictly negative bound-state energy
    - M: float, mass parameter

    Returns:
    - y: computed function value
    - dy: first derivative
    """
    if not np.isfinite(En) or En >= 0:
        raise ValueError("A bound state requires strictly negative energy")

    if np.any(r <= 0):
        raise ValueError("r must be strictly positive to prevent division errors.")

    # Compute y and dy
    k = np.sqrt(-En)
    exp_factor = np.exp(-k * r)
    power_factor = np.power(r, 1 - M/(2 * k))
    power_factor_derivada = np.power(r, -2 + M/(2 * k))

    y = C * exp_factor / power_factor
    dy = C * exp_factor * power_factor_derivada * (M - 2*k*(1 + k*r))/(2*k)
    return y, dy

def _append_tail(En, Mas, rD, sD, dsD, uD, duD, Ext, Np, k, power):
    if (not np.isfinite([En, Mas, Ext, k, power]).all() or Ext <= 0 or Np < 2
            or not len(rD) or rD[-1] <= 0 or sD[-1] == 0):
        raise ValueError("Invalid extension or zero field at the matching radius")
    rad = np.linspace(rD[-1], rD[-1]+Ext, Np)
    field, slope = _anchored_tail(rad, sD[-1], k, power)
    u, du = Asy_uProf(rad, En, Mas)
    return tuple(np.concatenate((old[:-1], new)) for old, new in
                 zip((rD, sD, dsD, uD, duD), (rad, field, slope, u, du)))


def extend_Met1(En, Mas, rD, sD, dsD, uD, duD, Ext, Np=1000, *, gamma=0):
    """Append a local exponential tail fitted to the last two nonzero samples."""
    k = _decay(rD, sD, 0, gamma)
    return _append_tail(En, Mas, rD, sD, dsD, uD, duD, Ext, Np, k, -1-gamma)


def extend_Met2(En, Mas, rD, sD, dsD, uD, duD, Ext, Np=1000, info=False, *, gamma=0):
    """Append the Coulomb tail using the same bound energy for shape and amplitude."""
    if not np.isfinite(En) or En >= 0 or Mas < 0:
        raise ValueError("Coulomb extension requires E < 0 and N >= 0")
    k = np.sqrt(-En)
    if info:
        print("En =", En, "k =", k)
    return _append_tail(En, Mas, rD, sD, dsD, uD, duD, Ext, Np, k, Mas/(2*k)-1-gamma)


def _inward_tail(r, value, k, power, gamma):
    """Evaluate the same recessive Coulomb branch when hyperu loses range.

    With x=k*r and D=d log|f|/dx, the Riccati equation is stable inwards.
    Start beyond the last significant sample so that errors in the outer
    slope decay before the sampled interval. Never integrate past a pole.
    """
    from scipy.integrate import solve_ivp

    x = k*r
    eta = power+gamma+1
    # Avoid integrating arbitrarily long grids once the physical field is
    # below double precision. Check the actual attenuation before truncating.
    stop = min(x[-1], x[0]+1000+6*(abs(eta)+gamma))
    start = stop+50

    def rhs(t, y):
        slope = y[1]
        return slope, 1-2*eta/t-2*(gamma+1)*slope/t-slope**2

    sol = solve_ivp(rhs, (start, x[0]), [0., -1+power/start], method="DOP853",
                    dense_output=True, rtol=2e-12, atol=1e-13)
    if not sol.success:
        raise ValueError("Choose a later match, beyond the last exterior node")
    log_f, slope = sol.sol(np.minimum(x, stop))
    if (not np.isfinite([log_f, slope]).all()
            or np.any(slope+gamma/np.minimum(x, stop) >= 0)):
        raise ValueError("Choose a decaying Coulomb tail beyond the final turning point")
    if stop < x[-1] and log_f[-1]-log_f[0]+gamma*np.log(stop/x[0]) > -750:
        raise ValueError("Unresolved asymptotic range")
    field = value*np.exp(log_f-log_f[0])
    field[x > stop] = 0.
    return field, field*k*slope, k*slope[0]


def _coulomb_tail(r, value, k, power, gamma):
    """Decaying vacuum solution, normalized at r[0] using Tricomi's U."""
    z = 2*k*r
    b = 2+2*gamma
    u = hyperu(-power, b, z)
    # dU(a,b,z)/dz = -a U(a+1,b+1,z). Retain the exponential as a ratio.
    du = power*hyperu(1-power, b+1, z)
    if (not np.isfinite(u).all() or not np.isfinite(du).all() or np.any(u <= 0)):
        return _inward_tail(r, value, k, power, gamma)
    rate = k*(2*du/u-1)
    if not np.isfinite(rate).all() or np.any(rate + gamma/r >= 0):
        raise ValueError("Choose a decaying Coulomb tail beyond the final turning point")
    field = value*np.exp(-k*(r-r[0]) + np.log(u)-np.log(u[0]))
    return field, field*rate, rate[0]


def _extend_result(result, outer_radius, match_radius, tail_points, mass_rtol):
    """Blend a resolved numerical solution into its exterior monopole in background units."""
    from .diagnostics import particle_numbers, audit_nodes

    r = result.r
    if match_radius is None:
        match_radius = .72*r[-1]
    if (not np.isfinite([match_radius, outer_radius, mass_rtol]).all()
            or not 0 < match_radius < r[-1] < outer_radius
            or not isinstance(tail_points, (int, np.integer)) or tail_points < 2
            or mass_rtol <= 0):
        raise ValueError("Require 0 < match_radius < R < outer_radius, positive tolerance and >=2 points")
    i = int(np.searchsorted(r, match_radius))
    # A user-supplied decimal can differ from a mesh point by one ULP.
    if i and np.isclose(r[i-1], match_radius, rtol=4*np.finfo(float).eps, atol=0):
        i -= 1
    j = (i+len(r)-1)//2
    if i < 2 or j-i < 2:
        raise ValueError("Insufficient grid points for a tail overlap")
    a, b = r[i], r[j]
    radius = np.r_[r, np.linspace(r[-1], outer_radius, tail_points+1)[1:]]
    x = radius[i:]
    t = np.clip((x-a)/(b-a), 0., 1.)
    weight = t*t*(3-2*t)
    dweight = 6*t*(1-t)/(b-a)

    def blend(y, dy, analytic, derivative):
        # The derivative includes the derivative of the switching function.
        m = j-i
        tail = analytic.copy()
        dtail = derivative.copy()
        diff = analytic[:m] - y[i:j]
        tail[:m] = y[i:j] + weight[:m]*diff
        dtail[:m] = (dy[i:j] + weight[:m]*(derivative[:m]-dy[i:j])
                     + dweight[:m]*diff)
        return np.r_[y[:i], tail], np.r_[dy[:i], dtail]

    B = result.total_particles/(4*np.pi)
    v, dv = blend(result.potential, result.potential_derivative, -B/x, B/x**2)
    fields = np.zeros((len(result.energies), len(radius)))
    slopes = np.zeros_like(fields)
    mismatch = []
    for n, (f, df, E, roots) in enumerate(zip(result.profiles, result.derivatives,
                                               result.energies, result.node_radii)):
        if not np.any(f):
            mismatch.append(0.)
            continue
        if E >= 0 or f[i] == 0 or (len(roots) and a <= roots[-1]):
            raise ValueError("Match each bound component after its last node, with E < 0")
        k = np.sqrt(-E)
        power = B/(2*k)-1-result.gamma
        exterior, derivative, rate = _coulomb_tail(x, f[i], k, power, result.gamma)
        error = abs(df[i]/f[i] - rate)/k
        if error > .1 or df[i]/f[i]+result.gamma/a >= 0:
            raise ValueError("Unresolved decaying tail. Change the match radius or solve on a larger domain")
        mismatch.append(float(error))
        fields[n], slopes[n] = blend(f, df, exterior, derivative)
        if np.any(np.sign(f[i])*fields[n, i:] < 0):
            raise ValueError("The matched tail introduced a sign change")

    audit_nodes(radius, fields if result.ell is None else fields*radius**result.ell,
                result.expected_nodes)
    before = result.particle_numbers
    after = particle_numbers(radius, fields, result.gamma)
    if not np.allclose(after, before, rtol=mass_rtol, atol=0):
        raise ValueError(f"Tail changes particle numbers beyond mass_rtol={mass_rtol}: {after-before}")
    diagnostics = dict(match_radius=float(a), blend_end=float(b), outer_radius=float(outer_radius),
                       slope_error=mismatch, delta_N=(after-before).tolist())
    return radius, fields, slopes, v, dv, diagnostics



__all__ = ['mainExt', 'extend', 'sParam', 'Asy_uProf', 'Asy_sProf', 'Asy_sProf_v2', 'extend_Met1', 'extend_Met2']

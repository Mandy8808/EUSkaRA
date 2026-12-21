"""BACKGROUND PROFILES API"""
import numpy as np
from scipy.integrate import solve_ivp
from euskara.observables import background_conserv_quant as em
from .systems import systemMultifrequency, _check_integration

def profilesFromSolut(datos, mult=False, rmin=0, fac=4*np.pi, Nptos=2000, info=False,
                      met='DOP853', Rtol=1e-09, Atol=1e-10):  # 'RK45'
    """
    Generates discrete profiles from a numerical solution.

    Parameters:
    -----------
    datos : tuple
        For mult=False: (f0, rmax, gamma, LambT, nodes, unused,
        met, Rtol, Atol, u0). These embedded integration settings override
        the corresponding keyword defaults. For mult=True:
        ``(*u0, rmax, f0, nodes, LambT)``, with one u0 and f0 per field.
    mult : bool, optional
        Indicates whether it involves multiple fields (default `False`).
    rmin : float, optional
        Minimum integration radius (default `0`).
    Nptos : int, optional
        Number of points in the discretization (default `2000`).
    info : bool, optional
        If `True`, prints the mass and energy values.

    Returns:
    --------
    tuple
        (energy, mass, r, profiles_f, profiles_df, profiles_u, profiles_du,
        LambT, gamma). Profile groups are lists of one-dimensional arrays,
        one per field, aligned with r. Successful integration gives Nptos
        radii. Incomplete or nonfinite integrations raise RuntimeError.
        energy and mass are lists. Each mass entry integrates the same total
        density sum(f_i**2), weighted by r**(2*(gamma+1)); entries are not
        individual component masses. For mult=True, gamma is fixed to zero.

    Notes
    -----
    Integrates the supplied central values; it does not perform shooting or
    verify the outer boundary conditions. No files are written. The returned
    u profile is the background variable used by the radial equations, not
    automatically the gravitational potential phi of a dynamical run.
    """

    # Extracting data
    if mult:
        LambT, nodes, f0 = datos[-1], datos[-2], datos[-3]
        numFields = len(nodes)
        u0, rmax = datos[:numFields], datos[numFields]
        gamma = 0
    else:
        f0, rmax, gamma, LambT, nodes, _, met, Rtol, Atol, u0 = datos
        numFields = 1

    # Initial conditions setup
    V0 = np.zeros(4 * numFields)
    V0[:2 * numFields:2] = f0
    V0[2 * numFields::2] = u0

    rspan = np.linspace(rmin, rmax, Nptos)
    arg = [numFields, LambT, gamma]

    sol = solve_ivp(systemMultifrequency, [rmin, rmax], V0, t_eval=rspan,
                     args=[arg], method=met, rtol=Rtol, atol=Atol)

    _check_integration(sol, rmax)

    # Extracting profiles
    perfSig = [sol.y[i] for i in range(0, 2 * numFields, 2)]
    perfdSig = [sol.y[i] for i in range(1, 2 * numFields, 2)]
    perfU = [sol.y[i] for i in range(2 * numFields, 4 * numFields, 2)]
    perfdU = [sol.y[i] for i in range(2 * numFields + 1, 4 * numFields, 2)]

    # Computing energy and mass
    rD = sol.t
    sigtot = sum([perfSig[i]**2 for i in range(numFields)])
    energy, mass = [], []
    for V0, sig in zip(V0[2 * numFields::2], perfSig):
        En = em.energEng(rD, sigtot, V0, gamma=gamma, kind='quadratic', fill_value="extrapolate")
        Mas = em.massVal(rD, sigtot, gamma=gamma, fac=fac, kind='quadratic', fill_value="extrapolate")
        energy.append(En)
        mass.append(Mas)

    if info:
        print(f"Mass values: {mass}")
        print(f"Eigenvalues of energy: {energy}")

    return energy, mass, rD, perfSig, perfdSig, perfU, perfdU, LambT, gamma

__all__ = ['profilesFromSolut']

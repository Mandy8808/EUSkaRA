"""MULTIFREQUENCY FITTING METHODOLOGY"""
import numpy as np
from scipy.integrate import solve_ivp

def fitting(syst, V0, indck, indXc, BCind, inddXc, limit, argf=None, info=False,
            tol=1e-14, met='RK45', Rtol=1e-07, Atol=1e-8, npt=100, klim=500,
            active=None):
    """Fit central values using an augmented ODE sensitivity system.

    Parameters
    ----------
    syst : callable
        Right-hand side syst(r, y, argf), returning a state-length derivative.
        The augmented state contains physical variables followed by sensitivity
        blocks for the unknown central values.
    V0 : array-like, shape (n,)
        Initial augmented state and guesses, copied into a float64 array.
    indck : boolean sequence, shape (n,)
        Mask selecting unknown central values in V0.
    indXc : boolean sequence, shape (n,)
        Mask selecting the variables constrained at the outer boundary.
    BCind : array-like
        Boundary targets, one per selected indXc variable.
    inddXc : boolean sequence, shape (n,)
        Mask selecting sensitivities for those equations/unknowns. Selected values
        reshape to (number of boundary equations, number of unknowns), then the
        matrix is transposed for the correction system.
    limit : pair of float
        (rmin, rmax), requested integration interval, not an iteration limit.
    argf : object, optional
        Third argument passed unchanged to syst.
    info : bool
        Enable correction-system diagnostics. Stop messages print regardless.
    tol : float
        Absolute tolerance on every selected boundary residual.
    met, Rtol, Atol : integration settings
        Method and local ODE error tolerances for solve_ivp.
    npt : int
        Requested uniform radial samples, including both endpoints.
    klim : int
        Iteration stop index; exhaustion does not raise or return a status flag.
    active : boolean sequence, optional
        One entry per selected unknown and boundary equation, in their shared
        order. Inactive unknowns are set to zero. Their physical fields must be
        identically zero in the supplied initial state. None solves the full system.

    Returns
    -------
    numpy.ndarray, shape (n,)
        Updated full initial state V0, including sensitivity seeds. A return
        alone does not establish convergence or successful integration.

    Raises
    ------
    ValueError
        Invalid active mask, or mismatched boundary/unknown count when it is used.
    numpy.linalg.LinAlgError
        Singular correction matrix; linear-algebra failures propagate.

    Notes
    -----
    All radii, states and targets use the supplied system's code units; no physical
    conversion is applied. No files are written. Unresolved audit R2:
    solve_ivp.success and final-radius coverage are not checked. The last available
    point can be accepted as the outer boundary after a failed integration.
    Independently verify coverage and residuals before using a returned background.

    For three physical variables and two unknowns, sensitivity blocks follow the
    physical state. A mask-layout example (not a converged numerical solution)::

        V0 = [x1_0, c1, c2, dx1_c1, dx2_c1, dx3_c1, dx1_c2, dx2_c2, dx3_c2]
        indck = [False, True, True, False, False, False, False, False, False]
        indXc = [True, True, False, False, False, False, False, False, False]
        inddXc = [False, False, False, True, True, False, True, True, False]
    """

    # discrete points
    rmin, rmax = limit
    rspan = np.linspace(rmin, rmax, npt)
    V0 = np.array(V0, dtype='float64')
    active = _active_mask(active, int(np.sum(indck)))
    if active is not None:
        if np.sum(indXc) != active.size:
            raise ValueError("active requires one boundary equation per unknown.")
        seeds = V0[indck].copy()
        seeds[~active] = 0.0
        V0[indck] = seeds

    k = 0
    while True:
        sol = solve_ivp(syst, [rmin, rmax], V0, t_eval=rspan, args=[argf], method=met, rtol=Rtol, atol=Atol)

        Xbc = (sol.y[indXc])[:,-1]
        if np.all(np.abs(Xbc-BCind)<tol):
            print('Error', np.abs(Xbc-BCind), 'k', k, 'ck', V0[indck])
            break
        else:
            temp = (sol.y[inddXc])[:,-1]
            # notar que es necesario la traspuesta para realizar el producto de la forma adecuada: e.g. dx1*c1+dx2*c2 ...
            dXc = np.transpose(temp.reshape((np.sum(indXc), np.sum(indck))))
            arg = [dXc, Xbc, BCind, V0[indck]]
            ck = algebSyst(arg, active=active, info=info)

        V0[indck] = ck

        if k==klim:
            print('Stop', np.abs(Xbc-BCind), 'k', k, 'ck', V0[indck])
            break
        k += 1
    return V0

def _active_mask(active, size):
    if active is None:
        return None
    mask = np.asarray(active)
    if mask.dtype != np.dtype(bool) or mask.shape != (size,):
        raise ValueError("active must be a boolean mask with one entry per unknown.")
    return mask.copy()


def algebSyst(arg, active=None, info=False):
    """
    Solve the boundary correction system (equation 22 of 2208.13221v1).

    active selects corresponding rows and columns for active fields. Inactive
    unknowns are zero. None solves the full system, even when its right-hand
    side contains zeros. The mask must describe structurally inactive fields,
    not zeros caused by cancellation in the right-hand side.
    """
    dXc, Xbc, Xb, ck = arg

    MI = np.array(dXc, dtype='float64')
    ck = np.asarray(ck, dtype=float)
    if ck.ndim != 1 or MI.shape != (ck.size, ck.size):
        raise ValueError("The correction matrix must be square with one row per unknown.")
    MD = MI @ ck - (np.asarray(Xbc, dtype=float) - np.asarray(Xb, dtype=float))
    if MD.shape != ck.shape:
        raise ValueError("Boundary values must have one entry per unknown.")
    active = _active_mask(active, ck.size)

    if active is not None:
        ck1 = np.zeros(ck.size)
        if np.any(active):
            ck1[active] = np.linalg.solve(MI[np.ix_(active, active)], MD[active])
    else:
        ck1 = np.linalg.solve(MI, MD)

    if info:
        temp = np.allclose(np.dot(MI, ck1), MD)
        print(temp)

    return ck1

__all__ = ['fitting', 'algebSyst']

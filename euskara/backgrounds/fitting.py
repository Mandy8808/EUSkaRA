"""MULTIFREQUENCY FITTING METHODOLOGY"""
import numpy as np
from scipy.integrate import solve_ivp
from .systems import _check_integration

def fitting(syst, V0, indck, indXc, BCind, inddXc, limit, argf=None, info=False,
            tol=1e-14, met='RK45', Rtol=1e-07, Atol=1e-8, npt=100, klim=500,
            active=None, *, residual_rtol=0., history=None):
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
        Print the residual and condition number at each iteration.
    tol : float
        Absolute tolerance on every selected boundary residual.
    met, Rtol, Atol : integration settings
        Method and local ODE error tolerances for solve_ivp.
    npt : int
        Requested uniform radial samples, including both endpoints.
    klim : int
        Maximum number of Newton updates.
    residual_rtol : float
        Add this fraction of the absolute boundary target to tol.
    history : list, optional
        Append residuals, condition numbers, radius and accepted damping factors.
    active : boolean sequence, optional
        One entry per selected unknown and boundary equation, in their shared
        order. Inactive unknowns are set to zero. Their physical fields must be
        identically zero in the supplied initial state. None solves the full system.

    Returns
    -------
    numpy.ndarray, shape (n,)
        Full initial state including seeds, checked against every boundary target.

    Raises
    ------
    ValueError
        Invalid active mask, or mismatched boundary/unknown count when it is used.
    RuntimeError
        Failed integration, stagnation or iteration exhaustion.
    numpy.linalg.LinAlgError
        Singular correction matrix; linear-algebra failures propagate.

    Notes
    -----
    All radii, states and targets use the supplied system's code units; no physical
    conversion is applied. No files are written.

    For three physical variables and two unknowns, sensitivity blocks follow the
    physical state. A mask-layout example (not a converged numerical solution)::

        V0 = [x1_0, c1, c2, dx1_c1, dx2_c1, dx3_c1, dx1_c2, dx2_c2, dx3_c2]
        indck = [False, True, True, False, False, False, False, False, False]
        indXc = [True, True, False, False, False, False, False, False, False]
        inddXc = [False, False, False, True, True, False, True, True, False]
    """

    rmin, rmax = limit
    if not (np.isfinite([rmin, rmax, tol, residual_rtol]).all() and rmax > rmin
            and tol > 0 and residual_rtol >= 0 and npt >= 2 and klim >= 0):
        raise ValueError("Invalid radial interval, tolerance or iteration budget")
    grid = np.linspace(rmin, rmax, npt)
    state = np.array(V0, dtype=float, copy=True)
    mask = _active_mask(active, int(np.sum(indck)))
    if mask is None:
        mask = np.ones(int(np.sum(indck)), dtype=bool)
    n = len(mask)
    selectors = [np.asarray(index) for index in (indck, indXc, inddXc)]
    if (state.ndim != 1 or n == 0 or not np.isfinite(state).all()
            or any(a.dtype != bool or a.shape != state.shape for a in selectors)
            or np.sum(indXc) != n or np.sum(inddXc) != n*n):
        raise ValueError("Expected boolean state masks selecting n unknowns, n boundaries and n² sensitivities")
    target = np.atleast_1d(np.asarray(BCind, dtype=float))
    if target.shape != (n,) or not np.isfinite(target).all():
        raise ValueError("One finite target per boundary equation is required")
    state[indck] = np.where(mask, state[indck], 0.)
    scale = tol + residual_rtol * np.abs(target)

    def evaluate(candidate):
        sol = solve_ivp(syst, (rmin, rmax), candidate, t_eval=grid,
                        args=(argf,), method=met, rtol=Rtol, atol=Atol)
        _check_integration(sol, rmax)
        residual = sol.y[indXc, -1] - target
        jac = sol.y[inddXc, -1].reshape(n, n).T
        return residual, jac, float(np.max(np.abs(residual) / scale))

    residual, jac, norm = evaluate(state)
    for k in range(klim + 1):
        block = jac[np.ix_(mask, mask)]
        condition = float(np.linalg.cond(block)) if block.size else 1.
        entry = dict(iteration=k, residual=float(np.max(abs(residual))),
                     condition=condition, radius=float(rmax))
        if history is not None:
            history.append(entry)
        if info:
            print(entry)
        if norm <= 1:
            return state
        if k == klim:
            raise RuntimeError(f"Newton iteration limit at r={rmax}. Residual {residual}")
        if not np.isfinite(condition) or condition >= 1 / np.finfo(float).eps:
            raise np.linalg.LinAlgError(f"Singular sensitivity matrix at r={rmax}")
        step = np.zeros(n)
        step[mask] = np.linalg.solve(block, -residual[mask])
        # Backtrack if the full Newton step leaves the finite integration domain.
        for half in range(14):
            candidate = state.copy()
            candidate[indck] += step / (2**half)
            if np.array_equal(candidate, state):
                break
            if not np.isfinite(candidate).all():
                continue
            try:
                trial = evaluate(candidate)
            except RuntimeError:
                continue
            if trial[2] < norm:
                state = candidate
                residual, jac, norm = trial
                entry['damping'] = 2.**(-half)
                break
        else:
            raise RuntimeError(f"Newton line search failed at r={rmax}. Residual {residual}")
        if 'damping' not in entry:
            raise RuntimeError(f"Newton stagnated at r={rmax}. Residual {residual}")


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

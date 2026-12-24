"""Three complementary algorithms for stationary radial backgrounds."""
from .collocation import collocation
from .fitting import fitting
from .result import BackgroundResult, _settings
from .shooting import shooting, _bracket
from .ell_boson import ell_boson, normalize_ell_boson


def MultFreq_solveG2(Ini0, numFields, Uintrs, rmax, rmin=0, LambT=0, gamma=0, nodos=None,
                     met='RK45', Rtol=1e-09, Atol=1e-10, lim=1e-14, info=False,
                     klim=500, outval=13, delta=0.4, part=None, inv=False):
    """
    Shoot central background potentials by matching radial node events.

    Parameters
    ----------
    Ini0 : sequence, length 3*numFields
        Interleaved central amplitudes/derivatives (f_i, df_i), followed by
        numFields potential derivatives. Central potentials are trial unknowns.
    numFields : int
        Number of radial fields.
    Uintrs : sequence, shape (numFields, 2)
        Initial brackets for each central background potential u_i(0).
    rmax, rmin : float
        Requested outer and inner radii in background code units.
    LambT, gamma : float
        Radial coupling and representation exponent; gamma must be zero for
        multiple fields. These are not automatically evolution normalizations.
    nodos : sequence of int, optional
        Requested node count per field; defaults to all zero.
    met, Rtol, Atol : integration settings
        Method and local error tolerances passed to solve_ivp.
    lim : float
        Bracket half-width threshold, not a boundary residual tolerance.
    info : bool
        Print event diagnostics for each trial.
    klim, outval : int
        Maximum trials and threshold for repeated bracket refinements.
    delta : float
        Bracket expansion after reaching lim.
    part : pair of int, optional
        Event component and potential component to adjust explicitly.
    inv : bool
        Reverse the interval-selection heuristic passed to freq_shoot.

    Returns
    -------
    tuple or None
        (central_potentials, selected_radius, node_event_radii), with one
        potential and event array per field; None on iteration exhaustion.
        The selected radius is event-derived, not proof of reaching rmax.

    Raises
    ------
    ValueError
        Inconsistent input lengths or nonzero gamma for multiple fields.

    Notes
    -----
    A pair of events is created for each active field. Exceeding an event
    count stops a trial before divergence. On bracket exhaustion this low-level
    API returns the best event radius. Use shooting for explicit status.
    """
    if nodos is None:
        nodos = [0]*numFields
    nodes = _settings(nodos, numFields, rmax, 5, lim, gamma, LambT)
    u, trial, roots, history, matched = _bracket(
        Ini0, Uintrs, nodes, rmin, rmax, LambT, gamma, met, Rtol, Atol,
        lim, klim, outval, delta, part=part, inv=inv, info=info)
    if not matched and len(history) == klim:
        return None
    return u, float(trial.t[-1]), roots


def MultFreq_solveG2_vO(Ini0, Uintrs, rmax, rmin=0, LambT=1, nodos=None,
                     met='RK45', Rtol=1e-09, Atol=1e-10, lim=1e-6, info=False,
                     klim=500, outval=13, delta=0.4): #'DOP853''LSODA'
    """Three-component entry point using the same active-field event logic."""
    return MultFreq_solveG2(Ini0, 3, Uintrs, rmax, rmin, LambT, nodos=nodos,
                            met=met, Rtol=Rtol, Atol=Atol, lim=lim, info=info,
                            klim=klim, outval=outval, delta=delta)


__all__ = ["BackgroundResult", "collocation", "fitting", "shooting", "ell_boson",
           "normalize_ell_boson", "MultFreq_solveG2", "MultFreq_solveG2_vO"]

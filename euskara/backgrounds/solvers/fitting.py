"""High-level sensitivity fitting with analytic initial tangent vectors."""
import numpy as np
from scipy.integrate import solve_ivp

from ..fitting import fitting as _newton
from ..systems import systemMultFreqTot, _check_integration
from .result import _from_ivp, _settings


def fitting(initial=None, *, amplitudes=None, potentials=None, nodes=None, r_max=None,
            Lambda=None, gamma=None, tol=1e-10, points=2001, max_iter=40,
            rtol=1e-12, atol=1e-14, method="DOP853", radii=None):
    """Refine central effective potentials by damped sensitivity Newton updates.

    Supply a BackgroundResult or independent amplitudes, potentials u_i(0),
    node counts and r_max. Optional increasing radii precede the final solve.
    Zero central amplitudes with regular derivatives mark inactive fields.
    The boundary target is f_i(R)=0. A failed stage raises an exception.
    """
    if initial is not None:
        if amplitudes is not None or potentials is not None:
            raise ValueError("Choose initial or explicit amplitudes and potentials")
        amplitudes, potentials = initial.central_amplitudes, initial.central_potentials
        nodes = initial.expected_nodes if nodes is None else nodes
        gamma = initial.gamma if gamma is None else gamma
        Lambda = initial.Lambda if Lambda is None else Lambda
        r_max = initial.r[-1] if r_max is None else r_max
    if any(v is None for v in (amplitudes, potentials, nodes, r_max)):
        raise ValueError("Missing amplitudes, potentials, nodes or r_max")
    gamma = 0 if gamma is None else gamma
    Lambda = 0. if Lambda is None else Lambda
    a, u = (np.atleast_1d(np.asarray(v, dtype=float)) for v in (amplitudes, potentials))
    n = len(a)
    nodes = _settings(nodes, n, r_max, points, tol, gamma, Lambda)
    if a.shape != (n,) or u.shape != a.shape or not np.any(a):
        raise ValueError("Need one potential per amplitude and at least one active field")
    stages = np.array([*([] if radii is None else radii), r_max], dtype=float)
    if (not np.isfinite(stages).all() or stages[0] <= 0 or np.any(np.diff(stages) <= 0)):
        raise ValueError("Intermediate radii must be positive, increasing and below r_max")
    seeds = np.zeros((n+1, 4*n))
    seeds[0, :2*n:2] = a
    seeds[0, 2*n::2] = u
    seeds[1:, 2*n::2] = np.eye(n)
    unknown, boundary, sensitivity = (np.zeros_like(seeds, dtype=bool) for _ in range(3))
    unknown[0, 2*n::2] = True
    boundary[0, :2*n:2] = True
    sensitivity[1:, :2*n:2] = True
    state = seeds.ravel()
    arg = [n, Lambda, gamma]
    history = []
    for radius in stages:
        state = _newton(systemMultFreqTot, state, unknown.ravel(), boundary.ravel(),
                        np.zeros(n), sensitivity.ravel(), [0., radius], argf=arg,
                        active=a != 0, tol=tol, met=method, Rtol=rtol, Atol=atol,
                        klim=max_iter, history=history)
        # Reuse the same augmented system and tolerances when sampling the profile.
        trial = solve_ivp(systemMultFreqTot, (0., radius), state, args=(arg,), method=method,
                          rtol=rtol, atol=atol, t_eval=np.linspace(0, radius, points))
        _check_integration(trial, radius)
        residual = float(max(abs(trial.y[:2*n:2, -1])))
        if residual > tol:
            raise RuntimeError(f"Resampled boundary residual {residual} exceeds tolerance")
        result = _from_ivp("fitting", trial.t, trial.y[:4*n], nodes, Lambda, gamma,
                           dict(boundary=residual), history, "Newton boundary targets reached")
    return result


__all__ = ["fitting"]

"""Event-driven bisection of the central effective potentials."""
import numpy as np
from scipy.integrate import solve_ivp

from ..systems import systemMultifrequency
from .result import _from_ivp, _settings


def _crossing(index, count):
    def event(r, y, arg):
        return y[index]
    event.terminal = int(count)
    return event


def _bracket(ini, brackets, nodes, start, end, coupling, gamma, method, rtol, atol,
             tol, budget, restarts, delta, part=None, inv=False, info=False):
    """Stop each trial at the first excess node or turning point of an active field."""
    n = len(nodes)
    bounds = np.array(brackets, dtype=float, copy=True)
    ini = np.asarray(ini, dtype=float)
    if (ini.shape != (3*n,) or bounds.shape != (n, 2) or not np.isfinite(ini).all()
            or not np.isfinite(bounds).all() or np.any(bounds[:, 0] > bounds[:, 1])
            or not 0 <= start < end or delta < 0 or budget <= 0):
        raise ValueError("Invalid central data, brackets, radial domain or iteration budget")
    active = np.flatnonzero(np.any(ini[:2*n].reshape(-1, 2) != 0, axis=1))
    if not len(active) or any(nodes[i] for i in range(n) if i not in active):
        raise ValueError("Require active fields and zero nodes for inactive fields")
    if part is not None and (len(part) != 2 or any(i not in active for i in part)):
        raise ValueError("part must refer to an active event and an active potential")
    # Keep physical indices even when inactive components occur between active fields.
    events, owners = [], []
    for i in active:
        if part is not None and i != part[0]:
            continue
        for offset in (0, 1):
            # The derivative vanishes once at the regular origin.
            count = nodes[i] + 1 + int(offset == 1 and ini[2*i+1] == 0)
            events.append(_crossing(2*i+offset, count))
            owners.append((i, offset))

    # A growing trial may diverge before another zero can be detected.
    level = max(80., 8*np.max(abs(ini[:2*n:2])))
    def runaway(r, y, arg):
        return level - np.max(abs(y[:2*n:2]))
    runaway.terminal = True
    state = np.zeros(4*n)
    state[:2*n] = ini[:2*n]
    state[2*n+1::2] = ini[2*n:]
    history = []
    best = None
    for step in range(budget):
        u = bounds.mean(axis=1)
        state[2*n::2] = u
        sol = solve_ivp(systemMultifrequency, (start, end), state,
                        args=([n, coupling, gamma],), method=method, rtol=rtol, atol=atol,
                        events=[*events, runaway], dense_output=True)
        if not sol.success or not np.isfinite(sol.y).all():
            raise RuntimeError(f"Shooting integration failed at {sol.t[-1]}. {sol.message}")
        roots = [np.array([]) for _ in range(n)]
        stop = None
        for owner, event, times in zip(owners, events, sol.t_events):
            index, offset = owner
            if offset == 0:
                roots[index] = times
            if len(times) == event.terminal:
                stop = owner
        if len(sol.t_events[-1]):
            stop = (int(np.argmax(abs(sol.y[:2*n:2, -1]))), 1)
        radius = float(sol.t[-1])
        if stop is None:
            # At a short finite radius the requested nodes may not all have appeared.
            missing = next((i for i in active if len(roots[i]) < nodes[i]
                            and (part is None or i == part[0])), None)
            if missing is None:
                missing = next((i for (i, offset), ev, times in zip(owners, events, sol.t_events)
                                if offset == 1 and len(times) < ev.terminal-1), None)
            if missing is not None:
                stop = (missing, 1)
        entry = dict(radius=radius, potentials=u.tolist(), iteration=step)
        history.append(entry)
        if info:
            print(entry)
        if stop is None:
            return u, sol, roots, history, True
        field, turn = stop
        selected = field if part is None else part[1]
        entry.update(field=int(field), turning=bool(turn))
        if best is None or radius > best[1].t[-1]:
            best = (u, sol, roots)
        edge = 0 if bool(turn) != bool(inv) else 1
        bounds[selected, edge] = u[selected]
        width = (bounds[selected, 1] - bounds[selected, 0])/2
        if width <= tol or bounds[selected].mean() == u[selected]:
            if restarts <= 0 or delta == 0:
                return (*best, history, False)
            # Other potentials have moved since this interval was first narrowed.
            bounds[selected] += [-delta, delta]
            restarts -= 1
    return (*best, history, False)


def shooting(amplitudes, nodes, brackets, *, r_max, Lambda=0., gamma=0, tol=1e-12,
             points=2001, max_iter=500, rtol=1e-11, atol=1e-13, method='DOP853',
             restarts=6, delta=0.1):
    """Find a node-selected seed by bisection, one bracket per component.

    Trials stop at excess zeros or extrema. Success means the requested branch
    reaches r_max without such an event. Inspect the remaining boundary values
    and use fitting to impose zero outer fields. On exhaustion the longest
    finite trial is returned as an explicitly unconverged seed.
    """
    fields = np.atleast_1d(np.asarray(amplitudes, dtype=float))
    n = len(fields)
    nodes = _settings(nodes, n, r_max, points, tol, gamma, Lambda)
    if fields.shape != (n,):
        raise ValueError("Expected one amplitude per field")
    ini = np.zeros(3*n)
    ini[:2*n:2] = fields
    _, trial, _, history, matched = _bracket(
        ini, brackets, nodes, 0., r_max, Lambda, gamma, method, rtol, atol,
        tol, max_iter, restarts, delta)
    r = np.linspace(0, trial.t[-1], points)
    state = trial.sol(r)
    message = ("Node and turning-point counts matched. Refine the outer residual with fitting."
               if matched else "Bracket or iteration limit. Partial shooting seed only.")
    return _from_ivp("shooting", r, state, nodes, Lambda, gamma,
                     dict(boundary=float(max(abs(state[:2*n:2, -1]))),
                          radius_shortfall=float(r_max-r[-1])), history, message, matched)


__all__ = ["shooting"]

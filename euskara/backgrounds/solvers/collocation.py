"""Radial collocation with one independent constraint per occupied component."""
from collections.abc import Mapping
import numpy as np
from scipy.integrate import cumulative_trapezoid, solve_bvp
from scipy.interpolate import CubicHermiteSpline

from ..diagnostics import particle_numbers as _integrate_numbers, audit_nodes
from .result import BackgroundResult, _settings


def _fractions(values, n):
    fractions = np.asarray(values, dtype=float)
    if (fractions.shape != (n,) or not np.isfinite(fractions).all()
            or np.any(fractions <= 0) or not np.isclose(fractions.sum(), 1., atol=1e-12, rtol=0)):
        raise ValueError("Provide positive fractions summing to one, one per active field")
    return fractions


def _targets(n, amplitudes, particles, total, fractions, continuation):
    if total is not None or fractions is not None:
        if (total is None or not np.isfinite(total) or total <= 0 or fractions is None
                or particles is not None or amplitudes is not None):
            raise ValueError("Use total_particles with fractions alone")
        rows = [_fractions(f, n) for f in continuation]
        final = _fractions(fractions, n)
        if not rows or not np.array_equal(rows[-1], final):
            rows.append(final)
        return np.zeros(n, dtype=bool), [total * v for v in rows]
    if len(continuation):
        raise ValueError("Fraction continuation requires total_particles and fractions")
    a = [None]*n if amplitudes is None else list(amplitudes)
    m = [None]*n if particles is None else list(particles)
    if len(a) != n or len(m) != n or any((x is None) == (y is None) for x, y in zip(a, m)):
        raise ValueError("Choose exactly one amplitude or particle number per component")
    fixed = np.array([x is not None for x in a])
    vals = np.array([x if x is not None else y for x, y in zip(a, m)], dtype=float)
    if not np.isfinite(vals).all() or np.any(vals[fixed] == 0) or np.any(vals[~fixed] <= 0):
        raise ValueError("Use finite nonzero amplitudes or positive particle numbers")
    return fixed, [vals]


def _seed(initial, r, n, gamma):
    if isinstance(initial, BackgroundResult):
        if initial.gamma != gamma:
            raise ValueError("Seed and requested radial representation differ")
        data = vars(initial)
    elif isinstance(initial, Mapping):
        data = initial
    else:
        raise ValueError("Supply a BackgroundResult or sampled radial seed")
    x, f, df, v, dv, energies = (np.asarray(data[key], dtype=float) for key in
                                ('r', 'profiles', 'derivatives', 'potential',
                                 'potential_derivative', 'energies'))
    if (x.ndim != 1 or len(x) < 2 or x[0] != 0 or np.any(np.diff(x) <= 0)
            or f.shape != (n, len(x)) or df.shape != f.shape or v.shape != x.shape
            or dv.shape != x.shape or energies.shape != (n,)
            or not all(np.isfinite(arr).all() for arr in (x, f, df, v, dv, energies))
            or np.any(f[:, 0] == 0)):
        raise ValueError("Seed must have a radial grid from zero and one nonzero profile per field")
    y = np.zeros((3*n+2, len(r)))
    field = CubicHermiteSpline(x, f, df, axis=1)
    gravity = CubicHermiteSpline(x, v, dv)
    inside = r <= x[-1]
    y[:2*n:2, inside] = field(r[inside])
    y[1:2*n:2, inside] = field(r[inside], 1)
    y[2*n, inside] = gravity(r[inside])
    y[2*n+1, inside] = gravity(r[inside], 1)
    # Continue only the seed into vacuum. The solver recomputes the full tail.
    y[2*n, ~inside] = v[-1]*x[-1] / r[~inside]
    y[2*n+1, ~inside] = -v[-1]*x[-1] / r[~inside]**2
    y[2*n+2:] = cumulative_trapezoid(r**(2+2*gamma)*y[:2*n:2]**2, r, initial=0.)
    return y, energies.copy()


def collocation(initial, *, nodes, r_max, amplitudes=None, particle_numbers=None,
                total_particles=None, fractions=None, continuation=(), Lambda=None,
                gamma=None, tol=1e-7, mesh_points=401, max_nodes=30000,
                points=4001, mass_rtol=2e-7):
    """Solve the radial boundary problem with fixed amplitudes, numbers or both.

    Provide one constraint per occupied component. For mixed cases pass None
    in the unused positions of amplitudes and particle_numbers. Alternatively
    prescribe total_particles and fractions, with optional intermediate fraction
    vectors in continuation. All inputs are in background units. A seed is a
    BackgroundResult or a mapping of r, profiles, derivatives, potential,
    potential_derivative and energies. The final axis indexes radius.

    The solver enforces regularity, zero outer fields and the vacuum potential
    condition. Every continuation stage checks node counts, bound energies,
    boundary residuals and independently integrated particle numbers.
    """
    if gamma is None:
        gamma = getattr(initial, 'gamma', 0)
    if Lambda is None:
        Lambda = getattr(initial, 'Lambda', 0.)
    if np.ndim(nodes) != 1:
        raise ValueError("Provide one node count per occupied component")
    n = len(nodes)
    nodes = _settings(nodes, n, r_max, points, tol, gamma, Lambda)
    if not (5 <= mesh_points <= max_nodes and np.isfinite(mass_rtol) and mass_rtol > 0):
        raise ValueError("Invalid collocation mesh or mass tolerance")
    fixed, targets = _targets(n, amplitudes, particle_numbers, total_particles, fractions, continuation)
    grid = np.linspace(0., r_max, mesh_points)
    guess, energies = _seed(initial, grid, n, gamma)
    index = 2*n
    # solve_bvp represents the singular contribution S*y/r separately.
    singular = np.zeros((3*n+2, 3*n+2))
    velocity = np.arange(1, index, 2)
    singular[velocity, velocity] = -2*(1+gamma)
    singular[index+1, index+1] = -2

    def rhs(r, y, energy):
        out = np.empty_like(y)
        f = y[:index:2]
        rho = r**(2*gamma) * (f*f).sum(axis=0)
        out[:index:2] = y[1:index:2]
        out[1:index:2] = (y[index] - energy[:, None] + Lambda*rho)*f
        out[index] = y[index+1]
        out[index+1] = rho
        out[index+2:] = r**(2+2*gamma)*f*f
        return out

    history = []
    for target in targets:
        def boundary(left, right, energy):
            values = np.where(fixed, left[:index:2], 4*np.pi*right[index+2:])
            return np.concatenate((left[1:index:2], [left[index+1]], left[index+2:],
                                   right[:index:2], [right[index]+r_max*right[index+1]],
                                   values-target))

        sol = solve_bvp(rhs, boundary, grid, guess, p=energies, S=singular,
                        tol=tol, max_nodes=max_nodes)
        if (not sol.success or not np.isfinite(sol.y).all()
                or not np.isfinite(sol.p).all() or not np.isfinite(sol.rms_residuals).all()):
            raise RuntimeError(f"Collocation failed at targets {target}. {sol.message}")
        if np.any(sol.p >= 0):
            raise RuntimeError("Collocation returned an unbound energy in the vacuum gauge")
        bc_error = float(np.max(abs(boundary(sol.y[:, 0], sol.y[:, -1], sol.p))))
        if bc_error > tol:
            raise RuntimeError(f"Boundary residual {bc_error} exceeds tolerance")
        r = np.linspace(0., r_max, points)
        y = sol.sol(r)
        residuals = dict(boundary=bc_error, ode=float(np.max(sol.rms_residuals)))
        history.append(dict(target=target.tolist(), fixed_amplitudes=fixed.tolist(),
                            mesh_points=len(sol.x), iterations=sol.niter, **residuals))
        result = BackgroundResult('collocation', r, y[:index:2], y[1:index:2],
                                  y[index], y[index+1], sol.p, nodes, Lambda, gamma,
                                  True, "Boundary and integral checks passed", residuals, history)
        result.validate()
        check_r = np.linspace(0., r_max, 2*points-1)
        check_f = sol.sol(check_r)[:index:2]
        audit_nodes(check_r, check_f, nodes)
        masses = _integrate_numbers(check_r, check_f, gamma)
        expected = np.where(fixed, 4*np.pi*sol.y[index+2:, -1], target)
        for numeric in (result.particle_numbers, masses):
            if not np.allclose(numeric, expected, rtol=mass_rtol, atol=1e-10):
                raise RuntimeError(f"Particle-number check failed. Got {numeric}, expected {expected}")
        residuals['particles'] = float(max(abs(masses - expected)))
        history[-1].update(particle_numbers=masses.tolist(), energies=sol.p.tolist())
        grid, guess, energies = sol.x, sol.y, sol.p
    return result


__all__ = ["collocation"]

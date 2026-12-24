"""One complete scalar multiplet in the free Schrödinger–Poisson system."""
from dataclasses import replace
from math import lgamma, log

import numpy as np
from scipy.integrate import solve_bvp, solve_ivp

from ..fitting import fitting as _newton
from ..systems import _check_integration
from .result import BackgroundResult


def _positive(value, name):
    if (isinstance(value, (bool, np.bool_)) or
            not isinstance(value, (int, float, np.integer, np.floating)) or
            not np.isfinite(value) or value <= 0):
        raise ValueError(f"{name} must be a positive finite number")


def _target(ell, normalization, total_particles):
    if normalization == "particles":
        _positive(total_particles, "total_particles in background units")
        return float(total_particles)
    if total_particles is not None or normalization not in ("natural", "ags"):
        raise ValueError("Choose natural, ags, or particles with total_particles")
    return 4*np.pi*(2*ell+1) if normalization == "ags" else None


def normalize_ell_boson(result, normalization="natural", *, total_particles=None):
    """Rescale a single free multiplet without repeating the radial solve.

    Natural units fix u(0)=1. The AGS convention fixes N_B=4*pi*(2*ell+1).
    The particles convention requires a positive total_particles in background
    units. All three return E_B, including the AGS case where en=2*E_B.
    Residuals and iteration history refer to the original natural-unit solve.
    """
    if result.ell is None or result.Lambda != 0:
        raise ValueError("Expected a free ell_boson background")
    result.validate()
    ell = result.ell
    target = _target(ell, normalization, total_particles)
    u0 = result.central_potentials[0]
    _positive(u0, "central effective potential")
    scale = 1/np.sqrt(u0) if target is None else target/result.total_particles
    # f is the reduced profile. Rescale its derivative with one more power.
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        factor = np.float64(scale)**(ell+2)
        out = replace(result, r=result.r/scale, profiles=result.profiles*factor,
                      derivatives=result.derivatives*factor*scale,
                      potential=result.potential*scale**2,
                      potential_derivative=result.potential_derivative*scale**3,
                      energies=result.energies*scale**2, normalization=normalization)
        out.validate()
    if target is not None and not np.isclose(out.total_particles, target, rtol=1e-10, atol=0):
        raise RuntimeError("Loss of precision in particle-number rescaling")
    return out


def _coefficients(r, ell, c2):
    # h = (r²+c²)^(ell/2) f avoids integrating tiny f in the outer shell.
    # sigma = q h. Keep -2(ell+1)h'/r and -2u'/r separate for solve_bvp.
    d = r*r + c2
    q2 = (r*r/d)**ell
    slope = ell*r/d
    barrier = ell*((ell+1)*r*r + (2*ell+3)*c2)/d**2
    return q2, slope, barrier


def _rhs(r, y, args):
    ell, c2 = args
    q2, slope, barrier = _coefficients(r, ell, c2)
    h, dh, u, du = y[:4]
    a, b = barrier-u, 2*slope
    d2h = a*h + b*dh
    d2u = -q2*h*h
    if r == 0:
        d2h /= 2*ell+3
        d2u /= 3
    else:
        d2h -= 2*(ell+1)*dh/r
        d2u -= 2*du/r
    if len(y) == 4:
        return dh, d2h, du, d2u
    # Tangent vector with respect to the trial central amplitude h(0).
    z, dz, w, dw = y[4:]
    d2z, d2w = a*z + b*dz - w*h, -2*q2*h*z
    if r == 0:
        d2z /= 2*ell+3
        d2w /= 3
    else:
        d2z -= 2*(ell+1)*dz/r
        d2w -= 2*dw/r
    return dh, d2h, du, d2u, dz, d2z, dw, d2w


def _shoot(args, nodes, radius, tol, history):
    """Bisect h(0) at u(0)=1. Stop before a divergent trial overflows."""
    def zero(r, y, args):
        return y[0]

    def runaway(r, y, args):
        return y[2]+12

    zero.terminal = nodes+1
    runaway.terminal = True
    lower, upper = 0., 1.
    bracketed = False
    for step in range(100):
        a = (lower+upper)/2 if bracketed else upper
        sol = solve_ivp(_rhs, (0., radius), [a, 0., 1., 0.], args=(args,),
                        method='DOP853', rtol=2e-11, atol=2e-13,
                        events=(zero, runaway), dense_output=True)
        if not sol.success or not np.isfinite(sol.y).all():
            raise RuntimeError(f"Multiplet shooting failed. {sol.message}")
        count = len(sol.t_events[0])
        if count > nodes:
            lower = a
            if not bracketed:
                upper *= 2
        else:
            bracketed, upper = True, a
            if (sol.status == 0 and count == nodes and sol.y[2, -1] < 0
                    and abs(sol.y[0, -1]) <= tol):
                history.append(dict(iterations=step+1, radius=radius, h0=a))
                return sol
        if bracketed and (lower+upper)/2 in (lower, upper):
            break
    raise RuntimeError("No resolved shooting seed on this branch. Check nodes, radius and tolerance.")


def _collocate(seed, args, radius, grid, tol, history):
    ell, c2 = args
    # Leave room for adaptive refinement even on a very long vacuum domain.
    mesh_points = int(np.clip(16*radius, 400, 10000)) + 1
    mesh = np.linspace(0., radius, mesh_points)
    R = seed.t[-1]
    y = seed.sol(np.minimum(mesh, R))
    beyond = mesh > R
    # Vacuum continuation is only the initial guess on a larger domain.
    y[:2, beyond] = 0.
    y[2, beyond] += R*y[3, beyond]*(1-R/mesh[beyond])
    y[3, beyond] *= (R/mesh[beyond])**2

    def rhs(r, y):
        q2, slope, barrier = _coefficients(r, ell, c2)
        h, dh, u, du = y
        return np.array([dh, (barrier-u)*h+2*slope*dh, du, -q2*h*h])

    def boundary(left, right):
        return np.array([left[1], left[2]-1, left[3], right[0]])

    sol = solve_bvp(rhs, boundary, mesh, y, S=np.diag([0., -2*(ell+1), 0., -2.]),
                    tol=tol, max_nodes=30000)
    if not sol.success or not np.isfinite(sol.rms_residuals).all():
        raise RuntimeError(f"Multiplet collocation failed. {sol.message}")
    history.append(dict(iterations=sol.niter, mesh_points=len(sol.x)))
    return sol.sol(grid), float(max(sol.rms_residuals))


def ell_boson(ell, nodes=0, *, normalization="natural", total_particles=None,
              method="collocation", r_max=None, points=4001, tol=1e-8):
    """Solve a complete, non-self-interacting ell-boson multiplet.

    ell and nodes are nonnegative integers. The 2*ell+1 harmonics share a
    single radial amplitude r**ell*f and a common stationary energy E_B.
    Choose normalization='natural' for u(0)=1, 'ags' for the article convention
    or 'particles' with total_particles=N_B. Use normalize_ell_boson to change
    the scale later. r_max is always in the original u(0)=1 coordinates.

    Shooting bisects the central amplitude. Fitting refines it by sensitivity
    Newton steps. Collocation uses a short shooting seed on a larger domain
    and is preferred for tails. All enforce a finite outer zero. The returned
    BackgroundResult stores one reduced profile, never 2*ell+1 copies.
    """
    for name, value in (("ell", ell), ("nodes", nodes), ("points", points)):
        if (isinstance(value, (bool, np.bool_)) or
                not isinstance(value, (int, np.integer)) or value < 0):
            raise ValueError(f"{name} must be a nonnegative integer")
    ell, nodes = int(ell), int(nodes)
    _target(ell, normalization, total_particles)
    _positive(tol, "tol")
    if points < 5 or method not in ("shooting", "fitting", "collocation"):
        raise ValueError("Use at least five points and shooting, fitting or collocation")
    short = 11. + 1.4*ell + 6*nodes
    if r_max is None:
        r_max = short + 15 + 3*nodes if method == "collocation" else short
    _positive(r_max, "r_max")
    radius = float(r_max)
    # c^ell=(2*ell+1)!! compensates the regular spherical Bessel amplitude.
    c2 = np.exp(2*(lgamma(2*ell+2)-ell*log(2)-lgamma(ell+1))/ell) if ell else 1.
    args = (ell, c2)
    history = []
    grid = np.linspace(0., radius, points)
    seed_radius = min(short, radius) if method == "collocation" else radius
    seed = _shoot(args, nodes, seed_radius, tol if method == "shooting" else 1e-5, history)
    residuals = {}
    if method == "collocation":
        state, residuals["ode"] = _collocate(seed, args, radius, grid, tol, history)
    elif method == "fitting":
        mask = np.arange(8)
        initial = _newton(_rhs, [*seed.y[:, 0], 1., 0., 0., 0.], mask == 0, mask == 0,
                          [0.], mask == 4, [0., radius], argf=args, met="DOP853",
                          Rtol=2e-12, Atol=2e-14, tol=tol, history=history)
        sol = solve_ivp(_rhs, (0., radius), initial, args=(args,), method="DOP853",
                        rtol=2e-12, atol=2e-14, t_eval=grid)
        _check_integration(sol, radius)
        state = sol.y[:4]
    else:
        state = seed.sol(grid)
    h, dh, u, du = state
    energy = float(u[-1]+radius*du[-1])
    residuals["boundary"] = float(max(abs(h[-1]), abs(dh[0]), abs(du[0]), abs(u[0]-1)))
    if energy >= 0 or residuals["boundary"] > tol:
        raise RuntimeError("Unbound multiplet or unresolved boundary residual")
    weight = (grid**2+c2)**(-ell/2)
    f = weight*h
    df = weight*(dh-ell*grid*h/(grid**2+c2))
    result = BackgroundResult(method, grid, f[None], df[None], energy-u, -du,
                              np.array([energy]), (nodes,), 0., ell, True,
                              "Free scalar multiplet in the vacuum gauge", residuals,
                              history, ell=ell, normalization="natural")
    result.validate()
    # Independent Gauss-law check of the total particle number.
    mismatch = abs(result.total_particles/(-4*np.pi*radius**2*du[-1])-1)
    if not np.isfinite(mismatch) or mismatch > max(2e-7, 10*tol):
        raise RuntimeError("Inconsistent particle integral and potential flux. Refine points or tol.")
    residuals["flux_relative"] = float(mismatch)
    return normalize_ell_boson(result, normalization, total_particles=total_particles)


__all__ = ["ell_boson", "normalize_ell_boson"]

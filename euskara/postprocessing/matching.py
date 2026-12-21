"""Compare supplied radial equilibria with observed density profiles."""
import numpy as np
from scipy.optimize import minimize_scalar


def match_profiles(radius, density, candidates, *, r_max, scale_bounds=(1., 1.), weights=None):
    """Rank radial backgrounds by their total density on a common radial grid.

    Supply a mapping of names to RadialProfile objects. The relative L2 error
    uses r^2 dr weights by default or supplied shell volumes. Scaling applies only to
    uncoupled Schrödinger-Poisson backgrounds at zero self-interaction.
    The returned component fractions and energies describe the template.
    """
    r, rho = np.asarray(radius), np.asarray(density)
    if (r.ndim != 1 or r.shape != rho.shape or r.dtype.kind not in "iuf"
            or rho.dtype.kind not in "iuf" or not np.isfinite(r).all()
            or np.any(r < 0) or np.any(np.diff(r) <= 0) or not np.isfinite(r_max)):
        raise ValueError("Provide increasing radii and a matching real density")
    keep = r <= r_max
    r, rho = r[keep].astype(float), rho[keep].astype(float)
    if (len(r) < 3 or not candidates or not np.isfinite(rho).all()
            or np.any(rho < 0) or not np.any(rho[1:] > 0)):
        raise ValueError("Need candidates and at least three resolved radii with nonzero density")
    lo, hi = scale_bounds
    if not 0 < lo <= hi < np.inf:
        raise ValueError("Scale bounds must be finite, positive and ordered")
    if weights is None:
        weights = r**2 * np.gradient(r)
    else:
        weights = np.asarray(weights, dtype=float)
        if weights.shape != keep.shape or not np.isfinite(weights).all() or np.any(weights <= 0):
            raise ValueError("Provide positive finite weights on the supplied radial grid")
        weights = weights[keep]
    norm = np.sum(weights * rho**2)
    results = []
    for name, profile in candidates.items():
        p = profile.to_units("evolution")
        if p.coupling != 0 and (lo != 1 or hi != 1):
            raise ValueError("Rescaling requires zero self-interaction")
        if r[-1]*hi > p.r[-1]:
            raise ValueError(f"{name} does not cover the full scaled fit interval")

        def error(scale):
            model = sum(np.interp(scale*r, p.r, f)**2 for f in p.profiles) * scale**4
            return float(np.sqrt(np.sum(weights * (model-rho)**2) / norm))

        # Check both bounds and refine the best sampled basin, including
        # multimodal excited-state profiles whose nodes move under rescaling.
        scale = lo
        if lo != hi:
            grid = np.geomspace(lo, hi, 41)
            i = int(np.argmin([error(s) for s in grid]))
            bounds = (grid[max(0, i-1)], grid[min(i+1, len(grid)-1)])
            opt = minimize_scalar(error, bounds=bounds, method="bounded", options={"xatol": 1e-10})
            if not opt.success:
                raise RuntimeError(f"Scale fit failed for {name}")
            scale = min((grid[i], opt.x), key=error)
        masses = p.particle_numbers
        if not np.isfinite(masses).all() or np.any(masses < 0) or masses.sum() <= 0:
            raise ValueError(f"{name} has invalid integrated component masses")
        results.append(dict(name=name, scale=float(scale), relative_l2=error(scale),
                            energies=p.betas*scale**2, central_amplitudes=p.profiles[:, 0]*scale**2,
                            fractions=masses/masses.sum(), r_last=float(r[-1])))
    return sorted(results, key=lambda row: row["relative_l2"])

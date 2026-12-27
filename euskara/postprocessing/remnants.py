"""Model-dependent interpretation of time-averaged radial measurements."""
from collections.abc import Mapping
from copy import deepcopy
from functools import lru_cache

import numpy as np
from scipy.optimize import linear_sum_assignment, minimize_scalar

from ..backgrounds.diagnostics import node_radii
from ..io.analysis import validate_times
from ..observables.radial import temporal_average
from ._windows import _window
from .matching import match_profiles
from .potential import potential_offset


# Amplitudes in background units. The last seed has N_y/N=0.6 before scaling.
_SEEDS = {
    "ground": ([1.], [0], 0, 10.),
    "linear": ([1.], [1], 0, 15.),
    "radial": ([1.], [0], 1, 10.),
    "multifrequency": ([.2841005102229603, .2560013255074213], [0, 1], 0, 20.),
}


@lru_cache(maxsize=4)
def _reference(name):
    from ..backgrounds import solvers
    if name not in _SEEDS:
        raise ValueError(f"Unknown equilibrium {name!r}. Supply a mapping of RadialProfile objects")
    a, n, ell, r = _SEEDS[name]
    seed = solvers.shooting(a, n, [[.001, 2.]]*len(a), gamma=ell, r_max=r)
    solution = solvers.collocation(seed, amplitudes=a, nodes=n,
                                   r_max=60 if len(a) > 1 else 28, tol=1e-8)
    return solution.to_profile(outer_radius=180.)


def remnant_candidates(names=("ground", "linear", "radial", "multifrequency"), *,
                        multifrequency_fractions=(.6,)):
    """Build independent equilibrium profiles, optionally scanning N_y/N.

    The two occupied fields have nodes (0, 1). The solver continues from the
    N=43.5, N_y/N=0.6 seed in background units at zero self-interaction.
    The returned profiles are in evolution units, ready for identify_remnant.
    No archived profiles or saved simulations are required.
    """
    from ..backgrounds import solvers
    if isinstance(names, str):
        names = [names]
    names = tuple(names)
    models = {k: deepcopy(_reference(k)) for k in names if k != "multifrequency"}
    if "multifrequency" in names:
        fractions = tuple(map(float, multifrequency_fractions))
        if not fractions or not all(0 < x < 1 for x in fractions):
            raise ValueError("Provide multifrequency fractions strictly between zero and one")
        reference = _reference("multifrequency")
        p = reference.to_units("background")
        seed = dict(r=p.r, profiles=p.profiles, derivatives=p.derivatives, potential=p.potential,
                    potential_derivative=p.potential_derivative, energies=p.betas)
        for f in fractions:
            if f == .6:
                model = deepcopy(reference)
            else:
                steps = int(np.ceil(abs(.6-f)/.12))
                path = np.linspace(.6, f, steps+1)[1:-1]
                solution = solvers.collocation(
                    seed, nodes=[0, 1], r_max=60., total_particles=43.5, tol=1e-8,
                    fractions=[1-f, f], continuation=[(1-x, x) for x in path])
                model = solution.to_profile(outer_radius=180.)
            name = "multifrequency" if fractions == (.6,) else f"multifrequency_{f}"
            models[name] = model
    if not models:
        raise ValueError("Provide at least one equilibrium")
    return models


def _models(candidates):
    if candidates is None:
        candidates = tuple(_SEEDS)
    if isinstance(candidates, str):
        candidates = [candidates]
    if not isinstance(candidates, Mapping):
        candidates = {name: _reference(name) for name in candidates}
    if not candidates:
        raise ValueError("Provide at least one equilibrium")
    return {name: p.to_units("evolution") for name, p in candidates.items()}


def _density_fit(name, p, r, rho, weights, r_max, bounds):
    if bounds is None:
        seed = (rho.max()/np.sum(p.profiles**2, axis=0).max())**.25
        limit = np.nextafter(p.r[-1]/r[-1], 0.)
        bounds = (seed/2, min(2*seed, limit)) if p.coupling == 0 else (1., 1.)
        if bounds[1] < bounds[0]:
            raise ValueError(f"{name} has insufficient support. Reduce r_max or extend the model")
    return match_profiles(r, rho, {name: p}, r_max=r_max, scale_bounds=bounds, weights=weights)[0]


def _refine_fraction(grid, tol, fit):
    """Solve actual (0, 1) equilibria and refit the scale at each trial."""
    grid = np.asarray(grid, dtype=float)
    if (grid.ndim != 1 or len(grid) < 2 or not np.all(np.diff(grid) > 0)
            or not 0 < grid[0] < grid[-1] < 1):
        raise ValueError("refine_fractions needs at least two increasing fractions in (0, 1)")
    if not 0 < tol < grid[-1]-grid[0]:
        raise ValueError("fraction_tol must be positive and smaller than the search range")
    trials = {}
    best = None

    def evaluate(fraction):
        nonlocal best
        f = float(fraction)
        if f not in trials:
            models = remnant_candidates("multifrequency", multifrequency_fractions=(f,))
            profile = next(iter(models.values()))
            row = fit("multifrequency", profile)
            trials[f] = dict(fraction=f, scale=row["scale"], density_error=row["relative_l2"],
                             coarse=bool(f in grid))
            if best is None or row["relative_l2"] < trials[best[0]]["density_error"]:
                best = (f, profile)
        return trials[f]["density_error"]

    i = int(np.argmin([evaluate(f) for f in grid]))
    bounds = (grid[max(0, i-1)], grid[min(i+1, len(grid)-1)])
    result = minimize_scalar(evaluate, bounds=bounds, method="bounded", options={"xatol": tol})
    if not result.success:
        raise RuntimeError("Multifrequency fraction refinement failed")
    f, profile = best
    return profile, dict(fraction=f, fraction_tol=tol, at_boundary=bool(f in (grid[0], grid[-1])),
                         trials=[trials[k] for k in sorted(trials)])


def _polarization(h, keep, t, inside):
    if h.get("field_representation") != "vector" or "direction_tensor" not in h:
        return None, {}

    def integral(key):
        return temporal_average(h[key][keep][..., inside].sum(axis=-1), t)
    gram = integral("direction_tensor")
    off = integral("off_center_mass")
    if np.trace(gram) <= 0:
        return None, {}
    linear = float(np.linalg.eigvalsh(gram)[-1]/np.trace(gram))
    radial = float(integral("radial_mass")/off) if off else None
    label = None
    if radial is not None and radial >= .95 and linear < .95:
        label = "radial"
    elif linear >= .95 and (radial is None or radial < .95):
        label = "linear"
    return label, dict(radial_share=radial, linear_share=linear)


def _carriers(frequencies, interval):
    if frequencies is None:
        return None
    if isinstance(frequencies, Mapping):
        time = validate_times(frequencies["time"], minimum=2)
        if not np.allclose(time[[0, -1]], interval, rtol=1e-10, atol=1e-12):
            raise ValueError("Spectra and profiles must cover the same interval")
        peaks = []
        for row in frequencies["components"]:
            phase = row["phase"] if row is not None else None
            value = None if phase is None else phase["peak_omega"]
            if value is not None and (value == 0 or np.isclose(abs(value), phase["nyquist"])):
                value = None
            peaks.append(value)
        frequencies = peaks
    result = np.atleast_1d(np.asarray(frequencies, dtype=float))
    if result.ndim != 1 or np.isinf(result).any():
        raise ValueError("Supply signed field frequencies or a probe_spectra result")
    return result if np.isfinite(result).any() else None


def _assignment(model, observed, weights):
    """Match distinct radial channels in the saved basis by minimum L2 cost."""
    if observed is None or len(model) > len(observed):
        return None, None, None
    if len(model) == 1 and len(observed) > 1:
        # A single radial amplitude can supply all three vector components.
        return None, None, None
    cost = np.sum((model[:, None, :]-observed[None, :, :])**2*weights, axis=2)
    _, indices = linear_sum_assignment(cost)
    prediction = np.zeros_like(observed)
    prediction[indices] = model
    norms = np.sum(weights*observed**2, axis=1)
    if not np.any(norms > 0):
        return None, None, None
    error = np.sum(weights*(observed-prediction)**2)/norms.sum()
    residuals = cost[np.arange(len(indices)), indices]
    relative = np.divide(residuals, norms[indices], out=np.full(len(indices), np.nan),
                         where=norms[indices] > 0)
    return indices, float(np.sqrt(error)), np.sqrt(relative)


def _energy_test(row, p, grid, measured):
    s = row["scale"]
    offset = shifted = error = None
    truncated = None
    if grid is not None and p.potential is not None:
        r, u = map(np.asarray, grid)
        if (r.shape != u.shape or r.dtype.kind not in "iuf" or not np.isfinite(r).all()
                or np.any(r < 0)):
            raise ValueError("Supply distances and potentials on the same Cartesian cells")
        valid = r*s <= p.r[-1]
        truncated = not valid.all()
        x = r[valid]*s
        density = sum(np.interp(x, p.r, f)**2 for f in p.profiles)*s**4
        if np.any(density > 0):
            offset = potential_offset(density, np.interp(x, p.r, p.potential)*s**2, u[valid])
            shifted = row["energies"]+offset
            if measured is not None:
                index = row["component_indices"]
                if index is not None and np.max(index) < len(measured):
                    error = np.where(index >= 0, measured[index]-shifted, np.nan)
                elif len(shifted) == 1:
                    error = measured-shifted[0]
    relative = None
    if error is not None:
        relative = np.divide(abs(error), abs(shifted), out=np.full_like(error, np.nan),
                             where=shifted != 0)
    row.update(potential_offset=offset, potential_truncated=truncated, shifted_energies=shifted,
               frequency_error=error, relative_frequency_error=relative, measured_frequencies=measured)


def _assess(row, channels, frequencies, tolerance):
    """Keep missing evidence distinct from a failed comparison."""
    density = row["agreement_radius"] is not None and row["density_error"] <= tolerance
    active = row["particle_numbers"] > 0
    count = np.count_nonzero(active)
    conflicts = []
    components = "unavailable"
    if channels is not None and count > len(channels):
        components = "failed"
        conflicts.append("The model requires more fields than the simulation contains.")
    elif row["component_error"] is not None:
        if row["component_error"] > tolerance:
            components = "failed"
            conflicts.append("Component densities disagree in the saved basis.")
        elif np.all(row["component_errors"][active] <= tolerance):
            components = "passed"
        else:
            components = "partial"

    measured = row["measured_frequencies"]
    spectral = "unavailable"
    if isinstance(frequencies, Mapping) and measured is not None:
        width = max(item["phase"]["bin_width"] for item in frequencies["components"] if item)
        carriers = measured[np.isfinite(measured)]
        error = row["frequency_error"]
        if count == 1 and np.ptp(carriers) > 2*width:
            spectral = "failed"
            conflicts.append("Distinct field peaks challenge the single-energy model.")
        elif error is not None and np.any(abs(error) > 2*width):
            spectral = "failed"
            conflicts.append("Shifted energies and field peaks differ by more than two FFT bins.")
        elif error is not None and np.isfinite(error).any():
            complete = np.count_nonzero(np.isfinite(error)) >= count
            resolved = True
            if count > 1 and complete:
                # Coincident peaks cannot corroborate distinct carriers.
                matched = measured[row["component_indices"][active]]
                resolved = np.all(np.diff(np.sort(matched)) > 2*width)
            spectral = "passed" if complete and resolved and not row["potential_truncated"] else "partial"

    if conflicts:
        status = "conflict"
    elif not density:
        status = "unresolved"
    elif components == spectral == "passed":
        status = "supported"
    elif components == spectral == "unavailable":
        status = "density_only"
    else:
        status = "partial"
    row.update(identification=status, conflicts=conflicts, density_compatible=density,
               checks=dict(density="passed" if density else "failed",
                           components=components, frequencies=spectral))


def identify_remnant(profiles, *, candidates=None, frequencies=None, mean_potential=None,
                      r_max=None, scale_bounds=None, tolerance=.1, t_start=None, t_end=None,
                      refine_fractions=None, fraction_tol=.001):
    """Rank equilibria by total-density L2 error in a common time and radial window.

    Pass radial_profiles and optional named backgrounds or a name-to-RadialProfile
    mapping. Automatic bounds bracket the fourth-root peak-density ratio by
    a factor of two for zero coupling. Set scale_bounds=(1, 1) to fix the scale.
    Component residuals, field polarization and signed frequencies are separate
    checks. The best entry is always returned in ranking. configuration requires
    a resolved contiguous density match and a relative L2 error within tolerance.
    With default candidates, refine_fractions=(.2, .3, .4, .5) replaces the
    fixed 0.6 template by a bounded search on the (0, 1) branch. fraction_tol
    controls numerical optimization. Inspect fraction_search for the trials,
    identification for the evidence level and checks for each diagnostic.

    mean_potential is a pair (cell distances, mean U) on a common equal-volume
    grid, in the remnant frame over the same interval. Frequencies may be a
    probe_spectra result or signed angular frequencies in measured channel order.
    frequency_error is measured minus shifted, in matched channel order for
    distinct amplitudes. Model nodes, central data and numbers belong to the
    equilibrium. Polarization requires a reduction marked as a Cartesian
    vector. Recompute older reductions from volume_psi to supply this evidence.
    """
    if not 0 < tolerance < 1:
        raise ValueError("tolerance must lie strictly between zero and one")
    h = profiles
    keep = _window(h["time"], t_start, t_end)
    t = validate_times(h["time"][keep], minimum=2)
    interval = (float(t[0]), float(t[-1]))
    measured = _carriers(frequencies, interval)
    mean = temporal_average(h["profiles"][keep], t)
    radius = (temporal_average(h["shell_radius"][keep], t)
              if "shell_radius" in h else h["radius"])
    if r_max is None:
        r_max = h["edges"][-1]
    if not 0 < r_max <= h["edges"][-1]:
        raise ValueError("r_max must lie within the complete aperture")
    inside = h["edges"][1:] <= r_max
    mask = inside & np.isfinite(mean) & np.isfinite(radius)
    rho, r = mean[mask], radius[mask]
    if len(r) < 3 or not np.any(rho[1:] > 0):
        raise ValueError("At least three populated shells with resolved density are required")
    weights = temporal_average(h["counts"][keep], t)[mask]
    channels = None
    if "component_profiles" in h:
        channels = temporal_average(h["component_profiles"][keep], t)[:, mask]
    polarization, shares = _polarization(h, keep, t, inside)

    def fit(name, profile):
        return _density_fit(name, profile, r, rho, weights, r_max, scale_bounds)

    search = None
    if refine_fractions is not None:
        if candidates is not None:
            raise ValueError("Choose either refine_fractions or explicit candidates")
        model, search = _refine_fraction(refine_fractions, fraction_tol, fit)
        models = _models(("ground", "linear", "radial"))
        models["multifrequency"] = model
    else:
        models = _models(candidates)
    rows = []
    for name, p in models.items():
        row = fit(name, p)
        s = row["scale"]
        components = np.array([np.interp(s*r, p.r, f)**2*s**4 for f in p.profiles])
        model = components.sum(axis=0)
        active = p.particle_numbers > 0
        indices, component_error, errors = _assignment(components[active], channels, weights)
        if indices is not None and not np.all(active):
            full = np.full(len(active), -1)
            full[active] = indices
            indices = full
            full_errors = np.full(len(active), np.nan)
            full_errors[active] = errors
            errors = full_errors
        # A peak-relative floor keeps hollow centres and radial nodes well defined.
        residual = abs(rho-model)/np.maximum(rho, .01*rho.max())
        outside = np.flatnonzero(residual > tolerance)
        n = int(outside[0]) if len(outside) else len(r)
        edge = None
        if n >= 3 and n > rho.argmax():
            edge = float(h["edges"][1:][mask][n-1])
        row.update(density_error=row["relative_l2"], component_error=component_error,
                   component_indices=indices, component_errors=errors,
                   model_density=model, model_components=components,
                   pointwise_error=residual, agreement_radius=edge,
                   radius_censored=edge is not None and n == len(r),
                   nodes=tuple(map(len, node_radii(p.r, p.profiles))),
                   central_derivatives=None if p.derivatives is None else p.derivatives[:, 0]*s**3,
                   particle_numbers=p.particle_numbers*s, component_fractions=row["fractions"],
                   equilibrium_energies=row["energies"])
        _energy_test(row, p, mean_potential, measured)
        _assess(row, channels, frequencies, tolerance)
        rows.append(row)
    rows.sort(key=lambda row: row["density_error"])
    best = rows[0]
    accepted = best["density_compatible"] and not best["conflicts"]
    return dict(**best, configuration=best["name"] if accepted else None,
                ranking=rows, fraction_search=search,
                field_representation=h.get("field_representation"),
                polarization=polarization, polarization_metrics=shares, interval=interval,
                radius=r, measured_density=rho, tolerance=tolerance, measured_components=channels)

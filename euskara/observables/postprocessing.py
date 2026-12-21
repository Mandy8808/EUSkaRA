"""Measurements on saved evolutions, with explicit windows and physical units."""
import numpy as np
from scipy.optimize import minimize_scalar

from ..io import read_output
from ..io.analysis import validate_times
from .analysis import radial_history, signal_spectrum
from .radial import temporal_average


def _window(t, start, end):
    lo = t[0] if start is None else float(start)
    hi = t[-1] if end is None else float(end)
    if not t[0] <= lo < hi <= t[-1]:
        raise ValueError("Choose an increasing interval within the saved physical times")
    return (t >= lo) & (t <= hi)


def probe_spectra(run, *, t_start=None, t_end=None, trusted=False):
    """Measure signed phase and density spectra at the saved fixed probes.

    Results preserve original component indices. A zero component returns None.
    Each probe can be at a different point. Use trusted=True only for verified
    legacy NPZ diagnostics. The frequency convention is psi=A exp(-i E t).
    """
    saved = read_output(run, "save_energies_Frequency", trusted=trusted)
    t = validate_times(saved["time"], minimum=8)
    y = np.asarray(saved["data"]["frequency_samples"])
    if y.ndim == 1:
        y = y[:, None]
    if y.ndim != 2 or len(y) != len(t):
        raise ValueError("Expected one complex series per component")
    keep = _window(t, t_start, t_end)
    t = validate_times(t[keep], minimum=8)
    components = []
    for psi in y[keep].T:
        components.append(None if not np.any(psi) else {
            "phase": signal_spectrum(t, psi, complex_phase=True),
            "density": signal_spectrum(t, abs(psi)**2),
        })
    return {"time": t, "components": components}


def fit_growth(times, values, *, t_start, t_end, squared=False):
    """Fit log amplitude vs time in a specified linear regime.

    Pass a positive amplitude envelope, or squared=True for a quadratic
    mode norm proportional to exp(2 Gamma t). No automatic regime detection.
    """
    t = validate_times(times, minimum=3)
    y = np.asarray(values)
    if y.shape != t.shape or y.dtype.kind not in "iuf":
        raise ValueError("Provide one real amplitude or squared norm per time")
    select = _window(t, t_start, t_end)
    t = validate_times(t[select], minimum=3)
    y = y[select]
    if not np.isfinite(y).all() or np.any(y <= 0):
        raise ValueError("The chosen interval needs strictly positive finite values")
    log_amp = np.log(y) / (2 if squared else 1)
    x = t - t[0]
    slope, offset = np.polyfit(x, log_amp, 1)
    residual = log_amp - (offset + slope*x)
    return dict(gamma=float(slope), log_rms=float(np.sqrt(np.mean(residual**2))),
                t_start=float(t[0]), t_end=float(t[-1]), samples=len(t))


def mode_sidebands(energy, eigenvalues):
    """Return E ± Im(lambda) for field perturbations in the same gauge and units.

    The carrier uses exp(-i E t), the perturbation exp(lambda t). These are
    possible signed field frequencies. The density can show beat frequencies.
    """
    e = np.asarray(energy)
    modes = np.atleast_1d(np.asarray(eigenvalues, dtype=complex))
    if (e.ndim or e.dtype.kind not in "iuf" or not np.isfinite(e)
            or modes.ndim != 1 or not modes.size or not np.isfinite(modes).all()):
        raise ValueError("Provide a finite real energy and a vector of finite eigenvalues")
    omega = np.abs(modes.imag)
    return np.column_stack((e - omega, e + omega))


def core_history(run, edges, *, core_radius, center=(0., 0., 0.), follow_peak=False,
                 stride=1, t_start=None, t_end=None):
    """Track mass inside two complete apertures and summarize the radial history.

    Use a positive interior shell edge as core_radius. Core cells have r < R_c,
    halo cells R_c <= r <= edges[-1]. The aperture does not label bound matter.
    Window bounds select saved times inclusively, without inserting samples.
    The returned dispersion and drift are descriptive, not stability criteria.
    """
    edges = np.asarray(edges, dtype=float)
    if (edges.ndim != 1 or edges.size < 3 or edges[0] != 0
            or not np.isfinite(edges).all() or np.any(np.diff(edges) <= 0)):
        raise ValueError("Shell edges must increase from zero and define at least two shells")
    split = np.flatnonzero(np.isclose(edges, core_radius, rtol=1e-12, atol=0))
    if len(split) != 1 or split[0] in (0, len(edges)-1):
        raise ValueError("core_radius must be an interior shell edge")
    cut = split[0]
    history = radial_history(run, edges, center=center, follow_peak=follow_peak, stride=stride)
    keep = _window(history["time"], t_start, t_end)
    t = validate_times(history["time"][keep], minimum=2)
    profiles = history["profiles"][keep]
    counts = history["counts"][keep]
    if np.any(profiles < 0) or np.any(counts[:, :cut].sum(axis=1) == 0):
        raise ValueError("Nonnegative density and resolved core cells are required")
    cell = history["cell_volume"]
    # Empty shells have undefined density but contribute no cells to the mass.
    shells = np.where(counts > 0, profiles, 0.) * counts * cell
    core = shells[:, :cut].sum(axis=1)
    halo = shells[:, cut:].sum(axis=1)
    mean = temporal_average(profiles, t)
    average_mass = float(temporal_average(core, t))
    scatter = float(np.sqrt(temporal_average((core-average_mass)**2, t)))
    return dict(time=t, radius=history["radius"], edges=edges, counts=counts, profiles=profiles,
                centers=history["centers"][keep], mean_density=mean,
                density_std=np.sqrt(temporal_average((profiles-mean)**2, t)),
                core_radius=float(edges[cut]), core_mass=core, halo_mass=halo,
                mean_core_mass=average_mass, core_mass_std=scatter,
                relative_core_drift=float((core[-1]-core[0])/core[0]) if core[0] else None)


def match_profiles(radius, density, candidates, *, r_max, scale_bounds=(1., 1.)):
    """Rank radial backgrounds by their total density on a common radial grid.

    Supply a mapping of names to RadialProfile objects. The relative L2 error
    uses r^2 dr weights on shell midpoints. Optional scaling applies only to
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
    weights = r**2 * np.gradient(r)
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

"""Particle numbers in finite apertures."""
from collections.abc import Mapping

import numpy as np

from ..io.analysis import validate_times
from ..observables.radial import temporal_average
from ._windows import _window
from .profiles import radial_profiles


def _ratio(a, b):
    return np.divide(a, b, out=np.full(np.broadcast(a, b).shape, np.nan), where=b > 0)


def _half_radius(radius, mean):
    valid = np.isfinite(mean) & np.isfinite(radius)
    r, y = radius[valid], mean[valid]
    if len(y) and y.max() > 0:
        i = y.argmax()
        below = np.flatnonzero(y[i:] <= y[i]/2)
        if below.size:
            j = i + below[0]
            return r[j-1] + (r[j]-r[j-1])*(y[j-1]-y[i]/2)/(y[j-1]-y[j])
    raise ValueError("No resolved outer half-density crossing inside the aperture")


def core_history(run, edges=None, *, core_radius=None, method="fixed", mass_fraction=.5,
                 equilibrium=None, center=(0., 0., 0.), follow_peak=False, components=False,
                 stride=1, t_start=None, t_end=None):
    """Track one aperture about a fixed or tracked centre over a saved interval.

    Accept a run and edges or a radial_profiles mapping with its own grid,
    centres and cadence. Additional bounds narrow a cached history inclusively.
    fixed uses an interior edge. half_density snaps the falling half-maximum
    of the mean profile to the nearest edge. mass_fraction uses the first edge
    enclosing the requested fraction of the mean number inside the sphere.
    profile_fit uses the contiguous agreement radius from identify_remnant.
    All methods hold the selected radius fixed across time. A censored radius
    means agreement was observed up to the last tested shell.

    Core cells have r < R_c, halo cells R_c <= r <= edges[-1]. The last edge
    includes its surface, also when the fit fills the entire aperture.
    Core, halo and exterior fractions use the box total. Component shares
    use the corresponding regional total. Zero denominators give NaN.
    """
    cached = isinstance(run, Mapping)
    if cached:
        if "edges" not in run or "shell_mass" not in run:
            raise ValueError("Reusing a reduction requires a radial_profiles result")
        if edges is not None or follow_peak or stride != 1 or not np.array_equal(center, (0, 0, 0)):
            raise ValueError("A radial_profiles result already fixes edges, centre and stride")
        if components and "component_shell_mass" not in run:
            raise ValueError("Component profiles require volume_psi")
        edges = run["edges"]
    edges = np.asarray(edges, dtype=float)
    if (edges.ndim != 1 or edges.size < 3 or edges[0] != 0
            or not np.isfinite(edges).all() or np.any(np.diff(edges) <= 0)):
        raise ValueError("Shell edges must increase from zero and define at least two shells")
    if method not in ("fixed", "half_density", "mass_fraction", "profile_fit"):
        raise ValueError("Choose fixed, half_density, mass_fraction or profile_fit")
    if method != "fixed" and core_radius is not None:
        raise ValueError("core_radius is only valid for method='fixed'")
    if method == "fixed":
        if core_radius is None:
            raise ValueError("Provide core_radius at an interior shell edge")
        split = np.flatnonzero(np.isclose(edges, core_radius, rtol=1e-12, atol=0))
        if len(split) != 1 or split[0] in (0, len(edges)-1):
            raise ValueError("core_radius must be an interior shell edge")
        cut = split[0]
    h = run if cached else radial_profiles(
        run, edges, center="peak" if follow_peak else center, components=components,
        stride=stride, t_start=t_start, t_end=t_end)
    keep = _window(h["time"], t_start if cached else None, t_end if cached else None)
    t = validate_times(h["time"][keep], minimum=2)
    profiles, counts = h["profiles"][keep], h["counts"][keep]
    shells = h["shell_mass"][keep]
    mean = temporal_average(profiles, t)
    censored = False
    if method == "half_density":
        target = _half_radius(temporal_average(h["shell_radius"][keep], t), mean)
        cut = 1 + np.argmin(abs(edges[1:-1]-target))
    elif method == "mass_fraction":
        if not 0 < mass_fraction < 1:
            raise ValueError("mass_fraction must be strictly between zero and one")
        enclosed = np.cumsum(temporal_average(shells, t))
        cut = 1 + np.searchsorted(enclosed, mass_fraction*enclosed[-1])
        if enclosed[-1] <= 0 or cut == len(edges)-1:
            raise ValueError("No interior edge resolves this mass fraction")
    elif method == "profile_fit":
        if equilibrium is None:
            from .remnants import identify_remnant
            equilibrium = identify_remnant(h, t_start=t[0], t_end=t[-1])
        if not np.array_equal(equilibrium["interval"], [t[0], t[-1]]):
            raise ValueError("The equilibrium and core must use the same time interval")
        radius = equilibrium["agreement_radius"]
        split = np.flatnonzero(edges == radius)
        if radius is None or len(split) != 1 or split[0] == 0:
            raise ValueError("No resolved agreement radius on these shell edges")
        cut = split[0]
        censored = equilibrium["radius_censored"]
    if np.any(profiles < 0) or np.any(counts[:, :cut].sum(axis=1) == 0):
        raise ValueError("Nonnegative density and resolved core cells are required")
    core = shells[:, :cut].sum(axis=1)
    halo = shells[:, cut:].sum(axis=1)
    box = h["box_mass"][keep]
    exterior = np.maximum(0., box-shells.sum(axis=1))
    average_mass = float(temporal_average(core, t))
    scatter = float(np.sqrt(temporal_average((core-average_mass)**2, t)))
    result = dict(time=t, radius=h["radius"], edges=edges, counts=counts, profiles=profiles,
                  centers=h["centers"][keep], mean_density=mean,
                  density_std=np.sqrt(temporal_average((profiles-mean)**2, t)),
                  core_radius=float(edges[cut]), radius_censored=censored,
                  core_position=h["centers"][keep], core_mass=core, halo_mass=halo,
                  box_mass=box, exterior_mass=exterior, core_fraction=_ratio(core, box),
                  halo_fraction=_ratio(halo, box), exterior_fraction=_ratio(exterior, box),
                  mean_core_mass=average_mass, core_mass_std=scatter,
                  relative_core_drift=float((core[-1]-core[0])/core[0]) if core[0] else None)
    for key in ("central_density", "peak_density", "peak_radius", "boundary_mass_fraction"):
        if key in h:
            result[key] = h[key][keep]
    if "shell_moment2" in h:
        m2 = h["shell_moment2"][keep]
        result["core_rms_radius"] = np.sqrt(_ratio(m2[:, :cut].sum(axis=1), core))
        result["halo_rms_radius"] = np.sqrt(_ratio(m2[:, cut:].sum(axis=1), halo))
    if "component_shell_mass" in h:
        masses = h["component_shell_mass"][keep]
        for name, region, total in (("core", slice(None, cut), core), ("halo", slice(cut, None), halo)):
            mass = masses[:, :, region].sum(axis=2)
            result[name+"_component_mass"] = mass
            result[name+"_component_fraction"] = _ratio(mass, total[:, None])
    return result

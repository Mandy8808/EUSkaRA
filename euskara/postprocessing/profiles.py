"""Radial measurements from one saved Cartesian volume at a time."""
from numbers import Integral

import numpy as np

from ..io import available_outputs
from ..io.analysis import iter_output, validate_times
from ..io.reading import _run_settings
from ..models.registry import MODEL_DEFINITIONS
from ..models.validation import _resolve_representation
from ..observables.radial import _shell_grid, _shell_mean, temporal_average


def _center(center, density, axes):
    if not isinstance(center, str):
        return np.asarray(center, dtype=float)
    if center == "peak":
        peak = np.unravel_index(density.argmax(), density.shape)
        return np.array([axis[i] for axis, i in zip(axes, peak)])
    if center == "com":
        total = density.sum(dtype=float)
        if total <= 0:
            raise ValueError("A centre of mass requires nonzero density")
        return np.array([np.dot(axis, density.sum(axis=other, dtype=float))/total
                         for axis, other in zip(axes, ((1, 2), (0, 2), (0, 1)))])
    raise ValueError("Use a Cartesian point, 'peak' or 'com' as center")


def _measure(density, shells, order, fractions, cell):
    values = density.ravel()[shells.selected].astype(float, copy=False)
    mean = _shell_mean(values, shells)
    # Centre each cell before squaring to avoid cancellation in uniform shells.
    scatter = np.sqrt(_shell_mean((values - mean[shells.indices])**2, shells))
    mass = np.where(shells.counts > 0, mean, 0.) * shells.counts * cell
    r = shells.distances
    cumulative = np.cumsum(values[order])
    radii = np.full(fractions.shape, np.nan)
    rms = central = np.nan
    if r.size:
        nearest = np.isclose(r, r[order[0]], rtol=1e-12, atol=0)
        central = values[nearest].mean()
        if cumulative[-1] > 0:
            # Use cell distances directly, independently of the shell widths.
            radii = r[order[np.searchsorted(cumulative, fractions*cumulative[-1])]]
            rms = np.sqrt(np.dot(values, r*r)/values.sum())
    moment = np.bincount(shells.indices, weights=values*r*r, minlength=len(mean))*cell
    return dict(profiles=mean, angular_std=scatter, shell_mass=mass, shell_moment2=moment,
                enclosed_mass=np.cumsum(mass), rms_radius=rms, fraction_radii=radii,
                central_density=central, peak_density=density.max(),
                box_mass=density.sum(dtype=float)*cell)


def _vector_moments(field, axes, center, shells, cell):
    """Shell integrals for a Cartesian vector. Omit r=0 from the radial test."""
    parts = field.reshape(3, -1)[:, shells.selected]
    distance = shells.distances
    projection = np.zeros_like(distance, dtype=complex)
    gram = np.empty((3, 3, len(shells.counts)))

    def integral(values):
        return np.bincount(shells.indices, weights=values, minlength=len(shells.counts))*cell

    for i, index in enumerate(np.unravel_index(np.flatnonzero(shells.selected), shells.shape)):
        direction = np.divide(axes[i][index]-center[i], distance,
                              out=np.zeros_like(distance), where=distance > 0)
        projection += direction*parts[i]
        for j in range(i+1):
            gram[i, j] = gram[j, i] = integral((parts[i].conj()*parts[j]).real)
    return dict(direction_tensor=gram, radial_mass=integral(abs(projection)**2),
                off_center_mass=integral(np.sum(abs(parts)**2, axis=0)*(distance > 0)))


def _saved_representation(run, count, requested):
    """Resolve a saved field once, including runs predating explicit metadata."""
    settings, names = _run_settings(run)
    if settings.get("field_components", count) != count:
        raise ValueError("Saved field_components disagrees with volume_psi")
    saved = settings.get("field_representation", "auto")
    if requested != "auto" and saved not in ("auto", requested):
        raise ValueError("Requested field_representation conflicts with the saved run")
    known = [name for name in names if name in MODEL_DEFINITIONS]
    choice = saved if requested == "auto" else requested
    resolved = _resolve_representation(known, count, choice, infer_triplet=False)
    return "unknown" if resolved == "auto" else resolved


def _history(run, edges, center, stride, *, components=False, fractions=None,
             t_start=None, t_end=None, field_representation="auto"):
    if isinstance(stride, bool) or not isinstance(stride, Integral) or stride < 1:
        raise ValueError("stride must be a positive integer")
    streams = available_outputs(run)
    stream = "volume_psi" if components or "volume_rho" not in streams else "volume_rho"
    if stream not in streams:
        if components:
            raise ValueError("Component profiles require volume_psi")
        raise ValueError("Radial averages need volume_rho or volume_psi; planes are insufficient")

    times, centers, counts, rows = [], [], [], []
    grid = previous = first = last = None
    if t_start is not None and t_end is not None and t_start > t_end:
        raise ValueError("Time bounds must be ordered")
    for saved in iter_output(run, stream, stride=stride):
        t = saved["time"][0]
        last = t
        if first is None:
            first = t
        if t_end is not None and t > t_end:
            break
        if t_start is not None and t < t_start:
            continue
        axes = tuple(saved["coordinates"][a] for a in "xyz")
        field = saved["data"][0]
        parts = np.abs(field)**2 if stream == "volume_psi" else None
        density = field if parts is None else parts.sum(axis=0, dtype=float)
        if grid is None:
            grid = axes
            shape = field.shape
        elif field.shape != shape or any(not np.array_equal(a, b) for a, b in zip(grid, axes)):
            raise ValueError("Saved samples must share a grid and a component layout")
        if (density.shape != tuple(len(a) for a in axes) or np.iscomplexobj(density)
                or not np.isfinite(density).all() or np.any(density < 0)):
            raise ValueError("Expected finite nonnegative 3D density on the saved grid")
        c = _center(center, density, axes)
        if previous is None or not np.array_equal(previous, c):
            shells = _shell_grid(axes, edges, c)
            if fractions is not None:
                order = np.argsort(shells.distances)
            previous = c
        if not times:
            cell = float(np.prod([a[1]-a[0] for a in axes]))
        if fractions is None:
            row = dict(profiles=_shell_mean(density.ravel()[shells.selected], shells))
        else:
            row = _measure(density, shells, order, fractions, cell)
            total = row["box_mass"]
            inner = density[1:-1, 1:-1, 1:-1].sum(dtype=float)*cell
            peak = np.unravel_index(density.argmax(), density.shape)
            point = np.array([axis[i] for axis, i in zip(axes, peak)])
            row.update(boundary_mass_fraction=max(0., 1-inner/total) if total else np.nan,
                       peak_radius=np.linalg.norm(point-c) if total else np.nan,
                       shell_radius=_shell_mean(shells.distances, shells))
            if components:
                if not times:
                    representation = _saved_representation(run, len(parts), field_representation)
                    probes = parts.reshape(len(parts), -1).argmax(axis=1)
                row["field_probes"] = field.reshape(len(parts), -1)[np.arange(len(parts)), probes]
                if representation == "vector":
                    row.update(_vector_moments(field, axes, c, shells, cell))
                channels = [_measure(part, shells, order, fractions, cell) for part in parts]
                row.update({"component_"+key: [ch[key] for ch in channels] for key in channels[0]})
        rows.append(row)
        counts.append(shells.counts)
        times.append(t)
        centers.append(c)

    time = validate_times(times)
    if ((t_start is not None and not first <= t_start <= last)
            or (t_end is not None and not first <= t_end <= last)):
        raise ValueError("Time bounds must lie within the saved physical times")
    data = {key: np.asarray([row[key] for row in rows]) for key in rows[0]}
    if components:
        data["field_representation"] = representation
        data["probe_coordinates"] = np.array([
            a[idx] for a, idx in zip(grid, np.unravel_index(probes, density.shape))
        ]).T
    return dict(time=time, centers=np.asarray(centers), counts=np.asarray(counts),
                radius=shells.radii, cell_volume=cell, **data)


def radial_history(run, edges, *, center=(0, 0, 0), follow_peak=False, stride=1):
    """Reduce volumes to shell means, centres and counts without order statistics.

    Peak following is a selectable convention, not a guarantee of object identity.
    Complete spheres are required at every selected centre.
    """
    return _history(run, edges, "peak" if follow_peak else center, stride)


def radial_profiles(run, edges, *, center=(0., 0., 0.), components=False, stride=1,
                    t_start=None, t_end=None, fractions=(.5, .9, .99),
                    field_representation="auto"):
    """Measure shell profiles, scatter and enclosed particle numbers in one pass.

    Supply edges from zero to the radius of a complete sphere. Use a fixed
    Cartesian centre, 'peak' or the non-wrapped box centre of mass ('com').
    By default use volume_rho if available, otherwise sum |psi_a|**2. With
    components=True only volume_psi is read and all channels share the centre.
    Time bounds select saved times inclusively after applying stride.

    Results can be saved with np.savez_compressed without pickle. Profiles,
    angular_std, shell_mass and enclosed_mass have axes (time, shell). The
    time-weighted mean_density and density_std have one entry per shell and
    are undefined for a single snapshot. RMS and fraction radii use actual
    cell distances and the particle number inside the outer sphere. box_mass
    and peak_density use the entire box. The optional component_ arrays
    insert the component axis immediately after time, or first for summaries.
    shell_radius is the mean cell distance in each shell. peak_radius refers
    to the box maximum. boundary_mass_fraction uses the outermost cell layer.
    Component reductions sample each field at its initial peak (fixed point).
    Only Cartesian vectors have shell polarization moments. Auto reads the
    saved rotation law or model. An undeclared triplet returns 'unknown' in
    field_representation. Supply 'scalar' or 'vector' for known legacy data.
    """
    if field_representation not in ("auto", "scalar", "vector"):
        raise ValueError("field_representation must be auto, scalar or vector")
    edges = np.asarray(edges, dtype=float)
    if edges.ndim != 1 or len(edges) < 2 or edges[0] != 0:
        raise ValueError("Shell edges must increase from zero")
    fractions = np.asarray(fractions, dtype=float)
    if (fractions.ndim != 1 or not fractions.size
            or not np.all((fractions > 0) & (fractions <= 1))):
        raise ValueError("Provide a vector of fractions in (0, 1]")
    result = _history(run, edges, center, stride, components=components, fractions=fractions,
                      t_start=t_start, t_end=t_end, field_representation=field_representation)
    result.update(edges=edges.copy(), fractions=fractions.copy())
    time = result["time"]
    for prefix in (("", "component_") if components else ("",)):
        profiles = result[prefix+"profiles"]
        if len(time) > 1:
            mean = temporal_average(profiles, time)
            std = np.sqrt(temporal_average((profiles-mean)**2, time))
        else:
            mean = np.full(profiles.shape[1:], np.nan)
            std = np.full_like(mean, np.nan)
        result[prefix+"mean_density"] = mean
        result[prefix+"density_std"] = std
    return result

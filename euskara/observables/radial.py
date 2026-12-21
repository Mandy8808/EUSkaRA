"""Spherical-shell and time averages of Cartesian simulation data."""

from collections.abc import Mapping
from typing import NamedTuple

import numpy as np

__all__ = ["angular_average", "temporal_average"]


def angular_average(density, coordinates, radial_edges, center=(0, 0, 0)):
    """Approximate an angular average using equal-volume Cartesian cells.

    Parameters
    ----------
    density : array_like
        Real, finite density with shape (nx, ny, nz) or (nt, nx, ny, nz).
    coordinates : sequence or mapping
        Three uniformly spaced increasing coordinate vectors (or sparse ij
        grids returned by RealGrid); mappings must contain x, y and z.
    radial_edges : array_like
        Increasing nonnegative shell edges. The outer edge must fit inside
        the coordinate-center bounds of the grid, measured from ``center``.
    center : array_like, optional
        Fixed Cartesian center; no periodic wrapping is performed.

    Returns
    -------
    radii, profiles, counts : ndarray
        Shell midpoints, mean density (nr,) or (nt, nr), and cell counts (nr,).
        Shells are left-closed/right-open, including the final outer edge.
        Empty shells return NaN. This is a finite-thickness volume average,
        not an interpolated surface quadrature.
    """
    shells = _shell_grid(coordinates, radial_edges, center)
    values = np.asarray(density)
    if values.ndim not in (3, 4) or values.shape[-3:] != shells.shape:
        raise ValueError("density must have shape (nx, ny, nz) or (nt, nx, ny, nz)")
    if np.iscomplexobj(values) or not np.isfinite(values).all():
        raise ValueError("density must be real and finite; compute abs(psi)**2 first")

    snapshots = values[None] if values.ndim == 3 else values
    profiles = np.empty((len(snapshots), len(shells.counts)))
    for i, snapshot in enumerate(snapshots):
        profiles[i] = _shell_mean(snapshot.ravel()[shells.selected], shells)
    return shells.radii, profiles[0] if values.ndim == 3 else profiles, shells.counts


class _ShellGrid(NamedTuple):
    shape: tuple
    radii: np.ndarray
    counts: np.ndarray
    selected: np.ndarray
    indices: np.ndarray
    distances: np.ndarray


def _shell_mean(values, shells):
    counts = shells.counts
    sums = np.bincount(shells.indices, weights=values, minlength=len(counts))
    return np.divide(sums, counts, out=np.full(len(counts), np.nan), where=counts > 0)


def _shell_grid(coordinates, radial_edges, center):
    """Use one assignment of cells to complete shells for all measurements."""
    axes = [coordinates[a] for a in "xyz"] if isinstance(coordinates, Mapping) else coordinates
    if len(axes) != 3:
        raise ValueError("coordinates must contain three axes")

    vectors = []
    for i, axis in enumerate(axes):
        axis = np.asarray(axis, dtype=float)
        if axis.ndim != 1 and not (
            axis.ndim == 3 and all(axis.shape[j] == 1 for j in range(3) if j != i)
        ):
            raise ValueError("coordinates must be vectors or sparse ij grids")
        axis = axis.reshape(-1)

        delta = np.diff(axis)
        if (axis.size < 2 or not np.isfinite(axis).all() or np.any(delta <= 0)
                or not np.allclose(delta, delta[0], rtol=1e-7, atol=0)):
            raise ValueError("each coordinate axis must be finite, increasing and uniform")
        vectors.append(axis)

    center = np.asarray(center, dtype=float)
    if center.shape != (3,) or not np.isfinite(center).all():
        raise ValueError("center must contain three finite coordinates")

    edges = np.asarray(radial_edges, dtype=float)
    if (edges.ndim != 1 or edges.size < 2 or not np.isfinite(edges).all()
            or edges[0] < 0 or np.any(np.diff(edges) <= 0)):
        raise ValueError("radial_edges must be finite, nonnegative and strictly increasing")

    limit = min(min(v[-1] - c, c - v[0]) for v, c in zip(vectors, center))
    if edges[-1] > limit:
        raise ValueError("radial_edges extend beyond complete spheres inside the grid")

    xyz = np.meshgrid(*vectors, indexing="ij", sparse=True)
    radius = np.sqrt(sum((a - c)**2 for a, c in zip(xyz, center))).ravel()
    indices = np.searchsorted(edges, radius, side="right") - 1
    indices[radius == edges[-1]] = edges.size - 2
    selected = (radius >= edges[0]) & (radius <= edges[-1])
    indices = indices[selected]
    nr = edges.size - 1
    counts = np.bincount(indices, minlength=nr)
    return _ShellGrid(tuple(v.size for v in vectors), edges[:-1] + np.diff(edges)/2,
                      counts, selected, indices, radius[selected])


def temporal_average(profiles, times, *, t_start=None, t_end=None, cumulative=False):
    """Time-weighted trapezoidal mean along the leading sample axis.

    Times must be finite, strictly increasing and contain at least two samples.
    Bounds default to the first/last time and must lie within the sampled
    interval with t_start < t_end. Boundary profiles are linearly interpolated.
    NaN values propagate (including empty radial shells); infinities and complex
    input are rejected. With cumulative=True return (sample_times, means),
    including interpolated endpoints; the first mean is NaN because its time
    interval has zero duration. Otherwise return the interval mean.
    """
    values = np.asarray(profiles)
    times = np.asarray(times, dtype=float)
    if (times.ndim != 1 or times.size < 2 or not np.isfinite(times).all()
            or np.any(np.diff(times) <= 0)):
        raise ValueError("times must contain at least two finite, strictly increasing samples")
    if values.ndim < 1 or values.shape[0] != times.size:
        raise ValueError("profiles leading axis must match times")
    if np.iscomplexobj(values) or np.isinf(values).any():
        raise ValueError("profiles must be real without infinities")

    values = values.astype(float)
    start = times[0] if t_start is None else float(t_start)
    end = times[-1] if t_end is None else float(t_end)
    if not (times[0] <= start < end <= times[-1]):
        raise ValueError("require times[0] <= t_start < t_end <= times[-1]")

    def at(t):
        j = np.searchsorted(times, t)
        if times[j] == t:
            return values[j]
        weight = (t - times[j - 1]) / (times[j] - times[j - 1])
        return (1 - weight) * values[j - 1] + weight * values[j]

    inside = (times > start) & (times < end)
    sample_times = np.concatenate(([start], times[inside], [end]))
    samples = np.concatenate((at(start)[None], values[inside], at(end)[None]), axis=0)
    widths = np.diff(sample_times).reshape((-1,) + (1,) * (values.ndim - 1))
    areas = widths * (samples[:-1] + samples[1:]) / 2
    if not cumulative:
        return np.sum(areas, axis=0) / (end - start)

    means = np.full(samples.shape, np.nan)
    durations = (sample_times[1:] - start).reshape((-1,) + (1,) * (values.ndim - 1))
    means[1:] = np.cumsum(areas, axis=0) / durations
    return sample_times, means

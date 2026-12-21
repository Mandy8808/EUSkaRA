"""Common potential zero for the numerical and equilibrium carriers."""
import numpy as np
from scipy.ndimage import shift

from ..io.analysis import iter_output


def potential_offset(equilibrium_density, equilibrium_potential, mean_potential):
    """Density-weighted mean of U_num - U_eq on a common equal-volume grid.

    Supply the mean numerical potential in the remnant frame over the same
    time interval as the field spectrum. Use the resulting additive constant
    once for all equilibrium energies. Perturbation eigenvalues are unchanged.
    """
    n, u, v = map(np.asarray, (equilibrium_density, equilibrium_potential, mean_potential))
    if (n.shape != u.shape or n.shape != v.shape or n.ndim == 0
            or any(a.dtype.kind not in "iuf" or not np.isfinite(a).all() for a in (n, u, v))
            or np.any(n < 0) or not np.any(n > 0)):
        raise ValueError("Need finite real arrays on a common grid with positive total weight")
    n = n.astype(float, copy=False)
    return float(np.sum(n*(v.astype(float, copy=False)-u))/n.sum())


def _mean_potential(run, times, centers):
    """Stream a trapezoidal mean in the first remnant frame, without wrapping."""
    start, end = times[0], times[-1]
    previous = total = None
    for sample in iter_output(run, "volume_phi"):
        t = sample["time"][0]
        if previous is None and t > start:
            return None
        axes = [sample["coordinates"][a] for a in "xyz"]
        values = sample["data"][0]
        if (values.shape != tuple(map(len, axes)) or np.iscomplexobj(values)
                or not np.isfinite(values).all()):
            raise ValueError("Expected a finite real potential volume")
        if previous is None:
            grid = axes
            dx = np.array([a[1]-a[0] for a in axes])
            if any(d <= 0 or not np.allclose(np.diff(a), d) for a, d in zip(axes, dx)):
                raise ValueError("Potential requires a uniform Cartesian grid")
        elif any(not np.array_equal(a, b) for a, b in zip(grid, axes)):
            raise ValueError("Potential samples must share a grid")
        center = np.array([np.interp(t, times, col) for col in centers.T])
        values = values.astype(float, copy=False)
        if not np.array_equal(center, centers[0]):
            values = shift(values, (centers[0]-center)/dx, order=1, cval=np.nan, prefilter=False)
        if previous is not None and t > start:
            a = max(start, previous_time)
            b = min(end, t)
            f = ((a-previous_time)+(b-previous_time))/(2*(t-previous_time))
            if total is None:
                total = np.zeros_like(values)
            total += ((1-f)*previous + f*values)*(b-a)
            if t >= end:
                xyz = np.meshgrid(*grid, indexing="ij", sparse=True)
                distance = np.sqrt(sum((x-c)**2 for x, c in zip(xyz, centers[0])))
                valid = np.isfinite(total)
                if valid.any():
                    return distance[valid], total[valid]/(end-start)
                return None
        previous_time, previous = t, values
    return None

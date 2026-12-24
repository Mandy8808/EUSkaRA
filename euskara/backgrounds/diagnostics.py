"""Checks on radial equilibria, always in the original background units."""
import numpy as np
from scipy.integrate import simpson


def particle_numbers(r, profiles, gamma=0):
    """Integrate each physical density separately, including the radial ansatz."""
    return 4*np.pi*simpson((np.asarray(profiles)*r**gamma)**2 * r**2, x=r, axis=-1)


def node_radii(r, profiles, threshold=1e-7):
    """Locate interior sign changes, excluding the imposed outer zero and tails."""
    roots = []
    for row in profiles:
        keep = np.flatnonzero(abs(row[:-1]) > threshold*np.max(abs(row)))
        flips = np.flatnonzero(np.diff(np.signbit(row[keep])))
        left, right = keep[flips], keep[flips+1]
        roots.append(r[left] - row[left]*(r[right]-r[left])/(row[right]-row[left]))
    return roots


def audit_nodes(r, profiles, expected):
    """Check branch identity across three relative thresholds and two samplings."""
    for stride in (1, 2):
        for cutoff in (1e-6, 1e-7, 1e-8):
            radii = node_radii(r[::stride], profiles[:, ::stride], cutoff)
            counts = tuple(map(len, radii))
            if counts != tuple(expected):
                raise RuntimeError(f"Unexpected nodes {counts}, expected {tuple(expected)} "
                                   f"at threshold {cutoff} and stride {stride}")


__all__ = ["particle_numbers", "node_radii", "audit_nodes"]

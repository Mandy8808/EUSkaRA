"""Orthographic camera in the selected plane's coordinate system."""
from itertools import product

import numpy as np


def _smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3 - 2*x)


def _basis(azimuth, elevation, plane):
    a, e = np.deg2rad([azimuth, elevation])
    ca, sa = np.cos(a), np.sin(a)
    ce, se = np.cos(e), np.sin(e)
    # Right, up, towards the observer. XZ is an odd permutation of XYZ.
    basis = np.array([[ca, sa, 0.], [-sa*se, ca*se, ce], [sa*ce, -ca*ce, se]])
    if plane == "xz":
        basis[:, 2] *= -1
    return basis


def _camera(movie, density, index):
    from ...postprocessing.profiles import _center

    center = movie.center
    if isinstance(center, str):
        focus = (movie.middle if center == "box"
                 else _center(center, density, movie.axes))
    else:
        focus = np.asarray(center)[movie.permutation]
    length = movie.side
    span = movie.span or length.min()
    target = np.clip(focus, movie.middle - (length-span)/2, movie.middle + (length-span)/2)
    if movie.mode == "transition":
        elapsed = (index - movie.cut) / movie.fps
        zoom = _smooth(2 * elapsed / movie.transition_seconds)
        tilt = _smooth(2 * elapsed / movie.transition_seconds - 1)
        initial = movie.middle.copy()
        initial[2] = movie.axes[2][movie.depth]
        center = initial + (target - initial) * np.array([zoom, zoom, tilt])
        span = length.max() + (span - length.max()) * zoom
        elevation = 90 + (movie.elevation - 90) * tilt
        azimuth = tilt * movie.azimuth + 360 * max(0., elapsed - movie.transition_seconds) / movie.orbit_seconds
    else:
        center, tilt = target, 1.
        elevation = movie.elevation
        azimuth = movie.azimuth + 360 * index / (movie.fps * movie.orbit_seconds)
    return center, span, _basis(azimuth, elevation, movie.plane), tilt


def _outline(ax, span, basis, order, opacity, color):
    # Project the very same cube and basis used for the integration.
    for corner in product([-.5, .5], repeat=3):
        for axis in range(3):
            if corner[axis] < 0:
                segment = np.array([corner, corner + np.eye(3)[axis]]) * span
                projected = segment @ basis.T
                alpha = (.58 if projected[:, 2].mean() > 0 else .22) * opacity
                ax.plot(*projected[:, :2].T, lw=.7, color=color, alpha=alpha)
    for label, (u, v) in zip(order, basis[:2].T):
        if np.hypot(u, v) < .1:
            continue
        x, y = (.09, .05) if ax.get_position().x0 > .5 else (-.035, .12)
        ax.annotate("", (x+.064*u, y+.064*v), (x, y), xycoords="axes fraction", annotation_clip=False,
                    arrowprops=dict(arrowstyle="->", color=color, alpha=opacity, lw=1))
        ax.text(x+.083*u, y+.083*v, label, color=color, alpha=opacity,
                ha="center", va="center", transform=ax.transAxes)

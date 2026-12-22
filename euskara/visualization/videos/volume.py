"""Emission–absorption rendering for saved Cartesian density fields.

Based on the Figure 10 ray-marching approach. Rays and the overlaid box use
the same physical lengths. The opacity transfer is independent of ray step.
"""
import numpy as np
from matplotlib.colors import LogNorm
from numba import njit, prange

from .camera import _outline


@njit(inline="always")
def _trilinear(values, x, y, z):
    nx, ny, nz = values.shape
    x = max(0., min(x, nx-1.))
    y = max(0., min(y, ny-1.))
    z = max(0., min(z, nz-1.))
    i, j, k = min(int(x), nx-2), min(int(y), ny-2), min(int(z), nz-2)
    a, b, c = x-i, y-j, z-k
    left = ((1-b)*((1-c)*values[i, j, k] + c*values[i, j, k+1])
            + b*((1-c)*values[i, j+1, k] + c*values[i, j+1, k+1]))
    right = ((1-b)*((1-c)*values[i+1, j, k] + c*values[i+1, j, k+1])
             + b*((1-c)*values[i+1, j+1, k] + c*values[i+1, j+1, k+1]))
    return (1-a)*left + a*right


@njit(parallel=True, cache=True)
def _rays(values, origin, spacing, center, basis, span, width, resolution,
          colors, background, opacity, zslice, tilt):
    image = np.empty((resolution, resolution, 3), np.float32)
    pixel = width / resolution
    step = .65 * spacing.min()
    lo = center - span/2
    hi = center + span/2
    direction = basis[2]
    lamp = .55*direction + .66*basis[1] - .51*basis[0]
    for row in prange(resolution):
        y = (row + .5 - resolution/2) * pixel
        for col in range(resolution):
            x = (col + .5 - resolution/2) * pixel
            # Intersect a parallel ray with the physical box.
            near, far = span, -span
            p = np.empty(3)
            for k in range(3):
                p[k] = center[k] + x*basis[0, k] + y*basis[1, k]
                d = direction[k]
                if abs(d) < 1e-12:
                    if p[k] < lo[k] or p[k] > hi[k]:
                        near = -2*span
                else:
                    a, b = (lo[k]-p[k])/d, (hi[k]-p[k])/d
                    near = min(near, max(a, b))
                    far = max(far, min(a, b))
            transmission = 1.
            red = green = blue = 0.
            plane = -2*span
            if tilt < 1. and abs(direction[2]) > 1e-12:
                plane = (zslice-p[2])/direction[2]
            while near > far and transmission > .003:
                ds = min(step, near-far)
                if near >= plane >= near-ds:
                    t = plane
                    plane = -2*span
                    alpha = 1.-tilt
                else:
                    t = near - ds/2
                    near -= ds
                    alpha = -1.
                q = _trilinear(values,
                    (p[0] + t*direction[0] - origin[0])/spacing[0],
                    (p[1] + t*direction[1] - origin[1])/spacing[1],
                    (p[2] + t*direction[2] - origin[2])/spacing[2])
                q = min(1., max(0., q))
                if alpha < 0:
                    alpha = 1. - np.exp(-opacity * tilt * (.12*q**3 + .88*q**9) * ds / span)
                index = int(q * (len(colors)-1))
                # A shallow directional light brings out gradients in extended
                # clouds. It is disabled for the plane and in the brightest core.
                weight = transmission * alpha
                if alpha > .003 and tilt > 0. and q < .98:
                    gx = (p[0] + t*direction[0] - origin[0])/spacing[0]
                    gy = (p[1] + t*direction[1] - origin[1])/spacing[1]
                    gz = (p[2] + t*direction[2] - origin[2])/spacing[2]
                    dx = (_trilinear(values, gx+1, gy, gz) - _trilinear(values, gx-1, gy, gz))/spacing[0]
                    dy = (_trilinear(values, gx, gy+1, gz) - _trilinear(values, gx, gy-1, gz))/spacing[1]
                    dz = (_trilinear(values, gx, gy, gz+1) - _trilinear(values, gx, gy, gz-1))/spacing[2]
                    length = np.sqrt(dx*dx + dy*dy + dz*dz) + 1e-10
                    light = -(dx*lamp[0] + dy*lamp[1] + dz*lamp[2]) / length
                    weight *= 1. + tilt * min(1., (.98 - q)*8.) * (.55*max(0., light) - .24)
                red += weight * colors[index, 0]
                green += weight * colors[index, 1]
                blue += weight * colors[index, 2]
                transmission *= 1.-alpha
            image[row, col, 0] = min(1., red + transmission * background)
            image[row, col, 1] = min(1., green + transmission * background)
            image[row, col, 2] = min(1., blue + transmission * background)
    return image


def _volume(fig, rect, movie, density, camera):
    center, span, basis, tilt = camera
    width = span * (1 + .78 * tilt)
    size = int(round(movie.height * rect[3]))
    colors = movie.cmap(np.linspace(0, 1, 256))[:, :3].copy()
    low, high = movie.norm.vmin, movie.norm.vmax
    values = np.clip(density, low, high).astype(np.float32, copy=False)
    if isinstance(movie.norm, LogNorm):
        np.log10(values, out=values)
        low, high = np.log10([low, high])
    values -= low
    values /= high - low
    rgb = _rays(values, np.array([a[0] for a in movie.axes]), movie.spacing,
                center, basis, span, width, size, colors, float(movie.background == "white"),
                movie.opacity, movie.axes[2][movie.depth], tilt)
    ax = fig.add_axes(rect)
    ax.imshow(rgb, extent=(-width/2, width/2, -width/2, width/2),
              origin="lower", interpolation="bilinear")
    ax.set(xlim=(-width/2, width/2), ylim=(-width/2, width/2))
    ax.set_axis_off()
    _outline(ax, span, basis, movie.order, tilt, movie.ink)
    return ax

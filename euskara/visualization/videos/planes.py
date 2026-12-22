"""Density slices, optional real field arrows, and component cuts."""
import numpy as np
from matplotlib.ticker import MaxNLocator


def _polarization(field, components):
    """Project Re(psi)/sqrt(n) in a user-selected component basis."""
    if (field.ndim != 3 or len(components) != 2 or components[0] == components[1]
            or any(isinstance(i, bool) or not isinstance(i, (int, np.integer))
                   or not 0 <= i < len(field) for i in components)):
        raise ValueError("Polarization needs two distinct valid psi components. "
                         "Disable polarization for scalar fields or density data.")
    density = np.sum(np.abs(field)**2, axis=0)
    mask = density > 1e-3 * density.max()
    inv = np.divide(1., np.sqrt(density), out=np.zeros_like(density, dtype=float), where=mask)
    return density, field[components[0]].real * inv, field[components[1]].real * inv


def _map(fig, rect, movie, density, field, *, focus=None, span=None, alpha=1.):
    """Respect the order of the stored axes, including non-XY planes."""
    ax = fig.add_axes(rect)
    x, y = movie.axes[:2]
    dx, dy = movie.spacing[:2] / 2
    extent = (x[0]-dx, x[-1]+dx, y[0]-dy, y[-1]+dy)
    ax.imshow(density.T, origin="lower", extent=extent, interpolation="bilinear",
              norm=movie.norm, cmap=movie.cmap)
    if movie.components is not None and field is not None:
        _, u, v = _polarization(field, movie.components)
        step = max(1, int(np.ceil(max(density.shape) / 25)))
        sample = np.s_[::step, ::step]
        ax.quiver(x[::step], y[::step], u[sample].T, v[sample].T, angles="xy",
                  color="#ffac59", pivot="mid", scale=21, width=.004,
                  alpha=.9 * alpha, minlength=0)
    if focus is not None:
        ax.set(xlim=(focus[0]-span/2, focus[0]+span/2),
               ylim=(focus[1]-span/2, focus[1]+span/2))
    ax.set(xlabel=movie.order[0], ylabel=movie.order[1])
    ax.xaxis.set_major_locator(MaxNLocator(5))
    ax.yaxis.set_major_locator(MaxNLocator(5))
    return ax


def _profiles(fig, movie, field):
    """Profiles at the actual grid point nearest the transverse origin."""
    x, y = movie.axes[:2]
    j = np.argmin(np.abs(y))
    lines = field[:, :, j]
    high = movie.norm.vmax
    low = movie.norm.vmin or high * 1e-6
    linear, log, real = [fig.add_axes(rect) for rect in (
        [.58, .565, .16, .245], [.815, .565, .16, .245], [.58, .195, .395, .235])]
    log.set_yscale("log")
    linear.set(ylim=(0, 1.05 * high), title=r"$|\psi_j|^2$  ·  linear")
    log.set(ylim=(low, 1.05 * high), title=r"$|\psi_j|^2$  ·  log")
    real.set(ylim=(-1.05*np.sqrt(high), 1.05*np.sqrt(high)), ylabel=r"$\mathrm{Re}\,\psi_j$",
             xlabel=f"{movie.order[0]}    ({movie.order[1]} = {y[j]:.4g})")
    for k, line in enumerate(lines):
        color = ("#4eb4ed", "#f15b88", "#ebaa32", "#4aae88", "#9984f8")[k % 5]
        part = np.abs(line)**2
        linear.plot(x, part, color=color)
        if part.max() > 0:
            log.plot(x, np.where(part > 0, part, np.nan), color=color)
        real.plot(x, line.real, color=color, label=rf"$\psi_{{{k}}}$")
    for ax in (linear, log, real):
        ax.set_xlim(x[0], x[-1])
        ax.xaxis.set_major_locator(MaxNLocator(4))
        ax.grid(alpha=.12)
    real.legend(loc="upper center", ncol=min(5, len(lines)), frameon=False, fontsize=9)

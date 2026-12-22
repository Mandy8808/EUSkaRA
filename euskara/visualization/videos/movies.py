"""Scientific movie layouts for Visualization.movie."""
from contextlib import ExitStack, contextmanager
from numbers import Integral
from pathlib import Path

import matplotlib as mpl
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from ...io import available_outputs, read_grid
from .camera import _camera
from .export import _html, _save
from .planes import _map, _profiles, _polarization
from .timeline import _Stream, _density, _sample, _schedule, _transition


class Movie:
    """Prepare a fixed-scale animation from saved samples, without running a simulation.

    Select saved positions with a positive-step slice. A frame advances one saved
    interval in 1/fps seconds, or frames_per_sample/fps with interpolation.
    The transition uses a frozen final volume by default. Camera angles are in
    degrees, durations in video seconds and span in physical grid units.
    """

    def __init__(self, run, mode="plane", *, plane="xy", polarization=False,
                 samples=slice(None), fps=30, frames_per_sample=1, height=720,
                 title=None, cmap="inferno", scale="log", limits=None, background="black",
                 center="box", span=None, azimuth=30., elevation=24., opacity=32.,
                 transition_seconds=4., orbit_seconds=12., freeze=True, omegas=None):
        if mode not in ("plane", "profiles", "volume", "split", "transition"):
            raise ValueError("Choose plane, profiles, volume, split or transition")
        if plane not in ("xy", "xz", "yz"):
            raise ValueError("Choose xy, xz or yz")
        if scale not in ("linear", "log") or background not in ("black", "white"):
            raise ValueError("Use scale='linear' or 'log' and background='black' or 'white'")
        if any(isinstance(v, bool) or not isinstance(v, Integral) or v < 1
               for v in (fps, frames_per_sample, height)) or height % 2:
            raise ValueError("fps, frames_per_sample and height must be positive integers, height even")
        if not isinstance(samples, slice) or (samples.step is not None and samples.step <= 0):
            raise ValueError("samples must be a positive-step slice of saved positions")
        if (not np.isfinite([transition_seconds, orbit_seconds, opacity, azimuth, elevation]).all()
                or min(transition_seconds, orbit_seconds, opacity) <= 0 or abs(elevation) > 90):
            raise ValueError("Invalid camera duration, opacity or angle")
        if isinstance(center, str):
            if center not in ("box", "peak", "com"):
                raise ValueError("Use center='box', 'peak', 'com' or an XYZ position")
        elif np.shape(center) != (3,) or not np.isfinite(center).all():
            raise ValueError("center must contain three finite XYZ coordinates")
        self.mode, self.plane = mode, plane
        self.fps, self.height = fps, height
        self.width = 2 * round(height * 8 / 9)
        self.title = title or {"plane": "Density slice", "profiles": "Field components",
            "volume": "Density volume", "split": "Density slice and volume",
            "transition": "From slice to volume"}[mode]
        self.background = background
        self.ink = "white" if background == "black" else "black"
        self.cmap = mpl.colormaps[cmap]
        self.center, self.span = center, span
        self.azimuth, self.elevation, self.opacity = azimuth, elevation, opacity
        self.transition_seconds, self.orbit_seconds = transition_seconds, orbit_seconds
        self.order = plane + next(a for a in "xyz" if a not in plane)
        self.permutation = ["xyz".index(a) for a in self.order]
        self.components = None
        if polarization is not False:
            if mode == "volume":
                raise ValueError("Polarization arrows require a plane. Use split for a volume alongside it.")
            if polarization is True:
                self.components = self.permutation[:2]
            elif isinstance(polarization, (tuple, list)):
                self.components = tuple(polarization)
            else:
                raise ValueError("Use polarization=False, True or a pair of component indices")
        self.omegas = None if omegas is None else np.asarray(omegas, dtype=float)
        if omegas is not None and mode != "profiles" and self.components is None:
            raise ValueError("omegas affects only component profiles or polarization arrows")

        run = Path(run)
        streams = available_outputs(run)
        grid = read_grid(run)
        self.axes = [np.asarray(grid[a], dtype=float) for a in self.order]
        for x in self.axes:
            if (len(x) < 2 or not np.isfinite(x).all() or x[1] <= x[0]
                    or not np.allclose(np.diff(x), x[1] - x[0])):
                raise ValueError("Movies require a uniform, increasing Cartesian grid")
        self.spacing = np.array([x[1]-x[0] for x in self.axes])
        self.side = self.spacing * [len(x) for x in self.axes]
        self.middle = np.array([.5*(x[0]+x[-1]) for x in self.axes])
        if span is not None and not 0 < span <= self.side.min():
            raise ValueError("span must fit inside the saved box")
        if mode == "transition" and span is None:
            self.span = .55 * self.side.min()

        def choose(prefix, need_psi):
            names = [prefix + "_psi"] if need_psi else [prefix + "_rho", prefix + "_psi"]
            return next((name for name in names if name in streams), None)

        need_psi = mode == "profiles" or self.components is not None
        planar = choose("plane_" + plane, need_psi)
        volume = choose("volume", need_psi and (mode != "transition" or not planar))
        if mode in ("volume", "split", "transition") and not volume:
            raise ValueError("Save volume_psi for arrows or volume_rho / volume_psi for 3D views")
        primary = volume if mode in ("volume", "split") else planar or volume
        if not primary:
            raise ValueError(f"Save plane_{plane}_psi or volume_psi for profiles/arrows, "
                             "or save a density plane for a plain movie")
        main = _Stream(run, primary, streams[primary], grid)
        z = self.axes[2]
        fixed = streams[primary].get("fixed_coordinates", {}).get(self.order[2])
        self.depth = (int(np.argmin(abs(z-fixed))) if fixed is not None
                      else len(z)//2 if not main.selective else int(np.argmin(abs(z))))
        positions = np.arange(len(main.t))[samples]
        if not len(positions):
            raise ValueError("No saved samples selected")
        self.cut = None
        self._sources = [main]
        if mode == "transition":
            vol = main
            if primary != volume:
                vol = _Stream(run, volume, streams[volume], grid)
                self._sources.append(vol)
            duration = max(2, round((transition_seconds + orbit_seconds)*fps))
            self._frames, self.cut = _transition(main, vol, positions, freeze, duration, frames_per_sample)
        else:
            self._frames = list(_schedule(main, positions, frames_per_sample))
            if mode in ("volume", "split") and len(positions) == 1:
                self._frames *= max(1, round(orbit_seconds * fps))
        self.time = np.array([(1-a)*s.t[i] + a*s.t[j] for s, i, j, a in self._frames])

        with self._readers() as readers:
            if need_psi:
                field = self._orient(readers[main](positions[0]), main)
                if self.components is not None:
                    _polarization(self._slice(field, main), self.components)
                if self.omegas is not None and (self.omegas.shape != (len(field),)
                                                or not np.isfinite(self.omegas).all()):
                    raise ValueError("Supply one finite angular frequency per component")
            if limits is None:
                # A single physical scale avoids flicker and false changes in contrast.
                high = max(float(_density(readers[s](i), s.psi).max())
                           for s in self._sources
                           for i in sorted({i for source, i, _, _ in self._frames if source is s}
                                        | {j for source, _, j, _ in self._frames if source is s}))
                high = high or 1.
                limits = (high * 1e-6 if scale == "log" else 0., high)
        low, high = limits
        if not np.isfinite(limits).all() or not 0 <= low < high or (scale == "log" and low == 0):
            raise ValueError("Use ordered density limits and a positive lower bound for log scale")
        norm = mpl.colors.LogNorm if scale == "log" else mpl.colors.Normalize
        self.norm = norm(low, high, clip=True)

    def __len__(self):
        return len(self._frames)

    @contextmanager
    def _readers(self):
        with ExitStack() as stack:
            yield {s: stack.enter_context(s.open()) for s in self._sources}

    def _orient(self, field, stream):
        if not stream.volume:
            return field
        order = self.permutation
        return field.transpose([0] + [i+1 for i in order] if stream.psi else order)

    def _slice(self, field, stream):
        return field[..., self.depth] if stream.volume else field

    def _figure(self):
        dpi = self.height / 6
        fig = Figure(figsize=(self.width/dpi, 6), dpi=dpi, facecolor=self.background)
        FigureCanvasAgg(fig)
        return fig

    def _draw(self, fig, index, readers):
        fig.clear()
        source, i, j, a = self._frames[index]
        field = self._orient(_sample(readers[source], source, i, j, a), source)
        density = _density(field, source.psi)
        plane = self._slice(field, source) if source.psi else None
        tau = self.time[index]
        if plane is not None and self.omegas is not None:
            plane = plane * np.exp(1j * self.omegas[:, None, None] * tau)
        style = {"axes.facecolor": self.background, "text.color": self.ink,
                 "xtick.color": self.ink, "ytick.color": self.ink, "axes.edgecolor": self.ink,
                 "axes.labelcolor": self.ink, "font.size": 10, "text.usetex": False,
                 "axes.grid": False, "font.family": "DejaVu Sans"}
        with mpl.rc_context(style):
            fig.text(.5, .95, self.title, ha="center", va="center", size=16)
            progress = (index+1)/len(self)
            fig.add_artist(mpl.lines.Line2D([.34, .64], [.90]*2, color="#666666", lw=2))
            fig.add_artist(mpl.lines.Line2D([.34, .34+.30*progress], [.90]*2, color="#e99445", lw=2))
            fig.text(.665, .9, f"t = {tau:.6g}", va="center", size=11)
            self._layout(fig, index, density, plane, source)

    def _layout(self, fig, index, density, field, source):
        mode = self.mode
        duo = mode in ("split", "profiles")
        rect = [.057 if duo else .286, .16, .388, .69]
        label = f"{self.order[2]} = {self.axes[2][self.depth]:.5g}"
        if mode == "volume" or (mode == "transition" and index >= self.cut):
            from .volume import _volume
            camera = _camera(self, density, index)
            focus, span, _, tilt = camera
            if tilt == 0:
                _map(fig, rect, self, self._slice(density, source), None, focus=focus, span=span)
            else:
                _volume(fig, rect, self, density, camera)
                label = f"Box side = {span:.5g}"
        else:
            _map(fig, rect, self, self._slice(density, source), field)
            if mode == "profiles":
                _profiles(fig, self, field)
            if mode == "split":
                from .volume import _volume
                _volume(fig, [.537, .16, .388, .69], self, density, _camera(self, density, index))
        bar = fig.add_axes([.467 if duo else .711, .16, .010, .69])
        cb = fig.colorbar(mpl.cm.ScalarMappable(norm=self.norm, cmap=self.cmap), cax=bar)
        cb.ax.tick_params(labelsize=8)
        text = f"Number density  ·  {label}"
        if self.components is not None and (mode != "transition" or index < self.cut):
            text += f"     |     Re ψ arrows  ({self.components[0]}, {self.components[1]})"
        fig.text(.5, .035, text, ha="center", va="center", size=10)

    def preview(self, index=0):
        """Return a Matplotlib Figure for one frame, including negative indexing."""
        index = range(len(self))[index]
        fig = self._figure()
        with self._readers() as readers:
            self._draw(fig, index, readers)
        return fig

    @contextmanager
    def _animation(self):
        fig = self._figure()
        with self._readers() as readers:
            yield FuncAnimation(fig, lambda i: self._draw(fig, i, readers),
                                frames=len(self), interval=1000/self.fps, cache_frame_data=False)

    def html(self):
        """Render a short inline animation without an external encoder."""
        with self._animation() as anim:
            return _html(anim)

    def save(self, filename, *, overwrite=False):
        """Write a standalone HTML or H.264 MP4 movie and return its path."""
        return _save(self._animation, filename, self.fps, overwrite=overwrite, dpi=self.height/6)

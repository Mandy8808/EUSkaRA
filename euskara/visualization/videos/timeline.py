"""One-frame readers and physical-time handling for video layouts."""
from contextlib import contextmanager
from functools import lru_cache

import numpy as np

from ...io.reading import _open_stream
from ...io.analysis import validate_times


class _Stream:
    """Keep calendars in memory, open one archive per pass, cache adjacent fields."""

    def __init__(self, path, name, metadata, grid):
        self.path, self.name = path, name
        self.psi = metadata["variable"] == "psi"
        self.volume = metadata["geometry"] == "volume"
        self.shape = tuple(len(grid[a]) for a in metadata["axes"])
        self.selective = (path / "output_manifest.json").is_file()
        self.metadata = metadata
        with _open_stream(path, name, metadata) as (indices, times, _, _):
            self.ids = indices
            self.t = validate_times(times)
        if self.ids.shape != self.t.shape or np.any(np.diff(self.ids) <= 0):
            raise ValueError(f"Invalid snapshot indices for {name}")

    @contextmanager
    def open(self):
        """Read by saved position. Never retain all frames of a long simulation."""
        with _open_stream(self.path, self.name, self.metadata) as (ids, times, _, load):
            if not np.array_equal(ids, self.ids) or not np.array_equal(times, self.t):
                raise ValueError(f"Saved calendar changed for {self.name}, prepare the movie again")

            @lru_cache(maxsize=2)
            def read(i):
                field = load(ids[i])
                shape = field.shape[1:] if self.psi else field.shape
                if shape != self.shape or not np.isfinite(field).all():
                    raise ValueError(f"Invalid field shape or nonfinite values in {self.name}")
                if not self.psi and (np.iscomplexobj(field) or np.any(field < 0)):
                    raise ValueError("Density must be real and nonnegative")
                return field

            try:
                yield read
            finally:
                read.cache_clear()


def _density(field, psi):
    return np.sum(np.abs(field)**2, axis=0) if psi else field


def _sample(read, stream, i, j, weight):
    """Interpolate complex fields after aligning the phase of each component."""
    a = read(i)
    if i == j or weight == 0:
        return a
    b = read(j)
    if not stream.psi:
        return (1 - weight) * a + weight * b
    axes = tuple(range(1, a.ndim))
    phase = np.angle(np.sum(a.conj() * b, axis=axes, keepdims=True))
    return ((1 - weight) * a * np.exp(1j * weight * phase)
            + weight * b * np.exp(-1j * (1 - weight) * phase))


def _schedule(stream, positions, between):
    """Use each selected snapshot, including the endpoint, once."""
    for i, j in zip(positions[:-1], positions[1:]):
        for n in range(between):
            yield stream, i, j, n / between
    yield stream, positions[-1], positions[-1], 0.


def _transition(plane, volume, positions, freeze, duration, between):
    """Join the two histories at the same original snapshot and physical time."""
    common, p, v = np.intersect1d(plane.ids[positions], volume.ids, return_indices=True)
    if not common.size:
        raise ValueError("Transition needs a plane and volume at a common saved snapshot")
    if not np.allclose(plane.t[positions[p]], volume.t[v], atol=1e-12, rtol=1e-12):
        raise ValueError("Plane and volume have inconsistent physical times")
    if p[-1] != len(positions) - 1:
        raise ValueError("The last selected plane needs a matching volume. Adjust samples.")
    start = -1 if freeze else 0
    intro = list(_schedule(plane, positions[:p[start]+1], between))[:-1]
    if freeze:
        orbit = [(volume, v[-1], v[-1], 0.)] * (duration + 1)
    else:
        if v[0] == v[-1]:
            raise ValueError("An evolving transition requires multiple volumes. Use freeze=True.")
        # Use the actual volume clock throughout the moving camera sequence.
        t = volume.t
        orbit = []
        for tau in np.linspace(t[v[0]], t[v[-1]], duration + 1):
            i = min(np.searchsorted(t, tau, side="right") - 1, len(t) - 2)
            orbit.append((volume, i, i+1, (tau - t[i]) / (t[i+1] - t[i])))
    return intro + orbit, len(intro)

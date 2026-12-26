"""Physical radial amplitudes for simulation initial conditions."""
from dataclasses import dataclass, field, replace
import json
from pathlib import Path
import numpy as np

from .asymptotics import _extend_result
from .diagnostics import particle_numbers


def _real(value):
    array = np.asarray(value)
    if array.dtype.kind not in 'iuf' or not np.isfinite(array).all():
        raise ValueError("Expected finite real numeric profile data")
    return array.astype(float, copy=False)


def _grid(r):
    r = _real(r)
    if r.ndim != 1 or len(r) < 3 or r[0] != 0 or np.any(np.diff(r) <= 0):
        raise ValueError("Radii must start at zero and increase strictly")
    return r


@dataclass
class RadialProfile:
    """Physical signed amplitudes on one grid, with components on the first axis.

    The radial factor r**gamma is already included. The potential is shared
    and betas are the stationary energies. Derivatives use the current radius
    units. Diagnostics in tail always refer to the background calculation.
    """
    r: np.ndarray
    profiles: np.ndarray
    betas: np.ndarray
    units: str = "evolution"
    coupling: float = 0.
    derivatives: np.ndarray | None = None
    potential: np.ndarray | None = None
    potential_derivative: np.ndarray | None = None
    tail: dict = field(default_factory=dict)
    ell: int | None = None

    def __post_init__(self):
        self.r = _grid(self.r)
        self.profiles = _real(self.profiles)
        self.betas = _real(self.betas)
        if self.ell is not None and (
                isinstance(self.ell, (bool, np.bool_)) or not isinstance(self.ell, (int, np.integer))
                or self.ell < 0 or self.betas.shape != (1,) or self.coupling != 0):
            raise ValueError("An ell-boson profile requires one free scalar multiplet")
        if (self.units not in ("evolution", "background") or self.betas.ndim != 1
                or self.profiles.shape != (len(self.betas), len(self.r))
                or not np.any(self.profiles) or not np.isfinite(self.coupling)):
            raise ValueError("Invalid units, coupling, profile dimensions or empty configuration")
        for key in ("derivatives", "potential", "potential_derivative"):
            value = getattr(self, key)
            if value is not None:
                value = _real(value)
                if value.shape != (self.profiles.shape if key == "derivatives" else self.r.shape):
                    raise ValueError(f"Invalid {key} shape")
                setattr(self, key, value)

    @property
    def particle_numbers(self):
        """Integrate each physical density in the current units."""
        return particle_numbers(self.r, self.profiles)

    def to_units(self, units):
        """Change radius, physical amplitude, coupling and radial derivatives once."""
        if units not in ("background", "evolution"):
            raise ValueError("units must be 'background' or 'evolution'")
        if units == self.units:
            return self
        direction = 1 if units == "evolution" else -1
        length = np.sqrt(2.)**(-direction)
        amplitude = np.sqrt(2*np.pi)**(-direction)
        return replace(self, units=units, r=self.r*length, profiles=self.profiles*amplitude,
                       coupling=self.coupling*(4*np.pi)**direction,
                       derivatives=None if self.derivatives is None else self.derivatives*(amplitude/length),
                       potential_derivative=None if self.potential_derivative is None
                       else self.potential_derivative/length)

    def sample(self, dr, cutoff):
        """Bracket cutoff on a uniform grid without extrapolating the source.

        Include the first sample at or above cutoff. If an extra sample would
        exceed the source domain, choose a spacing that divides cutoff.
        """
        if not np.isfinite([dr, cutoff]).all() or not 0 < dr <= cutoff:
            raise ValueError("Require 0 < dr <= cutoff within the profile support")
        ratio = float(cutoff) / float(dr)
        nearest = round(ratio)
        rtol = 8 * np.finfo(float).eps
        steps = nearest if abs(ratio - nearest) <= rtol * ratio else int(np.ceil(ratio))
        if max(cutoff, steps * dr) > self.r[-1] * (1 + rtol):
            raise ValueError("Need samples through cutoff within the profile support. "
                             "Extend the profile or choose dr that divides cutoff.")
        radii = dr * np.arange(steps + 1)
        radii[-1] = min(radii[-1], self.r[-1])
        return np.array([np.interp(radii, self.r, row) for row in self.profiles])

    def to_ell_boson(self, dr, cutoff):
        """Return a centered 3D ell_boson model in evolution units.

        Set field_components=2*ell+1, Plim=cutoff and lambda_value=0.
        Both dr and cutoff are in evolution units even for a background archive.
        Only the initializer applies the normalized spherical harmonics.
        """
        if self.ell is None:
            raise ValueError("This profile does not identify an ell-boson multiplet")
        profile = self.to_units("evolution")
        table, = profile.sample(dr, cutoff)
        count = 2*int(self.ell)+1
        return {"ell_boson": [dict(ell=[int(self.ell)], profiles=[table]*count,
                                   betas=[float(profile.betas[0])]*count,
                                   positions=[0.]*3, velocities=[0.]*3,
                                   phases=[0.], alphas=[1.], dr=[float(dr)])]}

    def save(self, path, *, overwrite=False, include_background=False):
        """Save a numeric NPZ, optionally including original arrays for fixed-N notebooks."""
        data = dict(r=self.r, profiles=self.profiles, betas=self.betas, units=self.units,
                    coupling=self.coupling, tail=json.dumps(self.tail, allow_nan=False))
        if self.ell is not None:
            data["ell"] = self.ell
        for key in ("derivatives", "potential", "potential_derivative"):
            if getattr(self, key) is not None:
                data[key] = getattr(self, key)
        if include_background:
            bg = self.to_units("background")
            data.update(r_original=bg.r, profiles_original=bg.profiles,
                        original_masses=bg.particle_numbers[np.any(bg.profiles != 0, axis=1)])
        with Path(path).open("wb" if overwrite else "xb") as out:
            np.savez_compressed(out, **data)


def _from_result(result, *, units, components, outer_radius, match_radius, tail_points, mass_rtol):
    result.validate()
    n = len(result.energies)
    if components is None:
        components = n
    if not isinstance(components, (int, np.integer)) or components < n:
        raise ValueError("components must include every solver field")
    if result.ell is not None and components != 1:
        raise ValueError("Keep one radial profile and use to_ell_boson for the 3D multiplet")
    if outer_radius is None:
        if match_radius is not None:
            raise ValueError("Specify outer_radius to request a tail")
        r, f, df = result.r, result.profiles, result.derivatives
        v, dv, tail = result.potential, result.potential_derivative, {}
    else:
        r, f, df, v, dv, tail = _extend_result(result, outer_radius, match_radius, tail_points, mass_rtol)
    if result.gamma:
        power = r**result.gamma
        f, df = power*f, result.gamma*r**(result.gamma-1)*f + power*df
    pad = components-n
    energies = np.where(np.any(f != 0, axis=1), result.energies, 0.)
    return RadialProfile(r, np.pad(f, ((0, pad), (0, 0))), np.pad(energies, (0, pad)),
                         "background", result.Lambda, np.pad(df, ((0, pad), (0, 0))),
                         v, dv, tail, ell=result.ell).to_units(units)



def _legacy(records, index):
    if index >= len(records):
        raise IndexError("Configuration index out of range")
    row = records[index]
    if len(row) == 8 and np.isscalar(row[0]):
        energy, _, r, sigma, dsigma, u, du, coupling = row
        return RadialProfile(r, [sigma], [energy], "background", float(coupling),
                             [dsigma], energy-_real(u), -_real(du))
    if not len(row) or any(np.ndim(item) != 1 or len(item) != 6 for item in row):
        raise ValueError("Expected historical [E,N,r,s,ds,u,du,Lambda] or [E,r,s,ds,u,du] records")
    # Old multifrequency files may have a different mesh for every component.
    # Their common support ends at the shortest radius. Keep all knots within it.
    grids = [_grid(record[1]) for record in row]
    end = min(grid[-1] for grid in grids)
    r = np.unique(np.concatenate([grid[grid <= end] for grid in grids]))

    def align(column):
        return np.array([np.interp(r, grid, _real(item[column])) for grid, item in zip(grids, row)])

    fields = align(2)
    active = np.flatnonzero(np.any(fields != 0, axis=1))
    if not len(active):
        raise ValueError("Empty historical configuration")
    first = active[0]
    energies = _real([item[0] for item in row])
    return RadialProfile(r, fields, energies, "background", 0., align(3),
                         energies[first]-align(4)[first], -align(5)[first])


def load_profile(path, *, index=0, units="evolution", trusted=False):
    """Read one configuration, returning physical amplitudes in the requested units.

    New numeric archives carry their units. Unlabelled r/profiles/betas files
    follow the historical evolution convention. Solver checkpoints are decoded
    as background fields. Only enable trusted=True for known local arr_0 files,
    since unpickling arbitrary Python objects can execute code.
    """
    if not isinstance(index, (int, np.integer)) or index < 0:
        raise ValueError("index must be a nonnegative integer")
    path = Path(path)
    with path.open("rb") as source:
        header = source.read(43)
        if header.startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise ValueError("Git LFS pointer. Fetch the profile content first.")
        source.seek(0)
        if header.startswith(b"\x93NUMPY"):
            if trusted is not True:
                raise ValueError("Historical NPY profiles require trusted=True")
            if index != 0:
                raise IndexError("Expected one multifrequency configuration at index 0")
            return _legacy([np.load(source, allow_pickle=True)], 0).to_units(units)
        with np.load(source, allow_pickle=False) as data:
            keys = set(data.files)
            if keys == {"arr_0"}:
                if trusted is not True:
                    raise ValueError("Historical object archives require trusted=True")
            elif index != 0:
                raise IndexError("Numeric archives contain one configuration at index 0")
            elif {"r", "profiles", "betas"} <= keys:
                extras = {key: data[key] for key in ("derivatives", "potential", "potential_derivative")
                          if key in keys}
                return RadialProfile(data["r"], data["profiles"], data["betas"],
                                     str(data["units"]) if "units" in keys else "evolution",
                                     float(data["coupling"]) if "coupling" in keys else 0.,
                                     tail=json.loads(str(data["tail"])) if "tail" in keys else {},
                                     ell=data["ell"].item() if "ell" in keys else None,
                                     **extras).to_units(units)
            elif {"metadata", "energies", "r", "profiles", "potential", "derivatives",
                  "potential_derivative"} <= keys:
                from .solvers import BackgroundResult
                return BackgroundResult.load(path).to_profile(units=units)
            else:
                raise ValueError("Unrecognized radial profile archive")
        source.seek(0)
        with np.load(source, allow_pickle=True) as data:
            return _legacy(data["arr_0"], index).to_units(units)


__all__ = ["RadialProfile", "load_profile"]

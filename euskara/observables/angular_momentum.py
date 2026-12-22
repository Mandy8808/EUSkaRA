"""Integrated orbital and spin angular momenta in evolution units."""

import numpy as np

from ..core.grids import meshgrid

__all__ = ["Li", "Si", "Ji"]


def _representation(components, requested="auto"):
    if requested == "auto":
        return "vector" if components == 3 else "scalar"
    if requested not in ("scalar", "vector"):
        raise ValueError("field_representation must be auto, scalar or vector")
    if requested == "vector" and components != 3:
        raise ValueError("A Cartesian vector requires three components")
    return requested


def _field(psi, gridlength):
    psi = np.asarray(psi)
    if psi.ndim == 3:
        psi = psi[None, ...]
    if (psi.ndim != 4 or 0 in psi.shape or len(set(psi.shape[1:])) != 1
            or psi.dtype.kind not in "iufc"):
        raise ValueError("Expected a numeric cubic field (N,N,N) or (C,N,N,N)")
    if (isinstance(gridlength, (bool, np.bool_)) or not isinstance(
            gridlength, (int, float, np.integer, np.floating))
            or not np.isfinite(gridlength) or gridlength <= 0):
        raise ValueError("gridlength must be finite and positive")
    return psi, gridlength / psi.shape[-1]


def _coordinates(n, dx, origin):
    center = np.asarray(origin)
    if center.shape != (3,) or center.dtype.kind not in "iuf" or not np.isfinite(center).all():
        raise ValueError("origin must contain three finite real coordinates")
    axis = (np.arange(n) - (n - 1) / 2) * dx
    return meshgrid(*(axis - a for a in center))


def _momenta(psi, kvec, dv, transforms, coordinates=None):
    """Integrate P and optionally L, consuming each inverse FFT before the next."""
    forward, inverse = transforms
    # A reusable FFTW plan can overwrite its output buffer on the next call.
    spectrum = np.copy(forward(psi))
    conjugate = np.conjugate(psi)
    linear = []
    orbital = np.zeros(3)
    for i, k in enumerate(kvec):
        density = np.real(conjugate * inverse(k * spectrum))
        linear.append(dv * np.sum(density))
        if coordinates is not None:
            current = density.sum(axis=0)
            del density
            # Cyclic components of r cross p for this derivative direction.
            j, h = (i + 1) % 3, (i + 2) % 3
            orbital[j] += dv * np.sum(coordinates[h] * current)
            orbital[h] -= dv * np.sum(coordinates[j] * current)
    return linear, orbital


def _spin(psi, dv, representation):
    if representation == "scalar":
        return np.zeros(3)
    # S = -i integral psi* cross psi. The Cartesian basis is right handed.
    return 2 * dv * np.array([np.vdot(psi[j], psi[k]).imag
                              for j, k in ((1, 2), (2, 0), (0, 1))])


def _angular(psi, gridlength, field_representation, origin, kvec=None, transforms=None):
    psi, dx = _field(psi, gridlength)
    representation = _representation(len(psi), field_representation)
    coordinates = _coordinates(psi.shape[-1], dx, origin)
    if kvec is None:
        k = 2 * np.pi * np.fft.fftfreq(psi.shape[-1], d=dx)
        kvec = meshgrid(k, k, k)
    if transforms is None:
        transforms = (lambda a: np.fft.fftn(a, axes=(-3, -2, -1)),
                      lambda a: np.fft.ifftn(a, axes=(-3, -2, -1)))
    linear, orbital = _momenta(psi, kvec, dx**3, transforms, coordinates)
    spin = _spin(psi, dx**3, representation)
    return linear, {"orbital_momentum": orbital, "spin": spin, "angular_momentum": orbital + spin}


def Li(psi, gridlength, *, origin=(0., 0., 0.)):
    """Return orbital angular momentum (x,y,z) about a fixed physical origin.

    Use a cell-centered cubic field with shape (N,N,N) or (C,N,N,N) and
    box side gridlength. Spectral derivatives are periodic. Coordinates are
    measured in the box chart, without wrapping displacements at its faces.
    """
    return _angular(psi, gridlength, "scalar", origin)[1]["orbital_momentum"]


def Si(psi, gridlength, *, field_representation="auto"):
    """Return spin (x,y,z) for a cubic field, without performing FFTs.

    With auto, three components are Cartesian vector amplitudes. Use scalar
    for independent scalar fields, including a triplet of ell-boson harmonics.
    All scalar fields have zero intrinsic spin in this convention.
    """
    psi, dx = _field(psi, gridlength)
    return _spin(psi, dx**3, _representation(len(psi), field_representation))


def Ji(psi, gridlength, *, field_representation="auto", origin=(0., 0., 0.)):
    """Return orbital_momentum, spin and angular_momentum as three (3,) arrays.

    psi has shape (N,N,N) or (C,N,N,N), on the cell-centered grid of a
    box of side gridlength. The default origin is the center of the box.
    Three components default to Cartesian vector amplitudes. Pass
    field_representation="scalar" for a scalar triplet. Unlike evolve,
    a raw snapshot carries no model identity. No polarization is required.
    """
    return _angular(psi, gridlength, field_representation, origin)[1]

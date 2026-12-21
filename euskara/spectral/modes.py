"""Diagnose and extract modes in the basis used by each spectral operator."""

from numbers import Integral, Real

import numpy as np
import pandas as pd

from .analysis import classify_modes, match_eigenvalues


_CARTESIAN = ("x", "y", "z")
_RADIAL = ("radial", "poloidal", "toroidal")


def _sector(records, J):
    if isinstance(J, bool) or not isinstance(J, Integral) or J < 0:
        raise ValueError("J must be a nonnegative integer")
    results = [data for j, data in records if j == J]
    if len(results) != 1:
        raise ValueError(f"Expected exactly one result for J={J}")
    return results[0]


def _mode_data(extra, J, polarization):
    if polarization not in ("linear", "circular", "multifrequency", "radial"):
        raise ValueError("Unknown polarization")
    basis = _RADIAL if polarization == "radial" else _CARTESIAN
    r, values, vectors = map(np.asarray, _sector(extra, J))
    if (r.ndim != 1 or not r.size or not np.isrealobj(r) or not np.isfinite(r).all()
            or np.any(r <= 0) or np.any(np.diff(r) <= 0)):
        raise ValueError("Expected increasing positive interior radii")
    if values.ndim != 1 or vectors.shape != (6 * r.size, values.size):
        raise ValueError("Expected one 6*(N-1) eigenvector column per eigenvalue")
    return basis, r, values, vectors


def extract_mode(extra, *, J, mode, polarization):
    """Extract one original LamJval column and its three radial coefficient pairs.

    Use the zero-based mode index from mode_report for the same extra and J.
    The vector stores (r*A, r*B) per block, as in Eq. C11 of arXiv:2512.04376.
    components[name] contains (A, B) on the interior grid, without endpoint
    extrapolation, phase rotation or renormalization. All data are independent
    of the solver buffers. For radial J=0 only the radial harmonic exists.
    """
    basis, r, values, vectors = _mode_data(extra, J, polarization)
    if (isinstance(mode, bool) or not isinstance(mode, Integral)
            or not 0 <= mode < values.size):
        raise ValueError(f"mode must index an eigenvector column for J={J}")
    vector = vectors[:, mode].copy()
    pairs = vector.reshape(3, 2, r.size) / r
    return {
        "J": J, "mode": mode, "eigenvalue": values[mode], "radii": r.copy(),
        "vector": vector,
        "components": {name: (a, b) for name, (a, b) in zip(basis, pairs)},
    }


def _weights(vectors, n):
    # The Dirichlet endpoints vanish. On the mapped Chebyshev grid the
    # interior trapezoidal weights are proportional to sin(k*pi/N).
    # The stored coefficients already include the radial factor r.
    w = np.sin(np.pi * np.arange(1, n + 1) / (n + 1))
    scale = np.max(np.abs(vectors), axis=0)
    valid = np.isfinite(scale) & (scale > 0)
    weights = np.full((scale.size, 3), np.nan)
    v = (vectors[:, valid] / scale[valid]).reshape(3, 2, n, -1)
    norms = np.einsum("abkm,k->ma", np.abs(v)**2, w)
    weights[valid] = norms / norms.sum(axis=1, keepdims=True)
    return weights, valid


def _sectors(polarization, J, occupied):
    if polarization == "multifrequency":
        active = set(_CARTESIAN if occupied is None else occupied)
        if not active or not active.issubset(_CARTESIAN):
            raise ValueError("occupied must select one or more of x, y, z")
        return tuple("occupied" if name in active else "unoccupied" for name in _CARTESIAN)
    if occupied is not None:
        raise ValueError("occupied applies only to multifrequency spectra")
    if polarization == "linear":
        return ("longitudinal", "transverse", "transverse")
    if polarization == "circular":
        return ("in-plane", "in-plane", "normal")
    if J == 0:
        return ("radial", "auxiliary", "auxiliary")
    return ("polar", "polar", "toroidal")


def _labels(weights, basis, sectors, component_tol):
    if not np.isfinite(weights).all():
        return "undefined", "undefined"
    # Retain the smallest set carrying at least 1 - component_tol of the norm.
    order = np.argsort(-weights, kind="stable")
    last = np.searchsorted(np.cumsum(weights[order]), 1 - component_tol)
    selected = sorted(order[:last + 1])
    groups = {sectors[i] for i in selected}
    sector = groups.pop() if len(groups) == 1 else "mixed"
    if "auxiliary" in (sectors[i] for i in selected):
        return "auxiliary", "auxiliary" if sector == "auxiliary" else "radial+auxiliary"
    return sector, "+".join(basis[i] for i in selected)


def mode_report(extra, diagnostics, *, J, polarization, occupied=None,
                residual_tol=1e-8, near_zero_threshold=1e-2, oscillation_tol=1e-8,
                component_tol=1e-3):
    """Report each LamJval eigenpair, its numerical flags and component weights.

    Supply extra and diagnostics from the same LamJval call with diagnostics=True.
    The mode index is the original column number, including after filtering by
    LamJval. For multifrequency, pass the occupied Cartesian names explicitly
    when some fields vanish. By default all three are treated as occupied.

    Each w_* is a fraction of the integrated squared A,B norm. A '+' joins
    components needed to cover 1-component_tol of that norm. Weights depend
    on the basis within a degenerate eigenspace and are not particle fractions.
    Near-zero status is independent of the sector. Auxiliary radial J=0
    columns are retained for inspection only.
    """
    if (isinstance(component_tol, bool) or not isinstance(component_tol, Real)
            or not 0 <= component_tol < .5):
        raise ValueError("component_tol must be in [0, 0.5)")
    basis, r, values, vectors = _mode_data(extra, J, polarization)
    sectors = _sectors(polarization, J, occupied)
    residuals = np.asarray(_sector(diagnostics, J)["absolute_residuals"], dtype=float)
    flags = classify_modes(values, residuals, residual_tol, near_zero_threshold,
                           oscillation_tol=oscillation_tol)
    weights, valid = _weights(vectors, r.size)
    flags["unreliable"] |= ~valid
    for name in ("growing", "decaying", "near_zero", "oscillatory"):
        flags[name] &= valid
    labels = [_labels(row, basis, sectors, component_tol) for row in weights]
    report = pd.DataFrame({
        "J": J, "polarization": polarization, "eigenvalue": values,
        "sector": [s for s, _ in labels], "component": [c for _, c in labels],
        **{f"w_{name}": column for name, column in zip(basis, weights.T)},
        "residual": residuals, **flags,
    }, index=pd.RangeIndex(values.size, name="mode"))
    report.attrs["selection"] = (sectors, residual_tol, near_zero_threshold, component_tol)
    return report


def compare_mode_reports(previous, current, *, n_modes=8, rtol=1e-4):
    """Compare reliable spectra by sector and magnitude band for one J.

    Match all near-zero modes using absolute differences. In each remaining
    sector select up to n_modes by magnitude after filtering. Report relative
    changes with the current magnitude as denominator. Missing pairs or a
    short sample cannot pass the requested relative-change check. A change
    in the near-zero count can shift the entire band, so flag it separately.
    """
    if isinstance(n_modes, bool) or not isinstance(n_modes, Integral) or n_modes < 1:
        raise ValueError("n_modes must be a positive integer")
    if isinstance(rtol, bool) or not isinstance(rtol, Real) or not np.isfinite(rtol) or rtol < 0:
        raise ValueError("rtol must be finite and nonnegative")
    for key in ("J", "polarization"):
        if len(set(previous[key]) | set(current[key])) > 1:
            raise ValueError(f"Cannot compare different {key} values")
    if previous.attrs.get("selection") != current.attrs.get("selection"):
        raise ValueError("Use the same occupation and selection tolerances in both reports")

    def groups(report):
        result = {}
        reliable = report[~report["unreliable"]]
        for (sector, near), frame in reliable.groupby(["sector", "near_zero"]):
            values = frame["eigenvalue"].to_numpy()
            if not near:
                values = values[np.argsort(abs(values), kind="stable")[:n_modes]]
            result[sector, near] = values
        return result

    left, right = groups(previous), groups(current)
    rows = []
    for sector in sorted(set(previous["sector"]) | set(current["sector"])):
        band_changed = len(left.get((sector, True), [])) != len(right.get((sector, True), []))
        for near in (False, True):
            a, b = left.get((sector, near), []), right.get((sector, near), [])
            if near and not (len(a) or len(b)):
                continue
            x, y = match_eigenvalues(a, b)
            delta = abs(x - y)
            absolute = float(delta.max()) if len(x) else None
            relative = None
            if not len(x):
                status = "unavailable"
            elif not near and band_changed:
                status = "band changed"
                absolute = None
            elif len(a) != len(b) or (not near and len(x) < n_modes):
                status = "incomplete"
            elif near:
                status = "absolute only"
            else:
                relative = float((delta / abs(y)).max())
                status = "within tolerance" if relative <= rtol else "above tolerance"
            rows.append((sector, near, len(a), len(b), len(x), absolute, relative, status))
    return pd.DataFrame(rows, columns=["sector", "near_zero", "previous", "current",
                                       "pairs", "max_absolute", "max_relative", "status"])

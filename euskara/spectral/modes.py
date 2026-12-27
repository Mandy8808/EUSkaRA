"""Diagnose and extract modes in the basis used by each spectral operator."""

from numbers import Integral, Real

import numpy as np
import pandas as pd

from .analysis import classify_modes, match_eigenvalues
from .ell_boson import EllBosonSpectrum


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
    if isinstance(extra, EllBosonSpectrum):
        if (J is not None and J != extra.J) or polarization not in (None, "ell_boson"):
            raise ValueError("J and polarization must match the ell-boson result")
        return extra.channels, extra.radii, extra.eigenvalues, extra.eigenvectors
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


def _pairs(vectors, n, channels, grouped):
    # The tensor harmonics group all a_L before all b_L. Legacy vector
    # polarizations interleave a,b for each component. Keep raw columns intact.
    shape = (n, *vectors.shape[1:])
    if grouped:
        return vectors.reshape(2, channels, *shape).swapaxes(0, 1)
    return vectors.reshape(channels, 2, *shape)


def extract_mode(extra, *, J=None, mode, polarization=None):
    """Extract an original eigenvector column and its radial coefficient pairs.

    For an EllBosonSpectrum use extract_mode(result, mode=i). The integer
    keys of components are the allowed L, with (A_L, B_L) in each entry.

    Use the zero-based mode index from mode_report for the same extra and J.
    The vector stores (r*A, r*B) per block, as in Eq. C11 of arXiv:2512.04376.
    components[name] contains (A, B) on the interior grid, without endpoint
    extrapolation, phase rotation or renormalization. All data are independent
    of the solver buffers. For radial J=0 only the radial harmonic exists.
    """
    basis, r, values, vectors = _mode_data(extra, J, polarization)
    if isinstance(extra, EllBosonSpectrum):
        J = extra.J
    if (isinstance(mode, bool) or not isinstance(mode, Integral)
            or not 0 <= mode < values.size):
        raise ValueError(f"mode must index an eigenvector column for J={J}")
    vector = vectors[:, mode].copy()
    multiplet = isinstance(extra, EllBosonSpectrum)
    pairs = _pairs(vector, r.size, len(basis), multiplet) / r
    metadata = dict(ell=extra.ell, parity=extra.parity) if multiplet else {}
    return {
        "J": J, "mode": mode, "eigenvalue": values[mode],
        "radii": r.copy(), "vector": vector, **metadata,
        "components": {name: (a, b) for name, (a, b) in zip(basis, pairs)},
    }


def _weights(vectors, n, channels, grouped):
    # The Dirichlet endpoints vanish. On the mapped Chebyshev grid the
    # interior trapezoidal weights are proportional to sin(k*pi/N).
    # The stored coefficients already include the radial factor r.
    w = np.sin(np.pi * np.arange(1, n + 1) / (n + 1))
    scale = np.max(np.abs(vectors), axis=0)
    valid = np.isfinite(scale) & (scale > 0)
    weights = np.full((scale.size, channels), np.nan)
    v = _pairs(vectors[:, valid] / scale[valid], n, channels, grouped)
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


def _families(values, sectors, flags, tol):
    """Group each sector by the orbit {z, -z, conj(z), -conj(z)}.

    Fold into the first quadrant, then check distances to a fixed representative
    rather than chaining nearby levels. Keep all original column indices. An
    unreliable partner makes an otherwise selected family incomplete.
    """
    ids = np.full(values.size, -1, dtype=int)
    sizes = np.zeros(values.size, dtype=int)
    complete = np.zeros(values.size, dtype=bool)
    folded = np.abs(values.real) + 1j*np.abs(values.imag)
    sectors = np.asarray(sectors)
    for sector in set(sectors):
        mask = (sectors == sector) & np.isfinite(values) & ~flags["near_zero"]
        idx = np.flatnonzero(mask)
        idx = idx[np.argsort(abs(values[idx]), kind="stable")]
        radii = abs(values[idx])
        for k, i in enumerate(idx):
            if ids[i] >= 0:
                continue
            eps = radii[k] * tol
            end = np.searchsorted(radii, radii[k] + eps, side="right")
            candidates = idx[k:end]
            group = candidates[(ids[candidates] < 0) &
                               (abs(folded[candidates] - folded[i]) <= eps)]
            z = values[group]
            if folded[i].real <= eps:
                balanced = np.sign(z.imag).sum() == 0
            elif folded[i].imag <= eps:
                balanced = np.sign(z.real).sum() == 0
            else:
                quadrants = (z.real > 0).astype(int) + 2*(z.imag > 0)
                balanced = np.ptp(np.bincount(quadrants, minlength=4)) == 0
            ids[group] = group.min()
            sizes[group] = len(group)
            complete[group] = balanced and not flags["unreliable"][group].any()
    return ids, sizes, complete


def mode_report(extra, diagnostics=None, *, J=None, polarization=None, occupied=None,
                residual_tol=1e-8, near_zero_threshold=None, oscillation_tol=None,
                component_tol=1e-3, family_rtol=1e-7):
    """Report eigenpairs, numerical flags and component weights.

    Report absolute_residual and scaled_residual on the same row. Only
    scaled_residual is tested against residual_tol. Both diagnostics must
    be supplied by the solver, including for previously saved runs.

    For a free multiplet call mode_report(result). The default near-zero and
    oscillation thresholds are 1e-4 and 1e-8 in AGS units, multiplied by the
    squared background scale. Explicit thresholds use the input units. For
    LamJval the defaults are 1e-2 and 1e-8.

    Outside the near-zero band, family is the smallest original mode index
    in the sector sharing (abs(real), abs(imag)) within family_rtol times
    the representative magnitude. family_size counts all copies. A missing
    quadrant or a rejected partner makes family_complete false. Near-zero
    entries have family=-1 and are compared separately.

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
    if (isinstance(family_rtol, bool) or not isinstance(family_rtol, Real)
            or not 0 <= family_rtol < .5):
        raise ValueError("family_rtol must be in [0, 0.5)")
    basis, r, values, vectors = _mode_data(extra, J, polarization)
    multiplet = isinstance(extra, EllBosonSpectrum)
    metadata = {}
    scale_sq = 1.
    if multiplet:
        if diagnostics is not None or occupied is not None:
            raise ValueError("EllBosonSpectrum already contains diagnostics and channels")
        J, polarization = extra.J, "ell_boson"
        basis = tuple(f"L{L}" for L in basis)
        sectors = (extra.parity,) * len(basis)
        metadata = dict(ell=extra.ell, parity=extra.parity, nodes=extra.nodes)
        checks = extra.diagnostics
        scale_sq = (extra.total_particles / (4*np.pi*(2*extra.ell+1)))**2
    else:
        sectors = _sectors(polarization, J, occupied)
        if diagnostics is None:
            raise ValueError("LamJval reports require diagnostics")
        checks = _sector(diagnostics, J)
    if not {"absolute_residuals", "scaled_residuals"}.issubset(checks):
        raise ValueError("Recompute diagnostics with both absolute_residuals and scaled_residuals")
    absolute = np.asarray(checks["absolute_residuals"], dtype=float)
    scaled = np.asarray(checks["scaled_residuals"], dtype=float)
    if absolute.shape != values.shape or np.any(absolute < 0):
        raise ValueError("Absolute residuals must be nonnegative and aligned with eigenvalues")
    default_near = 1e-4 * scale_sq if multiplet else 1e-2
    near = default_near if near_zero_threshold is None else near_zero_threshold
    oscillation = 1e-8 * scale_sq if oscillation_tol is None else oscillation_tol
    flags = classify_modes(values, scaled, residual_tol, near, oscillation_tol=oscillation)
    weights, valid = _weights(vectors, r.size, len(basis), multiplet)
    flags["unreliable"] |= ~valid | ~np.isfinite(absolute)
    for name in ("growing", "decaying", "near_zero", "oscillatory"):
        flags[name] &= ~flags["unreliable"]
    labels = [_labels(row, basis, sectors, component_tol) for row in weights]
    sector_names = [s for s, _ in labels]
    family, size, complete = _families(values, sector_names, flags, family_rtol)
    report = pd.DataFrame({
        "J": J, "polarization": polarization, **metadata, "eigenvalue": values,
        "sector": sector_names, "component": [c for _, c in labels],
        **{f"w_{name}": column for name, column in zip(basis, weights.T)},
        "absolute_residual": absolute, "scaled_residual": scaled,
        "family": family, "family_size": size, "family_complete": complete, **flags,
    }, index=pd.RangeIndex(values.size, name="mode"))
    report.attrs["family_rtol"] = family_rtol
    report.attrs["selection"] = (
        sectors, residual_tol, component_tol,
        "auto" if multiplet and near_zero_threshold is None else near,
        "auto" if multiplet and oscillation_tol is None else oscillation,
    )
    if multiplet:
        report.attrs["multiplet"] = (extra.ell, extra.nodes, extra.parity, extra.total_particles)
    return report


def _family_band(frame, n_modes, family_rtol):
    """Select whole observed families in order of increasing magnitude."""
    ordered = frame.iloc[np.argsort(abs(frame["eigenvalue"].to_numpy()), kind="stable")]
    band = []
    count = 0
    complete = True
    cutoff = None
    for _, group in ordered.groupby("family", sort=False):
        z = group["eigenvalue"].to_numpy()
        if cutoff is not None and abs(z[0]) > cutoff:
            break
        complete &= bool(group["family_complete"].all() and (group["family_size"] == len(z)).all())
        band.append(z)
        count += len(z)
        # Do not let an arbitrary column order decide between tied radii.
        # Distinct families on this circle are still matched separately.
        if count >= n_modes and cutoff is None:
            cutoff = abs(z[0]) * (1 + family_rtol)
    return band, complete


def _match_families(left, right):
    """Match folded centres at equal multiplicity, then match the original columns."""
    def centres(groups):
        return [np.mean(abs(z.real)) + 1j*np.mean(abs(z.imag)) for z in groups]

    x, y = [], []
    for size in sorted(set(map(len, left)) & set(map(len, right))):
        a = [z for z in left if len(z) == size]
        b = [z for z in right if len(z) == size]
        i, j = match_eigenvalues(centres(a), centres(b), return_indices=True)
        for k, l in zip(i, j):
            old, new = match_eigenvalues(a[k], b[l])
            x.extend(old)
            y.extend(new)
    return np.asarray(x, complex), np.asarray(y, complex)


def compare_mode_reports(previous, current, *, n_modes=8, rtol=1e-4):
    """Compare reliable spectra by sector and magnitude band for one J.

    Match all near-zero modes using absolute differences. In each remaining
    sector n_modes is a minimum target. Finish the last pair, quartet or
    degenerate family including any ties at the cutoff. Match equal-size
    families by folded centre, then the original eigenvalues one to one.
    Changes use the current magnitude as denominator. Incomplete families
    or a short sample cannot pass the relative-change check. A change
    in the near-zero count can shift the entire band, so flag it separately.
    """
    if isinstance(n_modes, bool) or not isinstance(n_modes, Integral) or n_modes < 1:
        raise ValueError("n_modes must be a positive integer")
    if isinstance(rtol, bool) or not isinstance(rtol, Real) or not np.isfinite(rtol) or rtol < 0:
        raise ValueError("rtol must be finite and nonnegative")
    for key in ("J", "polarization"):
        if len(set(previous[key]) | set(current[key])) > 1:
            raise ValueError(f"Cannot compare different {key} values")
    old, new = (frame.attrs.get("multiplet") for frame in (previous, current))
    if old is not None or new is not None:
        if (old is None or new is None or old[:3] != new[:3]
                or not np.isclose(old[3], new[3], rtol=1e-6, atol=0)):
            raise ValueError("Compare the same multiplet, parity and particle number")
    family_rtol = previous.attrs["family_rtol"]
    if (family_rtol != current.attrs["family_rtol"]
            or previous.attrs.get("selection") != current.attrs.get("selection")):
        raise ValueError("Use the same occupation and selection tolerances in both reports")

    def groups(report):
        reliable = report[~report["unreliable"]]
        return {(sector, near): frame for (sector, near), frame in
                reliable.groupby(["sector", "near_zero"])}

    left, right = groups(previous), groups(current)
    rows = []
    empty = previous.iloc[:0]
    for sector in sorted(set(previous["sector"]) | set(current["sector"])):
        band_changed = len(left.get((sector, True), [])) != len(right.get((sector, True), []))
        for near in (False, True):
            a = left.get((sector, near), empty)
            b = right.get((sector, near), empty)
            if near:
                if not (len(a) or len(b)):
                    continue
                x, y = match_eigenvalues(a["eigenvalue"], b["eigenvalue"])
                na, nb = len(a), len(b)
                complete = na == nb
            else:
                old_band, old_ok = _family_band(a, n_modes, family_rtol)
                new_band, new_ok = _family_band(b, n_modes, family_rtol)
                na, nb = sum(map(len, old_band)), sum(map(len, new_band))
                x, y = _match_families(old_band, new_band)
                complete = old_ok and new_ok and na == nb == len(x) and na >= n_modes
            delta = abs(x - y)
            absolute = float(delta.max()) if len(x) else None
            relative = None
            if not na or not nb:
                status = "unavailable"
            elif not near and band_changed:
                status = "band changed"
                absolute = None
            elif not complete:
                status = "incomplete"
            elif near:
                status = "absolute only"
            else:
                relative = float((delta / abs(y)).max())
                status = "within tolerance" if relative <= rtol else "above tolerance"
            rows.append((sector, near, na, nb, len(x), absolute, relative, status))
    return pd.DataFrame(rows, columns=["sector", "near_zero", "previous", "current",
                                       "pairs", "max_absolute", "max_relative", "status"])

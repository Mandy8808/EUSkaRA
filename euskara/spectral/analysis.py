"""Spectral analysis implementation."""

from numbers import Real

import numpy as np
from scipy.optimize import linear_sum_assignment


def match_eigenvalues(previous, current, *, rtol=None, atol=None, return_indices=False):
    """Match two finite 1D spectra one-to-one by minimum total complex distance.

    Return two arrays of matched values in previous-index order, or their
    original indices with return_indices=True. Each occurrence counts separately.
    Without tolerances all entries of the shorter spectrum are matched.

    If either tolerance is supplied, the other defaults to zero. Both real and
    imaginary parts must satisfy abs(current - previous) <= atol + rtol *
    abs(previous) separately. Maximize the number of admissible pairs before
    minimizing their total distance. Unmatched entries are omitted.
    """
    previous = np.asarray(previous, dtype=complex)
    current = np.asarray(current, dtype=complex)
    for name, values in (("previous", previous), ("current", current)):
        if values.ndim != 1 or not np.isfinite(values).all():
            raise ValueError(f"{name} must be a finite one-dimensional spectrum")
    for name, tol in (("rtol", rtol), ("atol", atol)):
        if tol is not None and (isinstance(tol, bool) or not isinstance(tol, Real)
                                or not np.isfinite(tol) or tol < 0):
            raise ValueError(f"{name} must be nonnegative and finite")

    reference = previous[:, None]
    cost = np.abs(reference - current)
    allowed = None
    if rtol is not None or atol is not None:
        rtol = 0.0 if rtol is None else rtol
        atol = 0.0 if atol is None else atol
        allowed = (np.isclose(current.real, reference.real, rtol=rtol, atol=atol)
                   & np.isclose(current.imag, reference.imag, rtol=rtol, atol=atol))
        # One forbidden edge must cost more than all admissible edges combined.
        # Filtering only after an unconstrained solve can lose feasible pairs.
        scale = np.max(cost, where=allowed, initial=0.0)
        if scale > 0:
            np.divide(cost, scale, out=cost, where=allowed)
        cost[~allowed] = min(cost.shape) + 1

    rows, cols = linear_sum_assignment(cost)
    if allowed is not None:
        keep = allowed[rows, cols]
        rows, cols = rows[keep], cols[keep]
    if return_indices:
        return rows, cols
    return previous[rows], current[cols]


def Organize(data, Rtol=1e-02, Atol=1e-03):
    """Align spectral columns with the first complete row of a DataFrame.

    Column zero is metadata. Return a copy, unchanged if no reference exists.
    Unmatched entries, including missing values, fill unused columns in input
    order. Use match_eigenvalues with return_indices=True for accepted pairs.
    """
    reference, pivot = Reference_row(data)
    result = data.copy()
    if reference is not None:
        for ind in range(len(result)):
            if ind != pivot:
                Organize_row(ind, reference, result, Rtol, Atol)
    return result


def Reference_row(data):
    """Return the first complete row with finite modes and its positional index."""
    for i in range(len(data)):
        row = data.iloc[[i]]
        if not row.isna().values.any() and np.isfinite(row.iloc[0, 1:].to_numpy(complex)).all():
            return row, i
    return None, None


def Organize_row(ind, R_row, data_T, Rtol, Atol):
    """Reorder one row in place by position, keeping metadata and multiplicity."""
    reference = R_row.iloc[0, 1:].to_numpy(dtype=complex, na_value=np.nan)
    modes = data_T.iloc[:, 1:]
    current = modes.iloc[ind].to_numpy(dtype=complex, na_value=np.nan)
    finite = np.flatnonzero(np.isfinite(current))
    rows, cols = match_eigenvalues(reference, current[finite], rtol=Rtol, atol=Atol,
                                   return_indices=True)

    # Build a permutation before writing anything, even for repeated eigenvalues.
    order = np.full(current.size, -1, dtype=int)
    order[rows] = finite[cols]
    unused = np.ones(current.size, dtype=bool)
    unused[order[rows]] = False
    order[order < 0] = np.flatnonzero(unused)
    if np.array_equal(order, np.arange(current.size)):
        return data_T

    # A real column can receive a complex mode, or an integer column a float.
    if modes.dtypes.nunique() > 1:
        dtype = modes.to_numpy().dtype
        for pos, original in enumerate(modes.dtypes):
            if original != dtype:
                data_T.isetitem(pos + 1, modes.iloc[:, pos].astype(dtype))
    data_T.iloc[ind, 1:] = modes.iloc[ind].to_numpy()[order]
    return data_T


def sep(Auto_Valores, Auto_Funciones, Imag=False):
   """
   Splits the eigenvalues and eigenvectors into real and imaginary parts
   """
   ndatos = len(Auto_Valores)
   dataR, dataI = [], []
   dataRV, dataIV = [], []
   for i in range(ndatos):
        jj = np.real(Auto_Valores[i])!=0  # reales
        dataR.append(Auto_Valores[i][jj])
        dataRV.append(Auto_Funciones[i][:, jj])

        if Imag:
            gg = np.array([not(k) for k in jj])  # imag
            dataI.append(Auto_Valores[i][gg])
            dataIV.append(Auto_Funciones[i][:, gg])

   if Imag:
      return dataR, dataRV, dataI, dataIV
   else:
      return dataR, dataRV


def classify_modes(eigenvalues, scaled_residuals, residual_tol, near_zero_threshold,
                   *, oscillation_tol=1e-8):
    """Return boolean masks for modes with time dependence exp(lambda*t).

    Real(lambda) is the growth rate; imaginary(lambda) is the angular frequency.
    Growing/decaying use +/-near_zero_threshold independently of frequency.
    Near-zero means abs(lambda) < near_zero_threshold, not a symmetry claim.
    Oscillatory means abs(imag(lambda)) >= oscillation_tol and can overlap any
    reliable category. Nonfinite eigenvalues/residuals are always unreliable.
    Supply the dimensionless scaled_residuals from the solver. residual_tol
    applies to these alone. For automatic ell-boson thresholds use mode_report.
    Residuals must be nonnegative, one-dimensional and aligned with eigenvalues;
    all three tolerances must be positive and finite. Threshold equality belongs
    to unreliable, growing/decaying or oscillatory, respectively.
    """
    for name, value in (("residual_tol", residual_tol),
                        ("near_zero_threshold", near_zero_threshold),
                        ("oscillation_tol", oscillation_tol)):
        if isinstance(value, (bool, np.bool_)) or not np.isscalar(value):
            raise ValueError(f"{name} must be positive and finite")
        if not np.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite")
    values = np.asarray(eigenvalues, dtype=complex)
    residuals = np.asarray(scaled_residuals, dtype=float)
    if values.ndim != 1 or residuals.shape != values.shape:
        raise ValueError("Eigenvalues and residuals must be aligned one-dimensional arrays")
    if np.any(residuals < 0):
        raise ValueError("Residuals must be nonnegative")
    unreliable = (~np.isfinite(values) | ~np.isfinite(residuals)
                  | (residuals >= residual_tol))
    reliable = ~unreliable
    return {
        "unreliable": unreliable,
        "near_zero": reliable & (np.abs(values) < near_zero_threshold),
        "oscillatory": reliable & (np.abs(values.imag) >= oscillation_tol),
        "growing": reliable & (values.real >= near_zero_threshold),
        "decaying": reliable & (values.real <= -near_zero_threshold),
    }

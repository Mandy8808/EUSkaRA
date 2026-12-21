"""Finite-window diagnostics of an evolving remnant."""
import numpy as np
from scipy.signal import find_peaks
from scipy.stats import linregress

from ..io.analysis import validate_times
from ..observables.radial import temporal_average
from ._windows import _window
from .frequencies import signal_spectrum


def _envelope_fit(t, residual, omega):
    """Estimate exponential decay from both sides of complete oscillations.

    Subtract the interpolant between bracketing opposite extrema. This cancels
    an affine baseline, including the phase-dependent slope removed for the FFT.
    A one-sided fit of positive peaks can otherwise report spurious damping.
    """
    dt = t[1]-t[0]
    period = 2*np.pi/omega
    if period < 8*dt*(1-1e-5):
        return None
    prominence = .05*np.ptp(residual)
    maxima = find_peaks(residual, prominence=prominence)[0]
    minima = find_peaks(-residual, prominence=prominence)[0]
    indices = np.sort(np.concatenate((maxima, minima)))
    if len(indices) < 10:
        return None
    signs = np.where(np.isin(indices, maxima), 1., -1.)
    if np.any(signs[1:] == signs[:-1]):
        return None

    # Quadratic interpolation limits the dependence on the sampling phase.
    left, middle, right = (residual[indices+j] for j in (-1, 0, 1))
    curvature = left-2*middle+right
    if np.any(curvature*signs >= 0):
        return None
    shift = (left-right)/(2*curvature)
    times = t[indices]+dt*shift
    heights = middle+.25*(right-left)*shift
    if np.any(abs((times[2:]-times[:-2])/period-1) >= .25):
        return None

    fraction = (times[1:-1]-times[:-2])/(times[2:]-times[:-2])
    opposite = (1-fraction)*heights[:-2]+fraction*heights[2:]
    amplitude = .5*signs[1:-1]*(heights[1:-1]-opposite)
    if np.any(amplitude <= 0):
        return None
    # Require consistent log slopes for maxima and minima. The two fits
    # share samples, so their agreement is a check, not an uncertainty.
    fits = []
    for side in (1., -1.):
        keep = signs[1:-1] == side
        log_amp = np.log(amplitude[keep])
        if np.ptp(log_amp) <= .01:
            return None
        fit = linregress(times[1:-1][keep], log_amp)
        if not fit.rvalue**2 >= .9:
            return None
        fits.append(fit)
    a, b = fits
    if a.slope*b.slope <= 0 or abs(a.slope-b.slope) > .25*max(abs(a.slope), abs(b.slope)):
        return None
    return dict(relaxation_rate=float(-.5*(a.slope+b.slope)),
                relaxation_r2=float(min(a.rvalue**2, b.rvalue**2)),
                relaxation_extrema=len(amplitude))


def _statistics(t, y):
    if not np.all(np.isfinite(y)):
        return None
    mean = float(temporal_average(y, t))
    std = float(np.sqrt(temporal_average((y-mean)**2, t)))
    x = t-temporal_average(t, t)
    slope = float(temporal_average(x*(y-mean), t)/temporal_average(x*x, t))
    result = dict(mean=mean, std=std, relative_std=std/abs(mean) if mean else None,
                  relative_drift=float((y[-1]-y[0])/y[0]) if y[0] else None,
                  secular_slope=slope, peak_to_peak=float(np.ptp(y)),
                  dominant_frequency=None, relaxation_rate=None, relaxation_r2=None,
                  relaxation_extrema=None)
    residual = y-mean-slope*x
    dt = np.diff(t)
    if (len(t) < 8 or not np.allclose(dt, dt[0], rtol=1e-5, atol=1e-12)
            or np.std(residual) <= np.max(abs(y))*1e-12):
        return result
    spectrum = signal_spectrum(t, residual)
    omega = spectrum["peak_omega"]
    if omega is None or omega < 2*spectrum["bin_width"] or np.isclose(omega, spectrum["nyquist"]):
        return result
    result["dominant_frequency"] = omega
    fit = _envelope_fit(t, residual, omega)
    if fit is not None:
        result.update(fit)
    return result


def _deviation(core, keep, t):
    inner = core["edges"][1:] <= core["core_radius"]
    profiles = core["profiles"][keep][:, inner]
    counts = core["counts"][keep][:, inner]
    common = np.isfinite(profiles).all(axis=0) & (counts > 0).all(axis=0)
    y = profiles[:, common]
    mean = temporal_average(y, t)
    norm = counts[:, common] @ (mean**2)
    diff = np.sum(counts[:, common]*(y-mean)**2, axis=1)
    return np.sqrt(np.divide(diff, norm, out=np.full_like(diff, np.nan), where=norm > 0))


def stability_report(core, windows=None):
    """Describe finite-time fluctuations without assigning a stability class.

    Each window selects saved samples inclusively and recomputes its reference
    profile. delta_core is a relative L2 distance with cell-count weights on
    shells resolved throughout that window. Means, standard deviations and
    least-squares trends use trapezoid weights. Frequencies are angular, from
    detrended uniform data. Positive envelope rates indicate decay. For an
    accepted two-sided envelope fit, relaxation_r2 is the smaller coefficient
    of determination and relaxation_extrema counts the interior extrema.
    Missing or unresolved diagnostics return None. Component lists retain
    channel order.
    """
    t = validate_times(core["time"], minimum=2)
    if windows is None:
        windows = [(t[0], t[-1])]
    rows = []
    for start, end in windows:
        keep = _window(t, start, end)
        time = validate_times(t[keep], minimum=2)
        delta = _deviation(core, keep, time)
        stats = {"delta_core": _statistics(time, delta)}
        for key in ("core_mass", "halo_mass", "core_fraction", "halo_fraction",
                    "exterior_mass", "box_mass", "boundary_mass_fraction",
                    "core_rms_radius", "halo_rms_radius", "central_density",
                    "peak_density", "peak_radius", "core_component_mass",
                    "halo_component_mass", "core_component_fraction", "halo_component_fraction"):
            if key in core:
                series = core[key][keep]
                stats[key] = (_statistics(time, series) if series.ndim == 1
                              else [_statistics(time, y) for y in series.T])
        rows.append(dict(interval=(float(time[0]), float(time[-1])), time=time,
                         delta_core=delta, statistics=stats))
    if not rows:
        raise ValueError("Provide at least one time window")
    return {"time": t, "delta_core": _deviation(core, slice(None), t), "windows": rows}

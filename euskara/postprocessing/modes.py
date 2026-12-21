"""Growth of perturbation amplitudes and squared norms."""
import numpy as np

from ..io.analysis import validate_times
from ._windows import _window


def fit_growth(times, values, *, t_start, t_end, squared=False):
    """Fit log amplitude vs time in a specified linear regime.

    Pass a positive amplitude envelope, or squared=True for a quadratic
    mode norm proportional to exp(2 Gamma t). No automatic regime detection.
    """
    t = validate_times(times, minimum=3)
    y = np.asarray(values)
    if y.shape != t.shape or y.dtype.kind not in "iuf":
        raise ValueError("Provide one real amplitude or squared norm per time")
    select = _window(t, t_start, t_end)
    t = validate_times(t[select], minimum=3)
    y = y[select]
    if not np.isfinite(y).all() or np.any(y <= 0):
        raise ValueError("The chosen interval needs strictly positive finite values")
    log_amp = np.log(y) / (2 if squared else 1)
    x = t - t[0]
    slope, offset = np.polyfit(x, log_amp, 1)
    residual = log_amp - (offset + slope*x)
    return dict(gamma=float(slope), log_rms=float(np.sqrt(np.mean(residual**2))),
                t_start=float(t[0]), t_end=float(t[-1]), samples=len(t))

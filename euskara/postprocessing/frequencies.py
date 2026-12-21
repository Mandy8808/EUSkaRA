"""Spectral measurements in evolution units."""
import numpy as np

from ..io import read_output
from ..io.analysis import validate_times
from ._windows import _window


def signal_spectrum(times, signal, *, complex_phase=False):
    """Return a Hann-windowed spectrum on at least eight uniform time samples.

    The default density analysis subtracts the mean and returns bins 1 through
    floor(N/2). An even sample count includes the Nyquist endpoint exactly once.
    Power is the squared FFT magnitude without one-sided doubling.

    With complex_phase=True the full signed spectrum and the phase slope use
    psi=A exp(-i omega t). At Nyquist the two signs are indistinguishable.
    Low amplitudes invalidate phase fitting. No gauge correction is applied.
    Bin spacing and the Nyquist limit describe sampling, not uncertainty.
    """
    t = validate_times(times, minimum=8)
    y = np.asarray(signal)

    if y.shape != t.shape or not np.isfinite(y).all():
        raise ValueError('Signal must be finite and one-dimensional on the time grid')

    dt = np.diff(t)
    if not np.allclose(dt, dt[0], rtol=1e-5, atol=1e-12):
        raise ValueError('FFT requires uniform sampling; choose a uniform interval, do not invent times')
    if not np.any(abs(y) > 0):
        raise ValueError('Zero signal has no measurable frequency')

    # Retain complex carrier; remove the DC level for density oscillations.
    processed = y if complex_phase else y - y.mean()
    windowed = processed * np.hanning(len(t))
    if complex_phase:
        omega = -2 * np.pi * np.fft.fftfreq(len(t), dt[0])
        order = np.argsort(omega)
        omega = omega[order]
        spectrum = np.fft.fft(windowed)[order]
    else:
        # fftfreq labels the even Nyquist sample as negative. The density
        # spectrum instead represents it at +pi/dt and omits only DC.
        omega = 2 * np.pi * np.fft.rfftfreq(len(t), dt[0])[1:]
        if np.isrealobj(windowed):
            spectrum = np.fft.rfft(windowed)[1:]
        else:
            # Preserve the imaginary part for complex inputs in default mode.
            spectrum = np.fft.fft(windowed)[1:len(omega) + 1]

    power = abs(spectrum)**2
    scale = np.max(abs(y))
    detectable = complex_phase or np.std(y) > 1e-12 * scale

    out = dict(omega=omega, power=power,
               peak_omega=float(omega[np.argmax(power)]) if detectable else None,
               bin_width=2*np.pi/(len(t)*dt[0]),
               nyquist=np.pi/dt[0],
               phase_omega=None,
               phase_residual=None)

    if complex_phase and np.min(abs(y)) > 1e-6*scale:
        phase = np.unwrap(np.angle(y))
        fit = np.polyfit(t-t[0], phase, 1)
        out.update(phase_omega=float(-fit[0]),
                   phase_residual=float(np.sqrt(np.mean((phase-np.polyval(fit,t-t[0]))**2))))
    return out


def probe_spectra(run, *, t_start=None, t_end=None, trusted=False):
    """Measure signed phase and density spectra at the saved fixed probes.

    Results preserve original component indices. A zero component returns None.
    Each probe can be at a different point. Use trusted=True only for verified
    legacy NPZ diagnostics. The frequency convention is psi=A exp(-i E t).
    """
    saved = read_output(run, "save_energies_Frequency", trusted=trusted)
    t = validate_times(saved["time"], minimum=8)
    y = np.asarray(saved["data"]["frequency_samples"])
    if y.ndim == 1:
        y = y[:, None]
    if y.ndim != 2 or len(y) != len(t):
        raise ValueError("Expected one complex series per component")
    keep = _window(t, t_start, t_end)
    t = validate_times(t[keep], minimum=8)
    components = []
    for psi in y[keep].T:
        components.append(None if not np.any(psi) else {
            "phase": signal_spectrum(t, psi, complex_phase=True),
            "density": signal_spectrum(t, abs(psi)**2),
        })
    return {"time": t, "components": components}


def mode_sidebands(energy, eigenvalues):
    """Return E ± Im(lambda) for field perturbations in the same gauge and units.

    The carrier uses exp(-i E t), the perturbation exp(lambda t). These are
    possible signed field frequencies. The density can show beat frequencies.
    """
    e = np.asarray(energy)
    modes = np.atleast_1d(np.asarray(eigenvalues, dtype=complex))
    if (e.ndim or e.dtype.kind not in "iuf" or not np.isfinite(e)
            or modes.ndim != 1 or not modes.size or not np.isfinite(modes).all()):
        raise ValueError("Provide a finite real energy and a vector of finite eigenvalues")
    omega = np.abs(modes.imag)
    return np.column_stack((e - omega, e + omega))

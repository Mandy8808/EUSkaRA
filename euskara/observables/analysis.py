"""Explicit radial and frequency analysis for existing simulations."""
import numpy as np
from ..io.analysis import iter_output, validate_times
from ..io import available_outputs
from .radial import angular_average


def radial_history(run, edges, *, center=(0, 0, 0), follow_peak=False, stride=1):
    """Reduce one volume at a time, returning centres and shell counts per time.

    Peak following is a selectable convention, not a guarantee of object identity.
    Complete spheres are required at every selected centre.
    """
    streams = available_outputs(run)
    stream = 'volume_rho' if 'volume_rho' in streams else 'volume_psi'
    if stream not in streams:
        raise ValueError('Radial averages need volume_rho or volume_psi; planes are insufficient')

    times, profiles, centres, counts = [], [], [], []
    for saved in iter_output(run, stream, stride=stride):
        field = saved['data'][0]
        rho = np.sum(abs(field)**2, axis=0) if stream == 'volume_psi' else field
        axes = [saved['coordinates'][a] for a in 'xyz']
        c = np.asarray(center, dtype=float)
        if follow_peak:
            peak = np.unravel_index(np.argmax(rho), rho.shape)
            c = np.array([axes[j][peak[j]] for j in range(3)])

        r, profile, number = angular_average(rho, axes, edges, center=c)
        times.append(saved['time'][0])
        profiles.append(profile)
        counts.append(number)
        centres.append(c)
    validate_times(times)
    return dict(time=np.asarray(times), radius=r, profiles=np.asarray(profiles),
                centers=np.asarray(centres), counts=np.asarray(counts))


def signal_spectrum(times, signal, *, complex_phase=False):
    """Hann-windowed spectrum; phase slope follows psi=A exp(-i omega t).

    Irregular samples are rejected for FFT rather than silently resampled.
    Low-amplitude complex samples invalidate phase fitting. No gauge correction
    is applied. Bin spacing and Nyquist limit are diagnostics, not uncertainty bars.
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
    spectrum = np.fft.fft(processed * np.hanning(len(t)))
    omega = 2 * np.pi * np.fft.fftfreq(len(t), dt[0])

    if complex_phase:
        omega = -omega  # exp(-i omega t) convention
        select = np.argsort(omega)
    else:
        select = np.flatnonzero(omega > 0)

    power = abs(spectrum[select])**2
    scale = np.max(abs(y))
    detectable = complex_phase or np.std(y) > 1e-12 * scale

    out = dict(omega=omega[select], power=power,
               peak_omega=float(omega[select][np.argmax(power)]) if detectable else None,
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

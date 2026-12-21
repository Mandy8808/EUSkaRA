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
    cell_volume = None
    for saved in iter_output(run, stream, stride=stride):
        field = saved['data'][0]
        rho = np.sum(abs(field)**2, axis=0) if stream == 'volume_psi' else field
        axes = [saved['coordinates'][a] for a in 'xyz']
        c = np.asarray(center, dtype=float)
        if follow_peak:
            peak = np.unravel_index(np.argmax(rho), rho.shape)
            c = np.array([axes[j][peak[j]] for j in range(3)])

        r, profile, number = angular_average(rho, axes, edges, center=c)
        if cell_volume is None:
            cell_volume = float(np.prod([a[1]-a[0] for a in axes]))
        times.append(saved['time'][0])
        profiles.append(profile)
        counts.append(number)
        centres.append(c)
    validate_times(times)
    return dict(time=np.asarray(times), radius=r, profiles=np.asarray(profiles),
                centers=np.asarray(centres), counts=np.asarray(counts), cell_volume=cell_volume)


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

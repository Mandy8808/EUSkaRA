"""Known signals, finite apertures and scaled stationary templates."""
import numpy as np
import pytest

from euskara.backgrounds import RadialProfile
from euskara.io import OutputConfig, SaveRule
from euskara.io.selected_output import OutputSchedule
from euskara.observables.postprocessing import (
    core_history, fit_growth, match_profiles, mode_sidebands, probe_spectra,
)


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
@pytest.mark.parametrize("field", ["rho", "psi"])
def test_probes_and_apertures(tmp_path, fmt, field):
    config = OutputConfig(address=str(tmp_path), format=fmt, save_number=15, rules=[
        SaveRule("volume", [field]), SaveRule("diagnostics", ["Frequency"])])
    schedule = OutputSchedule(config, 15., {"Frequency": True})
    axis = np.arange(-3, 4)*.5
    schedule.prepare([axis]*3)
    for i in range(16):
        psi = np.full((1, 7, 7, 7), np.sqrt(1+i)*np.exp(.4j*i))
        samples = np.array([np.exp(.4j*i), 0j, np.sqrt(2 + (-1)**i)*np.exp(-.6j*i)])
        schedule.save(schedule.outputs_at(i, float(i)), i, float(i), abs(psi[0])**2,
                      psi, None, {"Frequency": samples})
    schedule.close()
    first, zero, last = probe_spectra(tmp_path, t_start=3)["components"]
    assert first["phase"]["phase_omega"] == pytest.approx(-.4)
    assert first["density"]["peak_omega"] is None and zero is None
    assert last["phase"]["phase_omega"] == pytest.approx(.6)
    # The full 16-sample window includes Nyquist, the cropped 13-sample one does not.
    full = probe_spectra(tmp_path)["components"][-1]["density"]
    assert full["peak_omega"] == pytest.approx(np.pi)
    assert last["density"]["omega"][-1] < last["density"]["nyquist"]
    with pytest.raises(ValueError):
        probe_spectra(tmp_path, t_start=10)
    result = core_history(tmp_path, [0., .5, 1., 1.5], core_radius=.5, t_start=3., t_end=11.)
    t = np.arange(3., 12.)
    np.testing.assert_array_equal(result["time"], t)
    np.testing.assert_allclose(result["mean_density"], 8.)
    np.testing.assert_allclose(result["core_mass"], (1.+t)*.5**3)
    # A complete sphere of radius 3 cells contains 123 cells, one in the core.
    np.testing.assert_allclose(result["halo_mass"], 122*(1.+t)*.5**3)
    assert result["relative_core_drift"] == pytest.approx(2.)
    assert result["mean_core_mass"] == pytest.approx(1.)
    with pytest.raises(ValueError, match="interior"):
        core_history(tmp_path, [0., .5, 1.], core_radius=.75)
    with pytest.raises(ValueError, match="complete spheres"):
        core_history(tmp_path, [0., .5, 2.], core_radius=.5)


def test_linear_rates_use_physical_time_and_quadratic_norm():
    t = np.array([0., .5, 1.7, 3.2, 4., 7.])
    amp = np.exp(.29*t)
    amp[-1] = 0  # Late saturation is deliberately outside the fit.
    for power in (1, 2):
        fit = fit_growth(t, amp**power, t_start=.5, t_end=4., squared=power == 2)
        assert fit["samples"] == 4 and fit["gamma"] == pytest.approx(.29)
        assert fit["log_rms"] < 1e-12
    with pytest.raises(ValueError, match="positive"):
        fit_growth(t, amp, t_start=0., t_end=7.)
    np.testing.assert_allclose(mode_sidebands(-.9, [.2, -.3j, .1+.3j]),
                               [[-.9, -.9], [-1.2, -.6], [-1.2, -.6]])


def test_multifrequency_density_match_and_unit_conversion():
    x = np.linspace(0., 10., 2001)
    f = np.array([np.exp(-x**2), (1.-x)*np.exp(-x)])
    p = RadialProfile(x, f, np.array([-.7, -.2]))
    other = RadialProfile(x, f[:1], np.array([-.7]))
    r = np.linspace(.05, 5., 100)
    scale = 1.4
    observed = scale**4 * sum(np.interp(scale*r, x, row)**2 for row in f)
    matches = match_profiles(r, observed, {"scalar": other, "two": p.to_units("background")},
                             r_max=4., scale_bounds=(.5, 2.))
    best = matches[0]
    assert best["name"] == "two" and best["relative_l2"] < 1e-6
    assert best["scale"] == pytest.approx(scale, rel=1e-6)
    np.testing.assert_allclose(best["energies"], scale**2*p.betas, rtol=1e-6)
    np.testing.assert_allclose(best["fractions"], p.particle_numbers/p.particle_numbers.sum())
    with pytest.raises(ValueError, match="cover"):
        match_profiles(r, observed, {"two": p}, r_max=5., scale_bounds=(1., 3.))
    p.coupling = 1.
    with pytest.raises(ValueError, match="zero self-interaction"):
        match_profiles(r, observed, {"two": p}, r_max=4., scale_bounds=(1., 2.))

"""Numerical and storage contracts for profiles of saved evolutions."""
from importlib.util import find_spec

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
import pytest

import euskara
from euskara.io import OutputConfig, SaveRule
from euskara.io.selected_output import OutputSchedule
from euskara.postprocessing import core_history, radial_history, radial_profiles


def _save(path, axes, fields, *, fmt="npz", variables=("psi",), times=(0., 1., 4.)):
    config = OutputConfig(address=str(path), format=fmt, save_number=len(times)-1,
                          rules=[SaveRule("volume", list(variables))])
    schedule = OutputSchedule(config, times[-1], {})
    schedule.prepare(axes)
    for i, t in enumerate(times):
        psi = fields(t)
        rho = np.sum(abs(psi)**2, axis=0)
        schedule.save(schedule.outputs_at(i, t), i, t, rho, psi, None, {})
    schedule.close()


def test_saved_run_imports():
    assert find_spec("euskara.observables.analysis") is None
    assert find_spec("euskara.observables.postprocessing") is None
    assert {
        "radial_history", "radial_profiles", "signal_spectrum", "core_history",
        "fit_growth", "match_profiles", "mode_sidebands", "probe_spectra",
    }.issubset(euskara.postprocessing.__all__)
    assert euskara.postprocessing.angular_average is euskara.angular_average
    assert euskara.postprocessing.temporal_average is euskara.temporal_average


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
def test_components_irregular_times_and_angular_scatter(tmp_path, fmt):
    axis = np.arange(-3, 4)
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")
    r = np.sqrt(x*x+y*y+z*z)

    def fields(t):
        # Opposite angular gradients cancel only in the total density.
        return np.array([np.sqrt(4+x+t), 1j*np.sqrt(4-x+t), np.zeros_like(x)])

    _save(tmp_path, [axis]*3, fields, fmt=fmt)
    h = radial_profiles(tmp_path, [0, 1, 2, 3], components=True)
    assert h["component_profiles"].shape == (3, 3, 3)
    assert_allclose(h["component_profiles"].sum(axis=1), h["profiles"])
    assert_allclose(h["profiles"][:, 0], [8, 10, 16])
    # Trapezoidal weights are 1/8, 4/8 and 3/8.
    assert_allclose(h["mean_density"], 12)
    assert_allclose(h["density_std"], np.sqrt(10))
    assert_allclose(h["component_mean_density"][:, 0], [6, 6, 0])
    assert_allclose(h["component_density_std"][:, 0], [np.sqrt(2.5)]*2 + [0])
    assert_allclose(h["angular_std"], 0, atol=1e-13)
    assert_allclose(h["component_angular_std"][:, :2, 1], x[(r>=1) & (r<2)].std())
    assert_allclose(h["component_shell_mass"].sum(axis=1), h["shell_mass"])
    assert_allclose(h["enclosed_mass"][:, -1], (r <= 3).sum()*np.array([8, 10, 16]))
    assert_allclose(h["rms_radius"], np.sqrt(np.mean(r[r<=3]**2)))
    assert np.isnan(h["component_rms_radius"][:, 2]).all()
    assert np.isnan(h["component_fraction_radii"][:, 2]).all()
    np.savez_compressed(tmp_path/"summary.npz", **h)
    with np.load(tmp_path/"summary.npz", allow_pickle=False) as archive:
        assert_allclose(core_history(archive, core_radius=1)["core_mass"], [8, 10, 16])
        for key, values in h.items():
            assert_array_equal(archive[key], values)


def test_cell_distances_aperture_and_reuse(tmp_path):
    axes = [np.arange(-6, 7)*.5, np.arange(-3, 4), np.arange(-2, 3)*2.]
    x, y, z = np.meshgrid(*axes, indexing="ij")

    def fields(t):
        f = np.zeros_like(x)
        for pos, mass in [(0, 4), (.5, 3), (2, 2), (3, 100)]:
            f[(x == pos) & (y == 0) & (z == 0)] = np.sqrt(mass)
        return f[None]

    _save(tmp_path, axes, fields, variables=("rho",))
    h = radial_profiles(tmp_path, [0, .5, 1, 2])
    assert_allclose(h["shell_mass"][0], [4, 3, 2])
    assert_allclose(h["enclosed_mass"][0], [4, 7, 9])
    assert_allclose(h["box_mass"], 109)
    assert_allclose(h["central_density"], 4)
    assert_allclose(h["peak_density"], 100)
    assert_allclose(h["fraction_radii"][0], [.5, 2, 2])
    assert_allclose(h["rms_radius"], np.sqrt((3*.25+2*4)/9))
    other = radial_profiles(tmp_path, [0, 2], fractions=[.2, .5, 1.])
    assert_allclose(other["fraction_radii"][0], [0, .5, 2])
    assert_allclose(other["rms_radius"], h["rms_radius"])
    direct = core_history(tmp_path, h["edges"], core_radius=.5, t_start=1)
    cached = core_history(h, core_radius=.5, t_start=1)
    for name in direct:
        assert_allclose(cached[name], direct[name])
    assert_allclose(cached["core_mass"], 4)
    assert_allclose(core_history(h, core_radius=1)["core_mass"], 7)
    with pytest.raises(ValueError, match="radial_profiles"):
        core_history(radial_history(tmp_path, h["edges"]), core_radius=1)
    with pytest.raises(ValueError, match="already fixes"):
        core_history(h, core_radius=1, stride=2)
    with pytest.raises(ValueError, match="volume_psi"):
        radial_profiles(tmp_path, [0, 2], components=True)


def test_moving_centres_and_selected_calendar(tmp_path):
    axis = np.arange(-5, 6)
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")

    def fields(t):
        shift = t/2
        line = (y == 0) & (z == 0)
        return np.array([np.where(line & (x == shift), 2., 0.),
                         np.where(line & (x == shift+1), 1., 0.)])

    _save(tmp_path, [axis]*3, fields, times=(0., 2., 4., 6.))
    h = radial_profiles(tmp_path, [0, 1, 2], center="peak", stride=2)
    assert_array_equal(h["time"], [0, 4])
    assert_allclose(h["centers"][:, 0], [0, 2])
    assert_allclose(h["central_density"], 4)
    light = radial_history(tmp_path, [0, 1, 2], follow_peak=True, stride=2)
    for key in light:
        assert_allclose(light[key], h[key])
    com = radial_profiles(tmp_path, [0, 1, 2], center="com", t_start=1, t_end=5,
                          components=True)
    assert_allclose(com["centers"][:, 0], [1.2, 2.2])
    assert_allclose(com["component_rms_radius"], [[.2, .8], [.2, .8]])
    assert_array_equal(com["time"], [2, 4])
    with pytest.raises(ValueError, match="complete spheres"):
        radial_profiles(tmp_path, [0, 3], center="peak")
    with pytest.raises(ValueError, match="bounds"):
        radial_profiles(tmp_path, [0, 2], t_end=7)


def test_empty_shells_and_tied_origin_cells(tmp_path):
    axis = np.arange(6)-2.5
    x, y, z = np.meshgrid(axis, axis, axis, indexing="ij")
    _save(tmp_path, [axis]*3, lambda t: np.sqrt(3+x)[None])
    result = radial_profiles(tmp_path, [0, .1, 1, 2], t_start=1, t_end=1)
    assert_allclose(result["central_density"], 3)
    assert result["counts"][0, 0] == 0
    assert np.isnan(result["profiles"][0, 0]) and np.isnan(result["angular_std"][0, 0])
    assert result["shell_mass"][0, 0] == 0
    assert np.isnan(result["mean_density"]).all() and np.isnan(result["density_std"]).all()


@pytest.mark.parametrize("kwargs", [
    {"fractions": []}, {"fractions": [0]}, {"fractions": [np.nan]}, {"fractions": [1.1]},
    {"stride": 0}, {"stride": True}, {"stride": 1.5},
])
def test_invalid_selections_fail_before_opening_a_run(tmp_path, kwargs):
    with pytest.raises(ValueError):
        radial_profiles(tmp_path, [0, 1, 2], **kwargs)

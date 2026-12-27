"""Finite-volume budgets and controlled tests of remnant inference."""
import csv
import json

import numpy as np
from numpy.testing import assert_allclose
import pytest

from euskara.backgrounds import RadialProfile
from euskara.io import OutputConfig, SaveRule
from euskara.io.selected_output import OutputSchedule
from euskara.postprocessing import (
    characterize_remnant, core_history, identify_remnant, potential_offset,
    radial_profiles, remnant_candidates, stability_report,
)


def _save(path, axis, field, times, *, fmt="npz", variables=("psi",), potential=None):
    config = OutputConfig(address=str(path), format=fmt, save_number=len(times)-1,
                          rules=[SaveRule("volume", list(variables))])
    schedule = OutputSchedule(config, times[-1], {})
    schedule.prepare([axis]*3)
    for i, t in enumerate(times):
        psi = field(t)
        rho = np.sum(abs(psi)**2, axis=0)
        phi = None if potential is None else potential(t)
        schedule.save(schedule.outputs_at(i, t), i, t, rho, psi, phi, {})
    schedule.close()


def _grid(n=16, dx=.25):
    a = np.arange(-n, n+1)*dx
    xyz = np.array(np.meshgrid(a, a, a, indexing="ij"))
    return a, xyz, np.linalg.norm(xyz, axis=0)


def test_particle_budget_and_weighted_trends(tmp_path):
    a, _, r = _grid(5, 1.)
    t = np.array([0., 1., 4., 7.])
    _save(tmp_path, a, lambda x: np.array([np.sqrt(1+x)+0*r, np.ones_like(r), 0*r]), t)
    p = radial_profiles(tmp_path, np.arange(5.), components=True)
    core = core_history(p, core_radius=2)
    assert_allclose(core["core_component_mass"][:, 0], (1+t)*(r < 2).sum())
    assert_allclose(core["core_component_fraction"][:, 1], 1/(2+t))
    assert_allclose(core["halo_mass"], (2+t)*((r >= 2) & (r <= 4)).sum())
    assert_allclose(core["exterior_mass"], (2+t)*(r > 4).sum())
    assert_allclose(core["core_fraction"]+core["halo_fraction"]+core["exterior_fraction"], 1.)
    assert_allclose(core["core_rms_radius"], np.sqrt(np.mean(r[r < 2]**2)))
    assert_allclose(core["boundary_mass_fraction"], 1-(9/11)**3)
    h = core_history(p, method="mass_fraction", mass_fraction=.1)
    assert h["core_radius"] == 2.
    windows = stability_report(core, [(0, 4), (4, 7)])["windows"]
    first = windows[0]["statistics"]
    assert first["central_density"]["mean"] == pytest.approx(4.)
    assert first["core_mass"]["secular_slope"] == pytest.approx((r < 2).sum())
    assert first["core_mass"]["dominant_frequency"] is None
    assert first["core_component_mass"][2]["relative_drift"] is None
    assert_allclose(windows[0]["delta_core"], [.5, .25, .5])
    assert_allclose(windows[1]["delta_core"], [.2, .2])
    with pytest.raises(ValueError, match="interval"):
        stability_report(core, [(-1., 4.)])
    with pytest.raises(ValueError, match="half-density"):
        core_history(p, method="half_density")
    with pytest.raises(ValueError, match="mass_fraction"):
        core_history(p, method="mass_fraction", mass_fraction=1.)


@pytest.mark.parametrize("kind", ["linear", "radial"])
def test_hollow_profile_and_vector_projection(tmp_path, kind):
    a, xyz, r = _grid()
    y = np.exp(-r*r/2)
    psi = xyz*y if kind == "radial" else np.array([r*y, r*y, r*y])/np.sqrt(3.)
    _save(tmp_path, a, lambda t: psi*np.exp(-1j*t), [0., 1.])
    p = radial_profiles(tmp_path, np.arange(17)*.25, components=True, field_representation="vector")
    core = core_history(p, method="half_density")
    assert core["core_radius"] == pytest.approx(1.75, abs=.25)
    assert_allclose(core["peak_radius"], 1)
    model = RadialProfile(a[16:], [a[16:]*np.exp(-a[16:]**2/2)], [-1.])
    eq = identify_remnant(p, candidates={"test": model}, scale_bounds=(1., 1.))
    assert eq["polarization"] == kind
    assert eq["polarization_metrics"][kind+"_share"] == pytest.approx(1.)
    assert eq["central_derivatives"] is None

    # A cached tensor alone, from a reduction made before rotation metadata,
    # is insufficient even when its numerical projection is perfect.
    p.pop("field_representation")
    old = identify_remnant(p, candidates={"test": model}, scale_bounds=(1., 1.))
    assert old["polarization"] is None and old["polarization_metrics"] == {}


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
def test_triplet_rotation_law_leaves_scalar_measurements_intact(tmp_path, fmt):
    a, _, r = _grid(8, .5)
    amp = np.exp(-r**2/2)
    psi = np.array([amp, amp*0, amp*0])
    _save(tmp_path, a, lambda t: psi*np.exp(-1j*t), np.arange(16)*np.pi/4, fmt=fmt)
    x = np.linspace(0, 5, 501)
    model = RadialProfile(x, [np.exp(-x**2/2)], [-1.])
    options = dict(candidates={"gaussian": model}, scale_bounds=(1., 1.),
                   core_method="fixed", core_radius=1.)
    unknown = characterize_remnant(tmp_path, **options)
    assert unknown["field_representation"] == "unknown"
    assert any("field_representation" in note for note in unknown["notes"])
    vector = characterize_remnant(tmp_path, field_representation="vector", **options)
    assert vector["equilibrium"]["polarization"] == "linear"
    assert vector["equilibrium"]["polarization_metrics"]["linear_share"] == pytest.approx(1.)
    (tmp_path/"run_metadata.json").write_text(json.dumps({
        "evolution": {"field_representation": "scalar"}, "field_components": 3}))
    scalar = characterize_remnant(tmp_path, output_dir=tmp_path/"report", **options)
    assert scalar["field_representation"] == scalar["equilibrium"]["field_representation"] == "scalar"
    with (tmp_path/"report"/"summary.csv").open() as stream:
        summary = dict(csv.reader(stream))
    assert summary["field_representation"] == "scalar" and not summary["polarization"]
    assert "linear_share" not in summary and "radial_share" not in summary
    for result in (unknown, scalar):
        assert result["equilibrium"]["polarization"] is None
        assert result["equilibrium"]["polarization_metrics"] == {}
        assert {"direction_tensor", "radial_mass", "off_center_mass"}.isdisjoint(result["profiles"])
        for key in ("profiles", "component_profiles", "component_shell_mass", "field_probes"):
            assert_allclose(result["profiles"][key], vector["profiles"][key])
        assert_allclose(result["core"]["core_mass"], vector["core"]["core_mass"])
        assert result["frequencies"]["components"][0]["phase"]["peak_omega"] == pytest.approx(1.)
    with pytest.raises(ValueError, match="field_representation"):
        characterize_remnant(tmp_path, field_representation="vector", **options)


def test_old_models_and_invalid_declarations(tmp_path):
    a, xyz, _ = _grid(4, 1.)
    _save(tmp_path, a, lambda t: xyz, [0., 1.])
    meta = tmp_path/"run_metadata.json"
    def read(rep="auto"):
        return radial_profiles(tmp_path, np.arange(4.), components=True, field_representation=rep)
    for name, expected in (("ell_boson", "scalar"), ("proca", "vector"), ("custom", "unknown")):
        meta.write_text(json.dumps({"evolution": {"field_representation": "auto"}, "models": {name: []}}))
        p = read()
        assert p["field_representation"] == expected
        assert ("direction_tensor" in p) == (expected == "vector")
    assert read("scalar")["field_representation"] == "scalar"
    with pytest.raises(ValueError, match="field_representation"):
        read("other")
    meta.write_text(json.dumps({"models": {"ell_boson": []}}))
    with pytest.raises(ValueError, match="field_representation"):
        read("vector")
    meta.write_text(json.dumps({"field_components": 2}))
    with pytest.raises(ValueError, match="field_components"):
        read()
    meta.unlink()
    (tmp_path/"parameters.txt").write_text("field_representation >>> scalar\n")
    assert read()["field_representation"] == "scalar"


def test_decay_rate_and_angular_frequency():
    t = np.arange(801)*.1
    y = 2+np.exp(-.025*t)*np.cos(2*np.pi*t/5)
    core = dict(time=t, core_mass=y, core_radius=1., edges=np.array([0., 1., 2.]),
                counts=np.ones((len(t), 2)), profiles=np.column_stack([y, y]))
    stats = stability_report(core)["windows"][0]["statistics"]["core_mass"]
    assert stats["dominant_frequency"] == pytest.approx(2*np.pi/5, rel=.01)
    assert stats["relaxation_rate"] == pytest.approx(.025, rel=.05)
    core["core_mass"] = np.ones_like(t)
    stats = stability_report(core)["windows"][0]["statistics"]["core_mass"]
    assert stats["dominant_frequency"] is None and stats["relaxation_rate"] is None


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
def test_signed_carriers_assignment_and_common_gauge(tmp_path, fmt):
    a, _, r = _grid(10, .25)
    grid = np.linspace(0, 6, 601)
    beta = np.array([-1., -.625])
    offset = .25
    def amplitudes(x):
        return np.array([np.exp(-x*x/4), .3*(1-x)*np.exp(-x*x/3)])
    model = RadialProfile(grid, amplitudes(grid), beta, potential=-1/(1+grid))
    t = np.arange(32)*np.pi/2
    def fields(x):
        phase = np.exp(-1j*(beta+offset)*x)
        return (amplitudes(r)*phase[:, None, None, None])[::-1]
    _save(tmp_path, a, fields, t, fmt=fmt, variables=("psi", "phi"),
          potential=lambda x: -1/(1+r)+offset+.01*(x-t[-1]/2))
    report = characterize_remnant(tmp_path, candidates={"pair": model}, scale_bounds=(1., 1.),
                                   output_dir=tmp_path/"report")
    eq = report["equilibrium"]
    assert eq["configuration"] == "pair" and eq["polarization"] is None
    assert eq["identification"] == "supported"
    assert eq["checks"] == dict(density="passed", components="passed", frequencies="passed")
    assert np.all(eq["component_errors"] < .1)
    assert_allclose(eq["relative_frequency_error"], 0., atol=2e-5)
    assert eq["nodes"] == (0, 1)
    assert_allclose(eq["component_indices"], [1, 0])
    assert eq["potential_offset"] == pytest.approx(offset, abs=1e-5)
    assert_allclose(eq["shifted_energies"], beta+offset, atol=1e-5)
    assert_allclose(eq["measured_frequencies"], (beta+offset)[::-1])
    assert_allclose(eq["frequency_error"], 0., atol=1e-5)
    assert eq["radius_censored"] and report["core"]["core_radius"] == a[-1]
    assert_allclose(report["halo"]["halo_mass"], 0)
    assert report["frequencies"]["source"] == "volume_psi"
    assert all(f.stat().st_size for f in report["files"])
    with (tmp_path/"report"/"history.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == len(t)
    with (tmp_path/"report"/"energy_comparison.csv").open() as stream:
        energy_rows = list(csv.DictReader(stream))
        assert [int(r["saved_channel"]) for r in energy_rows] == [1, 0]
        assert_allclose([float(r["frequency_error"]) for r in energy_rows], 0., atol=1e-5)
        assert_allclose([float(r["relative_frequency_error"]) for r in energy_rows], 0., atol=2e-5)
    with (tmp_path/"report"/"equilibrium.csv").open() as stream:
        rows = list(csv.DictReader(stream))
        assert [int(r["saved_channel"]) for r in rows] == [1, 0]
        assert_allclose([float(r["component_relative_l2"]) for r in rows], eq["component_errors"])
    with (tmp_path/"report"/"summary.csv").open() as stream:
        assert dict(csv.reader(stream))["identification"] == "supported"
    with pytest.raises(FileExistsError):
        characterize_remnant(tmp_path, candidates={"pair": model}, scale_bounds=(1., 1.),
                              output_dir=tmp_path/"report")
    one = RadialProfile(grid, [np.linalg.norm(amplitudes(grid), axis=0)], beta[:1])
    test = identify_remnant(report["profiles"], candidates={"single": one}, scale_bounds=(1., 1.),
                             frequencies=report["frequencies"])
    assert test["configuration"] is None and test["density_compatible"] and test["conflicts"]
    assert test["identification"] == "conflict" and test["checks"]["frequencies"] == "failed"
    assert test["shifted_energies"] is None and test["frequency_error"] is None
    partial = identify_remnant(report["profiles"], candidates={"pair": model},
                               scale_bounds=(1., 1.), frequencies=report["frequencies"])
    assert partial["identification"] == "partial"
    assert partial["checks"]["frequencies"] == "unavailable"
    incomplete = dict(report["frequencies"], components=[None, report["frequencies"]["components"][1]])
    partial = identify_remnant(report["profiles"], candidates={"pair": model},
                               scale_bounds=(1., 1.), frequencies=incomplete,
                               mean_potential=(r, -1/(1+r)+offset))
    assert partial["identification"] == "partial" and partial["checks"]["frequencies"] == "partial"
    with pytest.raises(ValueError, match="same interval"):
        identify_remnant(report["profiles"], t_start=t[1], frequencies=report["frequencies"])


def test_joint_match_does_not_hide_a_poorly_fitted_weak_channel(tmp_path):
    a, _, r = _grid(8, .25)
    grid = np.linspace(0, 5, 501)
    amp = np.exp(-grid**2/2)
    model = RadialProfile(grid, [amp, .1*amp], [-1., -.5], potential=-1/(1+grid))

    def fields(t):
        return np.array([np.exp(1j*t), .15*np.exp(.5j*t)])[:, None, None, None]*np.exp(-r**2/2)

    _save(tmp_path, a, fields, np.arange(32)*np.pi/2, variables=("psi", "phi"),
          potential=lambda time: -1/(1+r))
    result = characterize_remnant(tmp_path, candidates={"pair": model}, scale_bounds=(1., 1.))
    eq = result["equilibrium"]
    assert eq["component_error"] < .1 < eq["component_errors"][1]
    assert eq["identification"] == "partial"
    assert eq["checks"] == dict(density="passed", components="partial", frequencies="passed")
    assert any("Channel 1" in note for note in result["notes"])


def test_missing_streams_and_failed_fit(tmp_path):
    a, _, r = _grid(6, .5)
    _save(tmp_path, a, lambda t: np.array([np.exp(-r**2)]), [0., 1., 3.], variables=("rho",))
    uniform = RadialProfile(np.arange(9.), np.ones((1, 9)), [-1.])
    result = characterize_remnant(tmp_path, candidates={"flat": uniform}, scale_bounds=(1., 1.))
    assert result["core"] is result["stability"] is result["halo"] is None
    assert result["equilibrium"]["configuration"] is None
    assert result["equilibrium"]["identification"] == "unresolved"
    assert result["equilibrium"]["polarization"] is result["frequencies"] is None
    assert result["notes"]
    with pytest.raises(ValueError, match="agreement radius"):
        core_history(result["profiles"], method="profile_fit", equilibrium=result["equilibrium"])
    result = characterize_remnant(tmp_path, candidates=False, core_method="fixed", core_radius=1.)
    assert result["equilibrium"] is None and result["core"]["core_radius"] == 1.
    assert "core_component_mass" not in result["core"]


def test_references_and_scale_recovery():
    models = remnant_candidates(multifrequency_fractions=(.12, .6))
    p = models["multifrequency_0.12"]
    assert_allclose(p.particle_numbers/p.particle_numbers.sum(), [.88, .12], atol=1e-6)
    r = np.linspace(.05, 8.05, 81)
    scale = 1.35
    density = np.sum([np.interp(scale*r, p.r, y)**2 for y in p.profiles], axis=0)*scale**4
    profiles = dict(time=np.array([0., 1.]), profiles=np.stack([density]*2), radius=r,
                    edges=np.arange(82)*.1, counts=np.ones((2, len(r))))
    eq = identify_remnant(profiles, candidates=models)
    assert eq["configuration"] == "multifrequency_0.12"
    assert eq["identification"] == "density_only" and eq["fraction_search"] is None
    assert eq["scale"] == pytest.approx(scale, rel=1e-5)
    assert_allclose(eq["particle_numbers"], p.particle_numbers*scale, rtol=1e-5)
    assert_allclose(eq["equilibrium_energies"], p.betas*scale**2, rtol=1e-5)
    assert_allclose(eq["central_amplitudes"], p.profiles[:, 0]*scale**2, rtol=1e-5)
    assert eq["nodes"] == (0, 1) and eq["polarization"] is None
    assert next(row for row in eq["ranking"] if row["name"] == "radial")["central_derivatives"][0] > 0
    with pytest.raises(ValueError, match="fractions"):
        remnant_candidates("multifrequency", multifrequency_fractions=[1.])
    with pytest.raises(ValueError, match="tolerance"):
        identify_remnant(profiles, tolerance=0.)


def test_refine_between_samples_and_keep_the_boundary():
    model = remnant_candidates("multifrequency", multifrequency_fractions=(.37,))["multifrequency_0.37"]
    r = np.linspace(.05, 8.05, 81)
    scale = 1.35
    y = sum(np.interp(scale*r, model.r, f)**2 for f in model.profiles)*scale**4
    p = dict(time=np.array([0., 1.]), profiles=np.stack([y, y]), radius=r,
             edges=np.arange(82)*.1, counts=np.ones((2, len(r))))
    grid = (.2, .3, .4, .5)
    fit = identify_remnant(p, refine_fractions=grid)
    search = fit["fraction_search"]
    assert fit["configuration"] == "multifrequency" and fit["identification"] == "density_only"
    assert fit["scale"] == pytest.approx(scale, abs=.002)
    assert search["fraction"] == pytest.approx(.37, abs=.001)
    assert not search["at_boundary"]
    assert [v["fraction"] for v in search["trials"] if v["coarse"]] == list(grid)
    assert fit["density_error"] < min(v["density_error"] for v in search["trials"] if v["coarse"])
    limited = identify_remnant(p, refine_fractions=(.2, .3))["fraction_search"]
    assert limited["at_boundary"] and limited["fraction"] == .3
    for bad in ((), (.2,), (.3, .2), (.3, .3), (0., .3), (.3, 1.), (.2, np.nan)):
        with pytest.raises(ValueError, match="refine_fractions"):
            identify_remnant(p, refine_fractions=bad)
    with pytest.raises(ValueError, match="fraction_tol"):
        identify_remnant(p, refine_fractions=grid, fraction_tol=0.)
    with pytest.raises(ValueError, match="explicit candidates"):
        identify_remnant(p, candidates={"test": model}, refine_fractions=grid)


def test_swapped_refined_channels_and_export(tmp_path):
    a, _, r = _grid(14, .4)
    p = remnant_candidates("multifrequency", multifrequency_fractions=(.35,))["multifrequency_0.35"]
    amplitudes = np.array([np.interp(r, p.r, y) for y in p.profiles])
    phi = np.interp(r, p.r, p.potential)+.08

    def fields(t):
        return (amplitudes*np.exp(-1j*(p.betas+.08)*t)[:, None, None, None])[::-1]

    _save(tmp_path, a, fields, np.arange(32)*4., variables=("psi", "phi"),
          potential=lambda time: phi, fmt="hdf5")
    result = characterize_remnant(tmp_path, np.linspace(0, 5.6, 43), refine_fractions=(.2, .3, .4, .5),
                                   output_dir=tmp_path/"report")
    eq = result["equilibrium"]
    assert eq["identification"] == "supported" and eq["configuration"] == "multifrequency"
    assert_allclose(eq["component_indices"], [1, 0])
    assert_allclose(eq["component_fractions"], [.65, .35], atol=.003)
    assert eq["potential_offset"] == pytest.approx(.08, abs=.001)
    with (tmp_path/"report"/"fraction_scan.csv").open() as stream:
        trials = list(csv.DictReader(stream))
    assert len(trials) == len(eq["fraction_search"]["trials"])
    assert sum(row["coarse"] == "True" for row in trials) == 4


def test_potential_difference():
    assert potential_offset([1, 3], [-3, -1], [1, -1]) == pytest.approx(1.)
    for weight in ([-1, 1], [0, 0], [1, np.nan], [1]):
        with pytest.raises(ValueError, match="common grid"):
            potential_offset(weight, [0., 1.], [1., 2.])


def test_moving_potential_on_common_cells(tmp_path):
    a, xyz, r = _grid(7, .5)
    grid = np.linspace(0, 7., 1401)
    model = RadialProfile(grid, [np.exp(-grid**2/2)], [-1.], potential=-1/(1+grid))

    def radius(t):
        return np.linalg.norm(xyz-np.array([.5*t, 0, 0])[:, None, None, None], axis=0)

    _save(tmp_path, a, lambda t: np.exp(-radius(t)**2/2)[None], [0., 1., 3.],
          variables=("rho", "phi"), potential=lambda t: -1/(1+radius(t))+.2*t)
    result = characterize_remnant(tmp_path, np.arange(5)*.5, center="peak", core_method="fixed",
                                   core_radius=1., candidates={"test": model}, scale_bounds=(1., 1.))
    assert_allclose(result["core"]["core_position"][:, 0], [0., .5, 1.5])
    assert result["equilibrium"]["potential_offset"] == pytest.approx(.3, abs=1e-5)
    assert result["equilibrium"]["frequency_error"] is None


@pytest.mark.parametrize("omega", [0., np.pi])
def test_unresolved_signed_peak(tmp_path, omega):
    a, _, r = _grid(5, .5)
    _save(tmp_path, a, lambda t: np.exp(-r*r-1j*omega*t)[None], np.arange(16.))
    model = RadialProfile(a[5:], [np.exp(-a[5:]**2)], [-1.])
    result = characterize_remnant(tmp_path, core_method="fixed", core_radius=1.,
                                   candidates={"test": model}, scale_bounds=(1., 1.))
    assert result["frequencies"]["components"][0]["phase"]["peak_omega"] == pytest.approx(omega)
    assert result["equilibrium"]["measured_frequencies"] is None


def test_four_apertures_and_windows_against_cartesian_cells(tmp_path):
    """Gaussian centre and a known excess beyond r=2, with a pulsating norm."""
    a, _, r = _grid(12, .25)
    times = np.arange(17)*.5
    density = np.exp(-r*r)*np.where(r < 2., 1., 1.4)
    channels = np.array([.6, .4])

    def fields(t):
        scale = 1+.08*np.sin(2*np.pi*t/8)
        return np.sqrt(channels[:, None, None, None]*scale*density)

    _save(tmp_path, a, fields, times)
    edges = np.arange(11)*.25
    p = radial_profiles(tmp_path, edges, components=True)
    grid = np.linspace(0, 5, 1001)
    reference = RadialProfile(grid, [np.exp(-grid**2/2)], [-1.])
    eq = identify_remnant(p, candidates={"Gaussian": reference}, scale_bounds=(1., 1.))
    assert eq["agreement_radius"] == 2. and not eq["radius_censored"]
    direct_mass = np.array([density[r < x].sum() for x in edges[1:-1]])
    half_mass = .5*density[r <= edges[-1]].sum()
    radii = {"fixed": 1.5, "half_density": .75, "profile_fit": 2.,
             "mass_fraction": edges[1:][np.flatnonzero(direct_mass >= half_mass)[0]]}
    for method, radius in radii.items():
        kwargs = {"core_radius": radius} if method == "fixed" else {}
        h = core_history(p, method=method, equilibrium=eq, **kwargs)
        assert h["core_radius"] == radius
        scale = 1+.08*np.sin(2*np.pi*times/8)
        for tag, mask in (("core", r < radius), ("halo", (r >= radius) & (r <= edges[-1])),
                          ("exterior", r > edges[-1])):
            expected = scale*density[mask].sum()*.25**3
            assert_allclose(h[tag+"_mass"], expected, rtol=1e-12)
            if tag != "exterior":
                assert_allclose(h[tag+"_component_mass"], expected[:, None]*channels)
                rms = np.sqrt(np.average(r[mask]**2, weights=density[mask]))
                assert_allclose(h[tag+"_rms_radius"], rms)
        assert_allclose(h["core_mass"]+h["halo_mass"]+h["exterior_mass"], h["box_mass"])
        stats = stability_report(h, windows=[(0, 4), (4, 8), (0, 8)])
        assert_allclose(stats["delta_core"], abs(scale-1), atol=1e-14)
        # Recompute the mean profile in each window but keep the same aperture.
        for w in stats["windows"]:
            x, y = w["interval"]
            local = scale[(times >= x) & (times <= y)]
            mean = np.average(local, weights=[.5]+[1.]*(len(local)-2)+[.5])
            assert_allclose(w["delta_core"], abs(local/mean-1), atol=1e-14)


def _oscillation_statistics(t, y):
    core = dict(time=t, core_mass=y, core_radius=1., edges=np.array([0., 1., 2.]),
                counts=np.ones((len(t), 2)), profiles=np.column_stack([y, y]))
    return stability_report(core)["windows"][0]["statistics"]["core_mass"]


@pytest.mark.parametrize("rate", [0., .025, -.025])
@pytest.mark.parametrize("samples_per_period", [8., 12.4, 50.])
def test_envelope_is_independent_of_phase_and_affine_baseline(rate, samples_per_period):
    t = np.arange(0., 40.05, 5/samples_per_period)
    for phase in np.arange(8)*np.pi/4:
        y = 3+.001*t+.3*np.exp(-rate*t)*np.cos(2*np.pi*t/5+phase)
        stats = _oscillation_statistics(t, y)
        assert stats["dominant_frequency"] is not None
        if rate:
            assert stats["relaxation_rate"] == pytest.approx(rate, abs=1e-4)
            assert stats["relaxation_r2"] >= .9
            assert stats["relaxation_extrema"] >= 8
        else:
            assert stats["relaxation_rate"] is None
            assert stats["relaxation_r2"] is stats["relaxation_extrema"] is None


@pytest.mark.parametrize("sampling", ["short", "sparse", "irregular", "beating"])
def test_rate_withheld_for_unresolved_or_modulated_signals(sampling):
    t = np.linspace(0., 20., 201) if sampling == "short" else np.linspace(0., 80., 801)
    if sampling == "sparse":
        t = t[::10]
    if sampling == "irregular":
        t[2] += .02
    amp = np.exp(-.025*t) if sampling != "beating" else 1+.4*np.cos(2*np.pi*t/30.)
    stats = _oscillation_statistics(t, 2+amp*np.cos(2*np.pi*t/5+.7))
    assert stats["relaxation_rate"] is None
    if sampling == "irregular":
        assert stats["dominant_frequency"] is None
    else:
        assert stats["dominant_frequency"] is not None

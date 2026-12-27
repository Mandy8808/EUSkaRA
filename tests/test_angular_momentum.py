"""Analytic rotation generators and integration with both output paths."""
import json

import numpy as np
import pytest

import euskara as eu
from euskara.models.validation import _resolve_representation


@pytest.mark.parametrize("charge", [-2, -1, 0, 1, 2])
def test_localized_scalar_vortex(charge):
    (x, y, _), r = eu.RealGrid(18, 48)
    psi = (x + 1j * np.sign(charge) * y)**abs(charge) * np.exp(-r**2 / 2)
    norm = np.sum(abs(psi)**2) * (18 / 48)**3
    result = eu.Ji(psi, 18)
    np.testing.assert_allclose(result["orbital_momentum"], [0, 0, charge * norm], atol=2e-11)
    np.testing.assert_array_equal(result["spin"], np.zeros(3))
    np.testing.assert_allclose(result["angular_momentum"], eu.Li(psi[None], 18))


def test_off_center_packet_and_change_of_origin():
    xyz, _ = eu.RealGrid(24, 64)
    center = np.array([1., -2., .7])
    v = np.array([.3, .7, -.5])
    packet = np.exp(sum(-.5 * (x-a)**2 + 1j*u*x for x, a, u in zip(xyz, center, v)))
    norm = np.sum(abs(packet)**2) * (24 / 64)**3
    for origin in (np.zeros(3), center, np.array([2., 3., -1.])):
        target = norm * np.cross(center - origin, v)
        np.testing.assert_allclose(eu.Li(packet, 24, origin=origin), target, atol=1e-10)
    np.testing.assert_allclose(eu.Si(np.stack([packet, 1j*packet]), 24), 0.)


@pytest.mark.parametrize("axis", [0, 1, 2])
@pytest.mark.parametrize("sign", [-1, 1])
def test_circular_spin_and_scalar_triplet(axis, sign):
    _, radius = eu.RealGrid(12, 21)
    psi = np.zeros((3, *radius.shape), dtype=complex)
    psi[(axis+1) % 3] = np.exp(-radius**2/2)
    psi[(axis+2) % 3] = sign*1j*psi[(axis+1) % 3]
    norm = np.sum(abs(psi)**2) * (12/21)**3
    expected = sign * norm * np.eye(3)[axis]
    np.testing.assert_allclose(eu.Si(psi, 12), expected, atol=1e-12)
    np.testing.assert_allclose(eu.Ji(psi, 12)["angular_momentum"], expected, atol=1e-12)
    np.testing.assert_allclose(eu.Ji(psi, 12, field_representation="scalar")["spin"], 0.)


def test_model_rotation_law_takes_precedence_over_dimension():
    assert _resolve_representation(["ell_boson"], 3, "auto") == "scalar"
    assert _resolve_representation(["proca"], 3, "auto") == "vector"
    assert _resolve_representation(["soliton"], 3, "auto") == "vector"
    assert _resolve_representation(["soliton"], 3, "scalar") == "scalar"
    assert _resolve_representation(["soliton"], 2, "auto") == "scalar"
    for names, rep in [(["ell_boson", "proca"], "auto"), (["ell_boson"], "vector"),
                       (["proca"], "scalar")]:
        with pytest.raises(ValueError, match="field_representation"):
            _resolve_representation(names, 3, rep)


@pytest.mark.parametrize("kwargs", [{"origin": [1., np.nan, 0.]}, {"origin": [1., 0.]},
                                   {"field_representation": "other"}, {"field_representation": "vector"}])
def test_invalid_arguments(kwargs):
    with pytest.raises(ValueError):
        eu.Ji(np.zeros((8, 8, 8)), 8, **kwargs)


def test_combined_momenta_share_derivatives_and_do_not_mutate_field():
    (x,y,z), radius = eu.RealGrid(10, 16)
    k, k2 = eu.KGrid(10, 16)
    psi = ((x+1j*y) * np.exp(-radius**2/2 + .3j*z))[None]
    original = psi.copy()
    calls = []
    def forward(a):
        calls.append("fft")
        return np.fft.fftn(a, axes=(-3, -2, -1))
    def inverse(a):
        calls.append("ifft")
        return np.fft.ifftn(a, axes=(-3, -2, -1))
    angular, linear = eu.Conserv([psi, None, None, radius, k2, k],
                                 dict(Ji=True, Pi=True),
                                 dict(gridlength=10, resol=16, num_threads=1),
                                 obj2=(forward, inverse))
    assert calls == ["fft", "ifft", "ifft", "ifft"]
    np.testing.assert_allclose(linear, eu.Pi(psi, k, (10/16)**3, (forward, inverse)))
    np.testing.assert_allclose(angular["orbital_momentum"], eu.Li(psi, 10))
    np.testing.assert_array_equal(psi, original)


def _models(name):
    r = np.arange(0., 4.1, .02)
    model = dict(profiles=[np.exp(-r**2/2)]*3, dr=[.02], positions=[0.]*3,
                 velocities=[0.]*3, alphas=[1.], phases=[0.], betas=[0.]*3)
    if name == "proca":
        model["polarization"] = ["circular"]
    if name == "ell_boson":
        model["ell"] = [1]
    return {name: [model]}


@pytest.mark.parametrize("fmt", ["hdf5", "npz"])
@pytest.mark.parametrize("selective", [True, False])
def test_proca_evolution_and_named_archives(tmp_path, fmt, selective):
    evo = eu.EvolutionConfig(gridlength=12, resol=12, Plim=4, tmax=.04,
                             absorber_enabled=selective, absorber_strength=.2,
                             absorber_width=3., absorber_min_width_cells=None)
    diag = eu.DiagnosticsConfig(Ji=True, Pi=True, Frequency=True)
    output = dict(format=fmt, address=str(tmp_path), save_number=2)
    if selective:
        output["rules"] = [eu.SaveRule("diagnostics", ["Ji", "Numb_Part"], save_initial=True),
                           eu.SaveRule("diagnostics", ["Pi", "Frequency"], selection=eu.Final())]
    else:
        output["data_save"] = {"save_energies": True}
    plan = eu.estimate_resources(evo, output, diag, field_components=3)
    assert plan.streams["save_energies_Ji"]["bytes_per_sample"] == 9*8
    eu.evolve(_models("proca"), field_components=3, evolution_config=evo,
              diagnostics_config=diag, output_config=output)
    assert eu.read_run_parameters(tmp_path)["field_representation"] == "vector"
    assert "save_energies_Ji" in eu.available_outputs(tmp_path)
    j = eu.read_output(tmp_path, "save_energies_Ji")
    norm = eu.read_output(tmp_path, "save_energies_Numb_Part")["data"]["mass_total"]
    np.testing.assert_allclose(j["time"], [0, .02, .04])
    assert set(j["data"]) == {"orbital_momentum", "spin", "angular_momentum"}
    for v in j["data"].values():
        assert v.shape == (3, 3)
        assert v.dtype.kind == "f"
    np.testing.assert_allclose(j["data"]["spin"][:,2], norm, atol=1.e-12)
    np.testing.assert_allclose(j["data"]["orbital_momentum"], 0., atol=1.e-12)
    np.testing.assert_allclose(j["data"]["angular_momentum"], j["data"]["spin"], atol=1.e-12)
    freq = eu.read_output(tmp_path, "save_energies_Frequency")["data"]["frequency_samples"]
    assert freq.shape == ((1 if selective else 3), 3)


@pytest.mark.parametrize("name,rep", [("ell_boson","auto"), ("soliton","scalar")])
def test_scalar_triplets_remain_scalar_in_evolution(tmp_path, name, rep):
    eu.evolve(_models(name), field_components=3,
              evolution_config=dict(gridlength=12, resol=10, Plim=4, tmax=.02, field_representation=rep),
              comp_conserv_update={"Ji": True}, output_config=dict(
                  address=str(tmp_path), save_number=1, rules=[eu.SaveRule("diagnostics", ["Ji"])]))
    meta = json.loads((tmp_path/"run_metadata.json").read_text())
    assert meta["evolution"]["field_representation"] == "scalar"
    np.testing.assert_array_equal(eu.read_output(tmp_path,"save_energies_Ji")["data"]["spin"], 0.)


@pytest.mark.parametrize("name, expected", [("ell_boson", "scalar"), ("proca", "vector"),
                                             ("soliton", "auto")])
@pytest.mark.parametrize("ji", [False, True])
def test_archived_rotation_law_and_component_profiles(tmp_path, name, expected, ji):
    from euskara.postprocessing import radial_profiles

    if ji and name == "soliton":
        expected = "vector"
    rules = [eu.SaveRule("volume", ["psi"], save_initial=True)]
    if ji:
        rules.append(eu.SaveRule("diagnostics", ["Ji"]))
    eu.evolve(_models(name), field_components=3,
              evolution_config=dict(gridlength=12, resol=10, Plim=4, tmax=.02),
              diagnostics_config={"Ji": ji},
              output_config=dict(address=str(tmp_path), save_number=1, rules=rules))
    assert eu.read_run_parameters(tmp_path)["field_representation"] == expected
    p = radial_profiles(tmp_path, np.arange(5.), components=True)
    assert p["field_representation"] == ("unknown" if expected == "auto" else expected)
    assert ("direction_tensor" in p) == (expected == "vector")
    assert p["component_profiles"].shape == (2, 3, 4)


@pytest.mark.parametrize("ji", [False, True])
def test_incompatible_representation_rejected_before_output(tmp_path, ji):
    with pytest.raises(ValueError, match="field_representation"):
        eu.evolve(_models("proca"), field_components=3, evolution_config={"field_representation":"scalar"},
                  diagnostics_config={"Ji":ji}, output_config={"address":str(tmp_path)})
    assert not list(tmp_path.iterdir())

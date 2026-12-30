"""Check the reference files at the interface between backgrounds and evolution."""
import json
from pathlib import Path

import numpy as np
import pytest

from euskara.backgrounds import load_profile
from euskara.backgrounds.diagnostics import audit_nodes

PROFILES = Path(__file__).resolve().parents[1] / "profiles"


@pytest.mark.parametrize("filename, coupling, central", [
    ("profiles_const_lam_0_n_0_1.npz", 0., 1.),
    ("profiles_const_lam_1_n_0_1.npz", 1., 1.),
    ("profiles_rad_lam_0_n_0_1.npz", 0., 0.),
])
@pytest.mark.parametrize("index", [0, 1])
def test_single_field_collections(filename, coupling, central, index, lfs_input):
    path = lfs_input(PROFILES / filename)
    with np.load(path, allow_pickle=True) as src:
        assert src["arr_0"].shape == (2, 8)
    profile = load_profile(path, index=index, trusted=True, units="background")
    assert profile.r[-1] == pytest.approx(150.)
    assert profile.coupling == pytest.approx(coupling)
    assert profile.profiles[0, 0] == pytest.approx(central)
    assert profile.betas[0] < 0 and profile.particle_numbers[0] > 0
    audit_nodes(profile.r, profile.profiles, (index,))
    converted = profile.to_units("evolution")
    assert converted.coupling == pytest.approx(4 * np.pi * coupling)
    assert np.isfinite(converted.sample(dr=0.01, cutoff=30.)).all()


@pytest.mark.parametrize("index, central", [(0, [.81, .2, 0.]), (1, [.145, .23, 0.])])
def test_two_frequency_collection(index, central, lfs_input):
    path = lfs_input(PROFILES / "profiles_multifrequency.npz")
    with np.load(path, allow_pickle=True) as src:
        records = src["arr_0"]
        assert records.shape == (2, 3, 6)
        x, y, z = records[index]
        for field in (x, y):
            np.testing.assert_allclose(z[4], field[4]-field[0], atol=1e-14)
            np.testing.assert_allclose(z[5], field[5], atol=1e-14)
    p = load_profile(path, index=index, trusted=True, units="background")
    np.testing.assert_allclose(p.profiles[:, 0], central)
    assert p.r[-1] == pytest.approx(150.)
    assert p.betas[0] < p.betas[1] < 0 and p.betas[2] == 0
    assert not p.profiles[2].any()
    audit_nodes(p.r, p.profiles[:2], (0, 1))


def test_three_frequency_simulation_input(lfs_input):
    p = load_profile(lfs_input(PROFILES / "three_frequencies_012.npz"), units="background")
    assert p.r[-1] == pytest.approx(150.)
    np.testing.assert_allclose(p.profiles[:, 0], [.81, .2, .05])
    assert p.betas[0] < p.betas[1] < p.betas[2] < 0
    audit_nodes(p.r, p.profiles, (0, 1, 2))
    table = p.to_units("evolution").sample(dr=0.002, cutoff=30.)
    assert np.isfinite(table).all() and np.all(np.any(table != 0, axis=1))


def test_constrained_profile_and_report(lfs_input):
    path = lfs_input(PROFILES / "multifrequency_N43p5_fraction0p6.npz")
    p = load_profile(path, units="background")
    report = json.loads(path.with_suffix(".json").read_text())
    assert p.r[-1] == pytest.approx(60.)
    assert not p.profiles[2].any() and p.betas[2] == 0
    audit_nodes(p.r, p.profiles[:2], (0, 1))
    np.testing.assert_allclose(p.particle_numbers, [17.4, 26.1, 0.], rtol=1e-7)
    np.testing.assert_allclose(report["masses"], p.particle_numbers[:2], rtol=1e-7)
    np.testing.assert_allclose(report["energy"], p.betas[:2])
    np.testing.assert_allclose(report["central_amplitudes"], p.profiles[:2, 0])

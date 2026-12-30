"""Common potential, rotating reference and growth of the occupied block."""
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from euskara.backgrounds import RadialProfile, load_profile, solvers
from euskara.spectral import LamJval, MultifrequencyBackground, extract_mode, mode_report

PROFILES = Path(__file__).resolve().parents[1] / "profiles"


def test_shooting_preserves_the_common_field_and_adds_one_empty_row():
    seed = solvers.shooting([.6, .8], [0, 0], [[.8, 1.]]*2, r_max=7.)
    bg = MultifrequencyBackground(seed)
    sigma, u = bg.functions
    assert bg.occupied == ("x", "y")
    for i in range(2):
        np.testing.assert_allclose(sigma[i](seed.r), seed.profiles[i], atol=1e-14)
        np.testing.assert_allclose(u[i](seed.r), seed.energies[i]-seed.potential)
    np.testing.assert_array_equal(sigma[2](seed.r), 0.)
    np.testing.assert_allclose(u[2](seed.r), -seed.potential)
    spec, _, _ = bg.spectrum([0, 1], points=12)
    assert [j for j, _ in spec] == [0, 1]
    with pytest.raises(RuntimeError):
        MultifrequencyBackground(replace(seed, converged=False))
    with pytest.raises(ValueError, match="gamma"):
        MultifrequencyBackground(replace(seed, gamma=1))


def test_missing_middle_component_uses_reference_only_in_that_slot():
    r = np.linspace(0, 4, 17)
    phi = -1 / np.sqrt(1+r*r)
    p = RadialProfile(r, [np.exp(-r), 0*r, -np.exp(-2*r)], [-.4, 17., -.1],
                      units="background", coupling=-1., potential=phi)
    bg = MultifrequencyBackground(p.to_units("evolution"), reference_energy=.06)
    assert bg.occupied == ("x", "z") and bg.coupling == -1.
    assert bg.energies == (-.4, .06, -.1)
    sigma, u = bg.functions
    for i in range(3):
        np.testing.assert_allclose(sigma[i](r), p.profiles[i])
        np.testing.assert_allclose(u[i](r), bg.energies[i]-phi, atol=1e-14)
    assert p.betas[1] == 17.
    with pytest.raises(ValueError, match="potential"):
        MultifrequencyBackground(replace(p, potential=None))
    with pytest.raises(ValueError, match="normalized"):
        MultifrequencyBackground(replace(p, coupling=.5))
    with pytest.raises(ValueError, match="reference_energy"):
        MultifrequencyBackground(p, reference_energy=np.nan)
    with pytest.raises(ValueError, match="inside"):
        u[1](5.)
    with pytest.raises(ValueError, match="r_max"):
        bg.spectrum(0, points=16, r_max=4.001)
    with pytest.raises(ValueError, match="distinct"):
        bg.spectrum([0, 0], points=16)


def test_legacy_empty_potential_is_ignored(tmp_path):
    r = np.linspace(0, 4, 21)
    zero = r*0
    phi = -.5/(1+r*r)
    records = [[0., r, zero, zero, zero, zero],
               [-.2, r, np.exp(-r), -np.exp(-r), -.2-phi, -np.gradient(phi, r)]]
    path = tmp_path / "old.npz"
    np.savez(path, np.array([records], dtype=object))
    bg = MultifrequencyBackground(load_profile(path, trusted=True))
    assert bg.occupied == ("y",)
    for i in (0, 2):
        np.testing.assert_allclose(bg.functions[1][i](r), -phi)


def test_triplet_has_no_reference_shift(lfs_input):
    p = load_profile(lfs_input(PROFILES / "three_frequencies_012.npz"))
    bg = MultifrequencyBackground(p, reference_energy=10.)
    assert bg.occupied == ("x", "y", "z")
    np.testing.assert_array_equal(bg.energies, p.betas)


def test_empty_component_bound_states_and_occupied_instability(lfs_input):
    p = load_profile(lfs_input(PROFILES / "multifrequency_N43p5_fraction0p6.npz"))
    growth = []
    for reference in (0., .05, None):
        bg = MultifrequencyBackground(p, reference_energy=reference or 0.)
        sigma, u = bg.functions
        if reference is None:
            # Reproduce the old free box at the same grid and occupied profiles.
            _, extra, checks = LamJval((sigma, (*u[:2], np.zeros_like)), 60., (0., 0.),
                                       0., "multifrequency", Jval=[0], Nptos=64,
                                       diagnostics=True, real=False)
        else:
            _, extra, checks = bg.spectrum(0, points=64, r_max=60.)
        table = mode_report(extra, checks, J=0, polarization="multifrequency",
                            occupied=bg.occupied, near_zero_threshold=1e-4)
        growing = table.loc[table.growing]
        assert len(growing) == 2 and (growing.sector == "occupied").all()
        pair = growing.eigenvalue.to_numpy()
        growth.append(pair[np.argsort(pair.imag)])
        z = table.loc[table.sector == "unoccupied"]
        assert len(z) == 2*(64-1) and not z.unreliable.any()
        assert np.max(abs(z.eigenvalue.to_numpy().real)) < 1e-9
        if reference is None:
            continue
        for i in (0, 1):
            # H_0 sigma_i = E_i sigma_i. Both branches use the same radial state.
            for sign in (-1, 1):
                target = sign*1j*(p.betas[i]-reference)
                k = abs(z.eigenvalue-target).idxmin()
                assert abs(z.loc[k, "eigenvalue"]-target) < 1e-8
                mode = extract_mode(extra, J=0, mode=k, polarization="multifrequency")
                r = mode["radii"]
                a, _ = mode["components"]["z"]
                bound = r*sigma[i](r)
                overlap = abs(np.vdot(bound, r*a)) / (np.linalg.norm(bound)*np.linalg.norm(r*a))
                assert overlap > 1-1e-7
    np.testing.assert_allclose(growth[0], [.00706679-.20827013j, .00706679+.20827013j],
                               rtol=0., atol=1e-7)
    for pair in growth[1:]:
        np.testing.assert_allclose(pair, growth[0], atol=1e-9, rtol=0.)

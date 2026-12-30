"""Proca equilibrium conversion, block conventions and independent mode checks."""
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline

from euskara.backgrounds import load_profile, solvers
from euskara.spectral import (
    ProcaBackground, backgroundOper, extract_mode, match_eigenvalues, mode_report, spectrum,
)


@pytest.fixture
def reference_profile(lfs_input):
    def load(kind, coupling=0, index=0):
        base = "rad" if kind == "radial" else "const"
        path = Path(__file__).parents[1] / "profiles" / f"profiles_{base}_lam_{coupling}_n_0_1.npz"
        return load_profile(lfs_input(path), index=index, trusted=True, units="background")
    return load


@pytest.mark.parametrize("kind,gamma", [("linear", 0), ("circular", 0), ("radial", 1)])
def test_shooting_to_spectrum_and_numeric_roundtrip(tmp_path, kind, gamma):
    seed = solvers.shooting([1.], [0], [[.001, 2.]], r_max=8., gamma=gamma)
    bg = ProcaBackground(seed, kind)
    r = seed.r
    sigma = seed.profiles[0] * r**gamma
    np.testing.assert_allclose(bg.functions[0][0](r), sigma, atol=1e-14)
    np.testing.assert_allclose(bg.functions[1][0](r), seed.energies[0]-seed.potential)
    assert bg.energy == seed.energies[0]
    assert bg.alpha == float(kind == "circular")
    path = tmp_path / "input.npz"
    seed.export_profile(path)
    restored = ProcaBackground(load_profile(path), kind)
    interior = np.linspace(0, r[-1], 111)
    for left, right in zip(bg.functions, restored.functions):
        np.testing.assert_allclose(left[0](interior), right[0](interior), atol=1e-13)
    with pytest.raises(RuntimeError):
        ProcaBackground(replace(seed, converged=False), kind)
    with pytest.raises(ValueError, match="gamma"):
        ProcaBackground(seed, "linear" if gamma else "radial")


@pytest.mark.parametrize("kind,alpha,couplings", [
    ("linear", 0., (0., .3)), ("radial", 0., (0., -.2)),
    ("circular", 1., (1., -1.)), ("circular", 1., (.75, .25)),
])
def test_direct_result_matches_independent_manual_sampling(kind, alpha, couplings, reference_profile):
    p = reference_profile(kind, int(kind == "circular" and sum(couplings) != 0))
    bg = ProcaBackground(p, kind, couplings=couplings)
    sigma = CubicHermiteSpline(p.r, p.profiles[0], p.derivatives[0])
    phi = CubicHermiteSpline(p.r, p.potential, p.potential_derivative)
    functions = ([sigma], [lambda r: p.betas[0]-phi(r)])
    values, extra, checks = bg.spectrum([0, 1], points=24, r_max=30.)
    for j in (0, 1):
        manual, _, _, radii, diagnostics = spectrum(
            functions, [j, 24, 30.], couplings, alpha, kind, diagnostics=True)
        a, b = match_eigenvalues(manual, dict(values)[j])
        assert a.size == b.size == 6*23
        np.testing.assert_allclose(a, b, atol=1e-9)
        np.testing.assert_array_equal(dict(extra)[j][0], radii)
        assert np.max(dict(checks)[j]["scaled_residuals"]) < 1e-10
        assert np.max(diagnostics["scaled_residuals"]) < 1e-10


@pytest.mark.parametrize("coupling", [0, 1])
def test_constant_polarizations_isospectral_without_spin(coupling, reference_profile):
    p = reference_profile("linear", coupling)
    spectra = [ProcaBackground(p, kind).spectrum([0, 1], points=40, r_max=35.)[0]
               for kind in ("linear", "circular")]
    for j in (0, 1):
        a, b = match_eigenvalues(*(dict(s)[j] for s in spectra))
        assert len(a) == 6*39
        np.testing.assert_allclose(a, b, rtol=1e-9, atol=1e-6)


def test_same_circular_background_different_density_and_spin_blocks(reference_profile):
    p = reference_profile("circular", coupling=1)
    density = ProcaBackground(p, "circular")
    spin = ProcaBackground(p, "circular", couplings=(0., 1.))
    assert density.couplings == (1., 0.) and spin.couplings == (0., 1.)
    targets = []
    for bg in (density, spin):
        _, extra, checks = bg.spectrum(0, points=64, r_max=60.)
        report = mode_report(extra, checks, J=0, polarization="circular")
        modes = report.loc[~report.unreliable & ~report.near_zero & (report.sector == "in-plane")]
        targets.append(abs(modes.eigenvalue).min())
    np.testing.assert_allclose(targets, [.558543, .257040], atol=2e-6)


def test_radial_reference_eigenvalue_and_component_weights(reference_profile):
    bg = ProcaBackground(reference_profile("radial", index=1), "radial")
    _, extra, checks = bg.spectrum(1, points=96, r_max=100.)
    table = mode_report(extra, checks, J=1, polarization="radial")
    target = .015281 - .275689j
    k = abs(table.eigenvalue-target).idxmin()
    mode = extract_mode(extra, J=1, polarization="radial", mode=k)
    assert abs(mode["eigenvalue"]-target) < 2e-6
    assert table.loc[k, "growing"] and table.loc[k, "sector"] == "polar"
    np.testing.assert_allclose([table.loc[k, "w_radial"], table.loc[k, "w_poloidal"]],
                               [.400167, .599833], atol=2e-6)
    np.testing.assert_allclose(mode["components"]["toroidal"], 0., atol=1e-8)


def test_polarization_units_and_domain_guards(reference_profile):
    p = reference_profile("linear")
    with pytest.raises(ValueError, match="polarization"):
        ProcaBackground(p, "elliptic")
    with pytest.raises(ValueError, match="origin"):
        ProcaBackground(p, "radial")
    with pytest.raises(ValueError, match="origin"):
        ProcaBackground(reference_profile("radial"), "linear")
    with pytest.raises(ValueError, match="one radial"):
        ProcaBackground(replace(p, profiles=p.profiles.repeat(2, axis=0),
                                derivatives=None, betas=p.betas.repeat(2)), "linear")
    with pytest.raises(ValueError, match="potential"):
        ProcaBackground(replace(p, potential=None), "circular")
    with pytest.raises(ValueError, match="ell_boson"):
        ProcaBackground(replace(p, ell=0), "linear")
    with pytest.raises(ValueError, match="effective coupling"):
        ProcaBackground(p, "circular", couplings=(0., 1.))
    for bad in ((1.,), (0., np.inf), (False, 1.), (0., 1j)):
        with pytest.raises(ValueError, match="finite real pair"):
            ProcaBackground(p, "linear", couplings=bad)
    bg = ProcaBackground(reference_profile("linear", 1).to_units("evolution"), "circular",
                         couplings=(1., 3.))
    ops = backgroundOper(bg.functions, [1, 8, 24.], bg.couplings, bg.alpha)
    assert ops[-1] == 4.
    with pytest.raises(ValueError, match="r_max"):
        bg.spectrum(0, points=24, r_max=200.)

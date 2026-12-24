"""Free ell-boson multiplets, independent radial checks and the 3D bridge."""
from dataclasses import replace

import numpy as np
import pytest
from scipy.integrate import simpson

from euskara.backgrounds import load_profile, solvers
from euskara.backgrounds.asymptotics import _coulomb_tail, _inward_tail
from euskara.models.models import Models
from euskara.models.validation import validate_models
from euskara.observables.background_conserv_quant import Tf, energEng, massVal


@pytest.fixture(scope="module")
def excited():
    return solvers.ell_boson(2, nodes=1)


# Stored en values before extension from AGS_ell_boson/ell_boson at 2a09310.
# The zero-node ell=0 cell was edited later. The reference here is its output.
@pytest.mark.parametrize("ell,n,reference", [
    (0, 0, -.162769207438), (0, 1, -.030796537272),
    (1, 0, -.486964455323), (1, 1, -.158369327241),
    (2, 0, -.677015874484), (2, 1, -.285050877221),
    (3, 0, -.799122157065), (3, 1, -.392332663288),
    (4, 0, -.884676713202), (4, 1, -.481346336027),
    (5, 0, -.948367496307), (5, 1, -.555633430),
    (6, 0, -.997892147241),
])
def test_article_energy_and_flux(ell, n, reference):
    b = solvers.ell_boson(ell, nodes=n, normalization="ags")
    assert b.ell == b.gamma == ell and b.Lambda == 0
    assert b.nodes == (n,) and b.profiles.shape == (1, len(b.r))
    assert b.total_particles == pytest.approx(4*np.pi*(2*ell+1), rel=1e-12)
    assert b.ags_energy == pytest.approx(reference, abs=5e-8)
    np.testing.assert_allclose(2*b.energies[0], b.ags_energy, rtol=2e-13)
    assert b.r[-1]**2*b.potential_derivative[-1] == pytest.approx(2*ell+1, rel=2e-8)
    assert b.potential[-1]+b.r[-1]*b.potential_derivative[-1] == pytest.approx(0, abs=1e-13)


def test_scaling_round_trip_and_fixed_total(excited):
    b = excited
    assert b.central_potentials[0] == pytest.approx(1.)
    scaled = solvers.normalize_ell_boson(b, "particles", total_particles=43.5)
    assert scaled.total_particles == pytest.approx(43.5, rel=1e-12)
    s = 43.5/b.total_particles
    np.testing.assert_allclose(scaled.node_radii[0], b.node_radii[0]/s)
    np.testing.assert_allclose(scaled.central_amplitudes, b.central_amplitudes*s**4)
    np.testing.assert_allclose(scaled.energies, b.energies*s**2)
    assert b.ags_energy == pytest.approx(scaled.ags_energy)
    back = solvers.normalize_ell_boson(scaled)
    for name in ("r", "profiles", "derivatives", "potential", "potential_derivative", "energies"):
        np.testing.assert_allclose(getattr(back, name), getattr(b, name), rtol=2e-13)


def test_independent_physical_equations_and_virial(excited):
    b = excited
    p = b.to_profile(units="background")
    r, sigma, ds = p.r, p.profiles[0], p.derivatives[0]
    assert sigma[0] == ds[0] == 0.
    # Test the original radial equation with the angular barrier, independently
    # of the conditioned variable used for the integration.
    centrifugal = b.ell*(b.ell+1)
    lhs = np.gradient(r*r*ds, r)
    rhs = (centrifugal+r*r*(b.potential-b.energies[0]))*sigma
    np.testing.assert_allclose(lhs[2:-2], rhs[2:-2], atol=3e-4)
    kinetic = simpson((r*ds)**2 + centrifugal*sigma**2, x=r)
    assert -3*kinetic == pytest.approx(b.energies[0]*b.total_particles/(4*np.pi), rel=1e-7)
    assert Tf((r, b.profiles[0], None), b.ell) == pytest.approx(2*np.pi*kinetic, rel=6e-5)
    assert massVal(r, b.profiles[0]**2, gamma=2, integrationMetho="simpson") == pytest.approx(b.total_particles)
    assert energEng(r, b.profiles[0]**2, 1., gamma=2) == pytest.approx(b.energies[0], rel=1e-6)


def test_three_solvers_on_the_same_finite_domain():
    cases = [solvers.ell_boson(2, method=m, r_max=14.) for m in ("shooting", "fitting", "collocation")]
    for b in cases:
        assert b.residuals["boundary"] <= 1e-8
        np.testing.assert_allclose(b.energies, cases[-1].energies, rtol=2e-7)
        np.testing.assert_allclose(b.to_profile().profiles, cases[-1].to_profile().profiles, atol=1e-8)
    assert cases[1].iterations > 0


@pytest.mark.parametrize("ell", [0, 1, 2])
def test_radial_collocation_at_the_same_total_and_radius(ell):
    # The general solver constrains an integrated particle number and solves
    # for E_B. The multiplet solver instead fixes u(0) and infers E_B.
    b = solvers.ell_boson(ell)
    radial = solvers.collocation(b, nodes=[0], r_max=b.r[-1], tol=1e-8,
                                 gamma=float(ell), particle_numbers=[b.total_particles])
    np.testing.assert_allclose(radial.energies, b.energies, rtol=2e-8)
    np.testing.assert_allclose(radial.potential, b.potential, atol=2e-8, rtol=0.)
    np.testing.assert_allclose(radial.to_profile(units="background").profiles,
                               b.to_profile(units="background").profiles,
                               atol=2e-8, rtol=0.)


@pytest.mark.parametrize("ell,n", [(5, 0), (6, 0), (8, 1)])
def test_extended_normalization_and_signed_tail(ell, n):
    b = solvers.ell_boson(ell, n, normalization="ags")
    end = b.r[-1] + 7000/np.sqrt(b.central_potentials[0])
    p = b.to_profile(units="background", outer_radius=end, tail_points=4800)
    assert p.particle_numbers[0]/(4*np.pi*(2*ell+1)) == pytest.approx(1., abs=1e-8)
    assert p.tail["slope_error"][0] < 1e-5
    exterior = p.r >= p.tail["blend_end"]
    assert np.all((-1)**n*p.profiles[0, exterior] >= 0)
    assert np.all(np.diff(abs(p.profiles[0, exterior])) <= 1e-40)
    assert abs(p.profiles[0, -1]) < 1e-80


def test_inward_tail_matches_tricomi(monkeypatch):
    from euskara.backgrounds import asymptotics
    r = np.linspace(20., 65., 601)
    args = (r, -.005, 1.1, 1.7, 3)
    direct = _coulomb_tail(*args)
    inward = _inward_tail(*args)
    for a, b in zip(direct, inward):
        np.testing.assert_allclose(a, b, rtol=2e-9, atol=0)
    monkeypatch.setattr(asymptotics, "hyperu", lambda a, b, z: np.full_like(z, np.nan))
    np.testing.assert_allclose(_coulomb_tail(*args)[0], direct[0], rtol=2e-9, atol=0)


def test_profile_export_and_spherical_density(excited, tmp_path):
    b = excited
    b.save(tmp_path/"checkpoint.npz")
    loaded = solvers.BackgroundResult.load(tmp_path/"checkpoint.npz")
    assert loaded.ell == 2 and loaded.normalization == "natural"
    loaded.export_profile(tmp_path/"initial.npz", units="background")
    p = load_profile(tmp_path/"initial.npz")
    assert p.ell == 2 and p.coupling == 0.
    np.testing.assert_allclose(p.profiles[0], b.r**2*b.profiles[0]/np.sqrt(2*np.pi))
    np.testing.assert_allclose(p.particle_numbers, b.particle_numbers/(4*np.pi*np.sqrt(2)))
    model = p.to_ell_boson(.002, 12.)
    validate_models(model, 5)
    params = dict(resol=20, gridlength=26., num_threads=1, lambda_value=0.,
                  Boverlap=False, Plim=12., rmax=13.)
    grid, (psi, density) = Models(**model).call_model(5, params)
    radius = grid[3]
    table = model["ell_boson"][0]["profiles"][0]
    target = np.where(radius <= 12, table[np.minimum((radius/.002).astype(int), len(table)-1)]**2, 0.)
    assert psi.shape == (5, 20, 20, 20) and target.max() > 0
    np.testing.assert_allclose(density.sum(axis=0), target, atol=1e-13)
    with pytest.raises(ValueError, match="one radial profile"):
        b.to_profile(components=5)


@pytest.mark.parametrize("kwargs", [
    dict(ell=-1), dict(ell=1.5), dict(ell=True), dict(ell=2, nodes=-1),
    dict(ell=1, nodes=False), dict(ell=0, normalization="particles"),
    dict(ell=3, normalization="ags", total_particles=10.),
    dict(ell=4, normalization="particles", total_particles=np.inf),
    dict(ell=4, normalization="particles", total_particles=0),
    dict(ell=1, normalization="unknown"), dict(ell=1, method="unknown"),
    dict(ell=1, r_max=0), dict(ell=1, points=2), dict(ell=1, tol=np.nan),
])
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        solvers.ell_boson(**kwargs)


def test_free_multiplets_only(excited):
    with pytest.raises(TypeError):
        solvers.ell_boson(2, Lambda=1.)
    with pytest.raises(ValueError, match="self-interaction"):
        solvers.shooting([1.], [0], [[0., 2.]], r_max=10., gamma=2, Lambda=.2)
    with pytest.raises(ValueError):
        solvers.normalize_ell_boson(replace(excited, Lambda=1.))
    with pytest.raises(ValueError):
        solvers.normalize_ell_boson(replace(excited, ell=None))
    with pytest.raises(RuntimeError):
        solvers.ell_boson(3, r_max=.5)

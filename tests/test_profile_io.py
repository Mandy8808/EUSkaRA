"""Tests for the radial-to-evolution bridge and matched bound-state tails."""
from dataclasses import replace

import numpy as np
import pytest

from euskara.backgrounds import RadialProfile, extend, load_profile, sParam, solvers
from euskara.models.models import Models


@pytest.mark.parametrize("step", [.005, .015, .27, 1.])
@pytest.mark.parametrize("B", [0., 2.7])
def test_signed_decay_is_independent_of_sample_spacing(step, B):
    r = np.array([10.-step, 10.])
    k = .6
    f = -3*np.exp(-k*r)*r**(B/(2*k)-1)
    np.testing.assert_allclose(sParam(r, f, B), [-3., k], rtol=2e-11)


@pytest.mark.parametrize("values", [[1., 0.], [1., -1.], [1., 2.]])
def test_bad_local_match(values):
    with pytest.raises(ValueError):
        sParam([1., 1.5], values)


@pytest.mark.parametrize("gamma", [0, 1])
@pytest.mark.parametrize("method", [1, 2])
def test_low_level_extension_uses_reduced_field_and_one_decay_rate(gamma, method):
    E, B = -.36, 1.4
    k = np.sqrt(-E)
    p = (B/(2*k) if method == 2 else 0)-1-gamma
    r = np.linspace(2., 12., 400)
    f = -np.exp(-k*r)*r**p
    x, y, dy, u, du = extend(gamma, r, f, f*(p/r-k), E+B/r, -B/r**2,
                              Ext=40., En=E, Mas=B, met=method, indF=-3, Np=450)
    assert np.all(np.diff(x) > 0)
    np.testing.assert_allclose(y, -np.exp(-k*x)*x**p, rtol=1e-10)
    np.testing.assert_allclose(dy, y*(p/x-k), rtol=1e-10)
    np.testing.assert_allclose(u, E+B/x)
    np.testing.assert_allclose(du, -B/x**2)


@pytest.fixture(scope="module")
def pair():
    seed = solvers.shooting([.145, .23], [0, 1], [[.001, 2.]]*2, r_max=16.)
    return solvers.collocation(seed, nodes=[0, 1], amplitudes=[.145, .23], r_max=60., tol=1e-8)


def test_extension_preserves_interior_and_matches_exterior(pair):
    p = pair.to_profile(units="background", outer_radius=140.)
    inside = p.r <= p.tail["match_radius"]
    n = np.count_nonzero(inside)
    np.testing.assert_array_equal(p.profiles[:, inside], pair.profiles[:, :n])
    np.testing.assert_array_equal(p.derivatives[:, inside], pair.derivatives[:, :n])
    B = pair.total_particles/(4*np.pi)
    outer = p.r >= p.tail["blend_end"]
    x = p.r[outer]
    np.testing.assert_allclose(p.potential[outer], -B/x)
    np.testing.assert_allclose(p.potential_derivative[outer], B/x**2)
    # Check the vacuum ODE independently of the special-function expression.
    interior = outer & (p.r < pair.r[-1])
    y = p.profiles[:, interior]
    dy = p.derivatives[:, interior]
    grid = p.r[interior]
    rhs = -(pair.energies[:, None]+B/grid)*y-2*dy/grid
    np.testing.assert_allclose(np.gradient(dy, grid, axis=1)[:, 1:-1],
                               rhs[:, 1:-1], rtol=3e-5, atol=0.)
    assert np.max(abs(p.particle_numbers-pair.particle_numbers)) < 1e-8
    assert np.all(p.profiles[1, outer] < 0)
    assert len(p.tail["delta_N"]) == 2
    earlier = pair.to_profile(units="background", outer_radius=132.985, match_radius=32.985)
    assert abs(earlier.tail["delta_N"][1]) < 1.e-6
    assert not pair.to_profile().tail


def test_tail_agrees_with_a_larger_numerical_domain(pair):
    wide = solvers.collocation(pair, nodes=[0, 1], amplitudes=pair.central_amplitudes,
                               r_max=90., tol=1e-9, points=6001)
    profile = pair.to_profile(outer_radius=140., units="background")
    # At the old outer zero the amplitude is tiny. Test relative accuracy too.
    i = len(pair.r)-1
    assert profile.r[i] == wide.r[i] == 60.
    np.testing.assert_allclose(profile.profiles[1, i], wide.profiles[1, i], rtol=2e-5, atol=0.)


def test_reject_invalid_joins_and_particle_drift(pair):
    for options in [dict(match_radius=3.), dict(match_radius=60.), dict(tail_points=1),
                    dict(match_radius=15., mass_rtol=1e-6)]:
        with pytest.raises(ValueError):
            pair.to_profile(outer_radius=140., **options)
    with pytest.raises(ValueError, match="bound"):
        replace(pair, energies=np.array([0., -.2])).to_profile(outer_radius=100.)
    with pytest.raises(RuntimeError):
        replace(pair, converged=False).to_profile()


@pytest.mark.parametrize("units", ["evolution", "background"])
def test_profile_roundtrip_and_3d_initialization(pair, tmp_path, units):
    target = tmp_path/"pair.npz"
    p = pair.export_profile(target, units=units, outer_radius=150., components=3, include_background=True)
    with pytest.raises(FileExistsError):
        pair.export_profile(target)
    with np.load(target, allow_pickle=False) as data:
        assert all(data[key].dtype.kind != 'O' for key in data.files)
        assert data["original_masses"].shape == (2,)
    q = load_profile(target)
    assert q.units == "evolution" and q.tail == p.tail
    np.testing.assert_allclose(q.particle_numbers[:2], pair.particle_numbers/(4*np.pi*np.sqrt(2)))
    assert not np.any(q.profiles[2]) and q.betas[2] == 0.
    with pytest.raises(ValueError):
        q.sample(.1, q.r[-1]+1)
    with pytest.raises(IndexError):
        load_profile(target, index=1)
    model = Models(soliton=[dict(profiles=list(q.sample(.002, 10.)), betas=q.betas.tolist(),
                                 positions=[0.]*3, velocities=[0.]*3, phases=[0.], alphas=[1.], dr=[.002])])
    _, (psi, rho) = model.call_model(3, dict(resol=16, gridlength=24., num_threads=1,
                                            lambda_value=q.coupling, Boverlap=False, Plim=10., rmax=20.))
    assert np.isfinite(psi).all() and not np.any(psi[2]) and np.any(psi[1])
    np.testing.assert_allclose(rho, abs(psi)**2, atol=1e-15)


def test_radial_factor_and_checkpoint_conversion(tmp_path):
    a = solvers.shooting([1.], [0], [[.001, 2.]], r_max=10., gamma=1)
    b = solvers.fitting(a)
    for result in (a, b):
        result.save(tmp_path/"checkpoint.npz")
        p = load_profile(tmp_path/"checkpoint.npz")
        np.testing.assert_allclose(p.profiles, result.r*result.profiles/np.sqrt(2*np.pi))
        np.testing.assert_allclose(p.derivatives, (result.profiles+result.r*result.derivatives)/np.sqrt(np.pi))
        np.testing.assert_allclose(p.potential_derivative, result.potential_derivative*np.sqrt(2))
        np.testing.assert_allclose(p.to_units("background").r, result.r)


def test_legacy_archive_requires_trust_and_preserves_radial_factor(tmp_path):
    x = np.arange(6.)
    y = x*np.exp(-x)
    path = tmp_path/"radial.npz"
    np.savez(path, np.array([[-.2, 1., x, y, 0*x, y, 0*x, 1.]], dtype=object))
    with pytest.raises(ValueError, match="trusted"):
        load_profile(path)
    p = load_profile(path, trusted=True)
    np.testing.assert_allclose(p.profiles[0], y/np.sqrt(2*np.pi))
    assert p.coupling == 4*np.pi
    with pytest.raises(IndexError):
        load_profile(path, index=1, trusted=True)


def test_old_multifrequency_uses_common_support_and_keeps_signs(tmp_path):
    rows = []
    for E, r, scale in [(-.4, np.arange(6.), 1.), (-.2, np.arange(9.)/2, -1.),
                         (0., np.arange(6.), 0.)]:
        rows.append([E, r, scale*r, scale+0*r, E+0*r, 0*r])
    np.savez(tmp_path/"old.npz", np.array([rows, rows], dtype=object))
    np.save(tmp_path/"old.npy", np.array(rows, dtype=object))
    for filename, index in [("old.npz", 1), ("old.npy", 0)]:
        p = load_profile(tmp_path/filename, trusted=True, index=index, units="background")
        assert p.r[-1] == 4.
        np.testing.assert_allclose(p.profiles, [p.r, -p.r, 0*p.r])


def test_existing_numeric_profile_needs_no_conversion_or_pickle(tmp_path):
    x = np.arange(5.)
    f = np.array([np.exp(-x), -np.exp(-2*x)])
    path = tmp_path/"fixed.npz"
    np.savez(path, r=x, profiles=f, betas=[-.2, -.3])
    np.testing.assert_array_equal(load_profile(path).profiles, f)
    for bad in (x[::-1], x+1, x*np.nan):
        with pytest.raises(ValueError):
            RadialProfile(bad, f, [-.2, -.3])
    with pytest.raises(ValueError):
        RadialProfile(x, f*1j, [-.2, -.3])
    with pytest.raises(ValueError):
        RadialProfile(x, f, [-.2])

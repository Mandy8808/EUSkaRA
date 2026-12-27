"""Free multiplets in the conventions of arXiv:2310.18405."""
from dataclasses import replace

import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline
from scipy.linalg import eigh_tridiagonal

from euskara import spectral as sp
from euskara.backgrounds import solvers
from euskara.spectral.ell_boson import _angular_weight


@pytest.fixture(scope="module")
def background():
    return solvers.ell_boson(2, normalization="ags")


@pytest.fixture(scope="module")
def even(background):
    return sp.ell_boson_spectrum(background, 2, points=120)


def interpolants(b, radius):
    p = b.to_profile(units="background", outer_radius=radius if radius > b.r[-1] else None)
    return (CubicHermiteSpline(p.r, p.profiles[0], p.derivatives[0]),
            CubicHermiteSpline(p.r, b.energies[0] - p.potential, -p.potential_derivative))


@pytest.mark.parametrize("ell,J", [(0, 3), (3, 0), (1, 1), (2, 4), (7, 3), (140, 171)])
def test_tensor_selection_and_clebsch_gordan(ell, J):
    even = sp.ell_boson_channels(ell, J)
    odd = sp.ell_boson_channels(ell, J, "odd")
    assert len(even) == len(odd) + 1 == min(ell, J) + 1
    assert sorted(even + odd) == list(range(abs(ell-J), ell+J+1))
    assert all((ell+J+L) % 2 == 0 for L in even)
    assert all(_angular_weight(ell, J, L) == 0 for L in odd)
    assert sum(_angular_weight(ell, J, L)**2 for L in even) == pytest.approx(1, abs=1e-12)


@pytest.mark.parametrize("args", [(-1, 2), (1.5, 2), (1, True), (2, -1), (2, 2, "invalid")])
def test_bad_channels(args):
    with pytest.raises(ValueError):
        sp.ell_boson_channels(*args)


def test_invalid_problems(background):
    for b in (None, replace(background, ell=None), replace(background, Lambda=1)):
        with pytest.raises(ValueError, match="free"):
            sp.ell_boson_spectrum(b, 1)
    with pytest.raises(ValueError, match="No odd"):
        sp.ell_boson_spectrum(background, 0, parity="odd")
    for args in (dict(points=True), dict(points=2), dict(points=10.5),
                 dict(r_max=-1), dict(r_max=np.inf)):
        with pytest.raises(ValueError):
            sp.ell_boson_spectrum(background, 2, **args)


def test_equations_signs_and_grouped_columns(background):
    # Apply the two radial equations directly, with analytical angular factors.
    N, R = 28, background.r[-1]
    sigma, u = interpolants(background, R)
    S, _, G, radial, second, r, _ = sp.backgroundOper(([sigma], [u]), [2, N, R], (0, 0), 0)
    result = sp.ell_boson_spectrum(background, 2, points=N, r_max=R)
    assert result.channels == (0, 2, 4)
    assert result.eigenvectors.shape == (6*(N-1),)*2
    a, b = result.eigenvectors.reshape(2, 3, N-1, -1)
    c = np.sqrt([1/5, 2/7, 18/35]) * np.array([1, -1, 1])
    source = 2 * S[0] @ G @ S[0] @ np.einsum("l,lij->ij", c, a)
    for k, L in enumerate(result.channels):
        D = second + np.diag(u(r)) - L*(L+1)*radial
        np.testing.assert_allclose(D @ b[k], -1j*result.eigenvalues*a[k], atol=1e-9)
        np.testing.assert_allclose(D @ a[k]-c[k]*source, -1j*result.eigenvalues*b[k], atol=1e-9)


def test_radial_vector_equivalence_at_ell_one():
    # The free radial vector has exactly the even L=J±1 and odd L=J modes.
    b = solvers.ell_boson(1, normalization="ags")
    J, N, R = 3, 38, b.r[-1]
    sigma, u = interpolants(b, R)
    reference = sp.spectrum(([sigma], [u]), [J, N, R], (0., 0.), 0, "radial")[0]
    both = np.concatenate([sp.ell_boson_spectrum(b, J, parity=p, points=N, r_max=R).eigenvalues
                           for p in ("even", "odd")])
    x, y = sp.match_eigenvalues(reference, both)
    assert len(x) == len(reference) == len(both)
    np.testing.assert_allclose(x, y, atol=1e-8)


def test_even_table_2_and_eigenvectors(background, even):
    report = sp.mode_report(even)
    assert even.r_max == pytest.approx(200)
    assert report.near_zero.sum() == 2
    assert np.all(np.diff(abs(even.eigenvalues)) >= 0)
    assert not report.unreliable.any()
    np.testing.assert_allclose(report[["w_L0", "w_L2", "w_L4"]].sum(axis=1), 1)
    i, = report.index[report.growing]
    mode = sp.extract_mode(even, mode=i)
    assert mode["eigenvalue"] == pytest.approx(0.00644373, abs=1e-7)
    assert min(abs(even.eigenvalues - 0.10237935j)) < 1e-7
    assert mode["parity"] == "even" and mode["ell"] == mode["J"] == 2
    vector = np.concatenate([mode["radii"]*pair[k] for k in (0, 1)
                             for pair in mode["components"].values()])
    np.testing.assert_allclose(vector, even.eigenvectors[:, i], atol=1e-14)
    assert not np.shares_memory(mode["vector"], even.eigenvectors)
    sigma, _ = interpolants(background, even.r_max)
    B = sp.extract_mode(even, mode=0)["components"][2][1]
    r = even.radii
    overlap = abs(np.vdot(r*B, r*sigma(r))) / (np.linalg.norm(r*B)*np.linalg.norm(r*sigma(r)))
    assert overlap > 0.99999


@pytest.mark.parametrize("ell,J,target", [(0, 0, .03412558j), (1, 1, .00086601j),
                                           (3, 3, .00363560+.05313153j)])
def test_published_even_modes(ell, J, target):
    b = solvers.ell_boson(ell, normalization="ags")
    s = sp.ell_boson_spectrum(b, J, points=120)
    for z in (target, -target, target.conjugate(), -target.conjugate()):
        assert min(abs(s.eigenvalues-z)) < 3e-7


def test_odd_independent_radial_hamiltonians(background, even, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("No Poisson inverse in the odd sector")

    monkeypatch.setattr(np.linalg, "inv", forbidden)
    s = sp.ell_boson_spectrum(background, 2, parity="odd", points=110)
    assert s.channels == (1, 3)
    table = sp.mode_report(s)
    assert table.oscillatory.all() and not (table.growing | table.decaying).any()
    assert np.max(abs(s.eigenvalues.real)) < 1e-10
    assert (table.w_L1 + table.w_L3 == 1).all()
    assert (table.w_L1 * table.w_L3 == 0).all()
    with pytest.raises(ValueError, match="parity"):
        sp.compare_mode_reports(table, sp.mode_report(even))
    # Independent second-order Dirichlet discretization for the lowest frequencies.
    _, u = interpolants(background, s.r_max)
    h = s.r_max / 8000
    r = h*np.arange(1, 8000)
    for L in s.channels:
        levels = eigh_tridiagonal(2/h**2 + L*(L+1)/r**2-u(r), np.full(len(r)-1, -1/h**2),
                                  eigvals_only=True, select="i", select_range=(0, 4))
        v = table.loc[table.component == f"L{L}", "eigenvalue"].to_numpy()
        np.testing.assert_allclose(v.imag[v.imag > 0][:3], np.sort(abs(levels))[:3], atol=2e-6)


def test_normalization_and_comparison(background):
    old = sp.ell_boson_spectrum(background, 1, points=100, parity="odd")
    original = sp.mode_report(old)
    assert original.near_zero.sum() == 2
    for b in (solvers.normalize_ell_boson(background, "natural"),
              solvers.normalize_ell_boson(background, "particles", total_particles=13.)):
        scale = b.total_particles / background.total_particles
        new = sp.ell_boson_spectrum(b, 1, points=100, parity="odd")
        np.testing.assert_allclose(new.radii*scale, old.radii)
        x, y = sp.match_eigenvalues(old.eigenvalues, new.eigenvalues/scale**2)
        np.testing.assert_allclose(x, y, atol=1e-8)
        assert sp.mode_report(new).near_zero.sum() == 2
        with pytest.raises(ValueError, match="particle number"):
            sp.compare_mode_reports(original, sp.mode_report(new))
    fine = sp.ell_boson_spectrum(background, 1, points=130, parity="odd")
    change = sp.compare_mode_reports(original, sp.mode_report(fine), n_modes=4)
    assert set(change.status) == {"absolute only", "within tolerance"}


def test_excited_multiplet():
    b = solvers.ell_boson(2, nodes=1, normalization="ags")
    result = sp.ell_boson_spectrum(b, 0, points=100)
    assert result.nodes == 1 and result.channels == (2,)
    assert result.r_max == pytest.approx(400)
    assert result.diagnostics["allclose"].all()


@pytest.mark.parametrize("scale", [1.e-4, 200.])
def test_mode_flags_are_invariant_under_multiplet_scaling(background, even, scale):
    b = solvers.normalize_ell_boson(background, "particles",
                                   total_particles=scale*background.total_particles)
    result = sp.ell_boson_spectrum(b, 2, points=120)
    original, table = sp.mode_report(even), sp.mode_report(result)
    assert table.growing.sum() == 1
    gamma = table.loc[table.growing, "eigenvalue"].iloc[0].real
    assert gamma/scale**2 == pytest.approx(.006443733, abs=1.e-7)
    for key in ("near_zero", "growing", "decaying", "oscillatory", "unreliable"):
        assert table[key].sum() == original[key].sum()
    assert sp.mode_report(result, oscillation_tol=abs(result.eigenvalues).max()*2).oscillatory.sum() == 0


def test_ell_three_convergence_keeps_second_quartet_intact():
    b = solvers.ell_boson(3, normalization="ags")
    a, c = [sp.mode_report(sp.ell_boson_spectrum(b, 3, points=n)) for n in (120, 150)]
    one = sp.compare_mode_reports(a, c, n_modes=1).iloc[0]
    eight = sp.compare_mode_reports(a, c, n_modes=8).iloc[0]
    ten = sp.compare_mode_reports(a, c, n_modes=10).iloc[0]
    assert one.pairs == 4
    assert eight.pairs == ten.pairs == 10
    assert eight.status == "within tolerance"
    assert eight.max_relative == ten.max_relative < 1e-6

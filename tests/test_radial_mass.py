"""Analytic radial-density contracts, integration methods and public imports."""
import numpy as np
import pytest

import euskara
from euskara import observables, tools
from euskara.observables.background_conserv_quant import massVal


def test_all_public_mass_imports_use_one_density_implementation():
    from euskara.tools.tools import massVal as old_path
    assert euskara.massVal is observables.massVal is tools.massVal is old_path is massVal
    r = np.linspace(0, 1, 9)
    # Nonunit density detects accidental squaring (which would give 4/3).
    assert massVal(r, np.full_like(r, 2), fac=1) == pytest.approx(2/3, abs=1e-12)


@pytest.mark.parametrize("gamma", [0, 1])
@pytest.mark.parametrize("method", ["quad", "simpson", "trapz", "trapezoid"])
def test_nonconstant_density_matches_finite_domain_integral(gamma, method):
    r = np.linspace(.2, 1.7, 1001)
    density = 2 + 3*r
    power = 2*(gamma+1)
    primitive = lambda x: 2*x**(power+1)/(power+1) + 3*x**(power+2)/(power+2)
    expected = 4*np.pi*(primitive(r[-1])-primitive(r[0]))
    r_before, density_before = r.copy(), density.copy()
    result = massVal(r, density, gamma=gamma, integrationMetho=method)
    tolerance = 5e-6 if method in ("trapz", "trapezoid") else 1e-10
    assert result == pytest.approx(expected, rel=tolerance)
    np.testing.assert_array_equal(r, r_before)
    np.testing.assert_array_equal(density, density_before)


@pytest.mark.parametrize("gamma", [0, 1])
@pytest.mark.parametrize("method", ["quad", "simpson", "trapezoid"])
def test_independent_components_add_as_densities(gamma, method):
    r = np.linspace(0, 1, 1001)
    # Complex phases do not generate interference between independent components.
    amplitudes = np.stack([np.full_like(r, 2), 1j*r])
    densities = np.abs(amplitudes)**2
    total = massVal(r, densities.sum(axis=0), gamma=gamma, fac=1, integrationMetho=method)
    parts = sum(massVal(r, d, gamma=gamma, fac=1, integrationMetho=method) for d in densities)
    expected = 4/(2*gamma+3) + 1/(2*gamma+5)
    assert total == pytest.approx(parts, rel=1e-12)
    assert total == pytest.approx(expected, rel=3e-6)


def test_quad_interpolates_density_not_amplitude():
    r = np.array([0., .5, 1.])
    # A linear interpolation of density [1, 4, 9] gives these piecewise integrals:
    # integral_0^.5 r²(1+6r) dr + integral_.5^1 r²(-1+10r) dr = 35/16.
    # The exact squared linear amplitude (1+2r)² would instead give 32/15.
    assert massVal(r, (1+2*r)**2, fac=1, kind="linear") == pytest.approx(35/16)


def test_two_point_trapezoid_accepts_lists_and_method_alias():
    assert massVal([0, 1], [2, 2], fac=1, integrationMetho="trapz") == 1
    assert massVal([0, 1], [2, 2], fac=1, integrationMetho="trapezoid") == 1


@pytest.mark.parametrize("method", ["typo", "", None])
def test_unknown_method_is_rejected(method):
    with pytest.raises(ValueError, match="integrationMetho"):
        massVal([0, .5, 1], [2, 2, 2], integrationMetho=method)


@pytest.mark.parametrize("r,density", [
    ([0, 1, 1], [1, 1, 1]),
    ([-1, 0, 1], [1, 1, 1]),
    ([0, np.nan, 1], [1, 1, 1]),
    ([0, .5, 1], [1, -1, 1]),
    ([0, .5, 1], [1, np.inf, 1]),
    ([0, .5, 1], [1, 1]),
    ([0, .5, 1], [1j, 1j, 1j]),
    ([0, .5, 1], [[1, 1, 1]]),
])
def test_invalid_radial_density_inputs_are_rejected(r, density):
    with pytest.raises(ValueError):
        massVal(r, density)

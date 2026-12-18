"""Check the documented bridge against radial equations and physical density."""

import numpy as np
import pytest
from euskara.backgrounds.systems import systemMultifrequency
from euskara.observables import massVal


@pytest.mark.parametrize('components,gamma', [(1, 0), (1, 1), (3, 0)])
@pytest.mark.parametrize('coupling', [-.4, 0., .7])
@pytest.mark.parametrize('scale', [1/np.sqrt(2), 1.3])
def test_background_to_evolution_stationary_and_poisson_coefficients(components, gamma, coupling, scale):
    radius = .7
    amplitudes = np.linspace(.2, .5, components)
    slopes = np.linspace(-.1, -.2, components)
    frequencies = np.linspace(-.8, -.4, components)
    phi_b = -.9
    u = frequencies - phi_b
    du = np.full(components, .12)
    state = np.empty(4*components)
    state[:2*components:2] = amplitudes
    state[1:2*components:2] = slopes
    state[2*components::2] = u
    state[2*components+1::2] = du
    derivatives = systemMultifrequency(radius, state, [components, coupling, gamma])

    # Reconstruct physical radial amplitudes, including the angular barrier.
    s = radius**gamma * amplitudes
    radial_laplacian = (radius**gamma * derivatives[1:2*components:2]
                        + 2*(gamma+1)*radius**(gamma-1)*slopes)
    density_b = np.sum(s**2)
    b = 1/np.sqrt(8*np.pi*scale**4)
    d = 1/(2*scale**2)
    lambda_e = 8*np.pi*scale**2*coupling
    wave = b*s
    density_e = b*b*density_b
    h_wave = (-b*radial_laplacian/(2*scale**2)
              + (d*phi_b + lambda_e*density_e/2)*wave)
    np.testing.assert_allclose(h_wave, d*frequencies*wave, rtol=1e-12, atol=1e-14)

    # The transformed gravitational Laplacian must have source 4*pi*rho_E.
    laplacian_phi_b = -(derivatives[2*components+1::2] + 2*du/radius)
    np.testing.assert_allclose(d/scale**2*laplacian_phi_b,
                               np.full(components, 4*np.pi*density_e), rtol=1e-12)


@pytest.mark.parametrize('gamma', [0, 1])
def test_notebook_mass_conversion_includes_reconstruction_and_volume(gamma):
    radius_b = np.linspace(0., 2., 65)
    reduced = np.exp(-radius_b**2)
    mass_b = massVal(radius_b, reduced**2, gamma=gamma, integrationMetho='simpson')
    radius_e = radius_b/np.sqrt(2)
    wave_e = radius_b**gamma*reduced/np.sqrt(2*np.pi)
    mass_e = massVal(radius_e, wave_e**2, gamma=0, integrationMetho='simpson')
    np.testing.assert_allclose(mass_e, mass_b/(2*np.pi*np.sqrt(2)**3), rtol=1e-12)

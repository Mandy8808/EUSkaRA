"""Independent analytic checks of both dissipative profiles and their losses."""
import numpy as np
import pytest
from euskera.evolution.config import EvolutionConfig
from euskera.evolution.absorber import (build_absorber, apply_absorber,
    wavedm_tanh_rate, polynomial_rate, component_masses)
from euskera.core.grids import RealGrid


@pytest.mark.parametrize('kwargs', [
    {'absorber_enabled': True}, {'absorber_strength': -1},
    {'absorber_strength': float('nan')}, {'absorber_width': True},
    {'absorber_width': 5}, {'absorber_scheme': 'other'},
    {'absorber_profile': 'other'}, {'absorber_enabled': 1},
])
def test_configuration_rejects_invalid_absorption(kwargs):
    with pytest.raises((ValueError, TypeError)):
        EvolutionConfig(**kwargs)


def test_profiles_match_formula_and_symmetries():
    (x,y,z), _ = RealGrid(10, 16)
    w = 1.3
    expected = 0.7 * sum(2-np.tanh((a+5)/w)+np.tanh((a-5)/w) for a in (x,y,z))
    rate = wavedm_tanh_rate(x,y,z,10,w,.7)
    np.testing.assert_allclose(rate, expected, atol=1e-15)
    poly = polynomial_rate(x,y,z,10,w,.7)
    for field in (rate, poly):
        assert np.all(field >= 0)
        for axis in range(3):
            np.testing.assert_allclose(field, np.flip(field, axis), atol=1e-15)
    assert np.all(poly[(abs(x)<3.7)&(abs(y)<3.7)&(abs(z)<3.7)] == 0)
    assert np.all(rate > 0)


@pytest.mark.parametrize('profile', ['wavedm_tanh', 'polynomial'])
@pytest.mark.parametrize('scheme', ['symmetric', 'post_step'])
def test_exact_damping_and_component_balance(profile, scheme):
    (x,y,z), _ = RealGrid(10, 32)
    cfg=EvolutionConfig(gridlength=10,resol=32,absorber_enabled=True,
        absorber_width=3,absorber_strength=.7,absorber_profile=profile,absorber_scheme=scheme)
    a=build_absorber(x,y,z,cfg,.02)
    psi=np.ones((3,32,32,32),complex);psi[1]*=(1+2j);psi[2]=0
    initial=psi.copy();m0=component_masses(psi,1)
    removed=np.zeros(3)
    for _ in range(7):
        removed+=apply_absorber(psi,a.factor,a.loss_weight,1)
    tau=.01 if scheme=='symmetric' else .02
    np.testing.assert_allclose(psi, initial*np.exp(-7*tau*a.rate),atol=1e-14)
    np.testing.assert_allclose(component_masses(psi,1)+removed,m0,rtol=1e-14)
    assert removed[2]==0


def test_disabled_allocates_nothing():
    assert build_absorber(None,None,None,EvolutionConfig(),.1) is None

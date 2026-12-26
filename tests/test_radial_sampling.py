"""Contracts between uniform radial tables, the initializers and saved runs."""

import numpy as np
import pytest

import euskara as eu
from euskara.backgrounds import RadialProfile
from euskara.models import Models, initsoliton_kernel
from euskara.models.validation import validate_model_evolution


def contribution(name, table, dr=.5, alpha=1.):
    extra = {}
    if name == 'ell_boson':
        extra['ell'] = [0]
    if name == 'proca':
        extra['polarization'] = ['linear_x']
    count = 3 if name == 'proca' else 1
    return dict(profiles=[table]*count, dr=[dr], betas=[0.]*count, phases=[0.],
                positions=[0.]*3, velocities=[0.]*3, alphas=[alpha], **extra)


@pytest.mark.parametrize('name', ['soliton', 'ell_boson', 'proca'])
@pytest.mark.parametrize('method', ['linear', 'left'])
def test_scaled_signed_field_and_exact_last_sample(name, method):
    # The grid includes the centre and the end of the scaled radial table.
    # A sign change between samples must interpolate through zero.
    a = contribution(name, [1., -1., -2.], alpha=4.)
    cfg = eu.EvolutionConfig(gridlength=1.625, resol=13, Plim=1., radial_interpolation=method)
    grid, (psi, rho) = Models(**{name: [a]}).call_model(len(a['profiles']), cfg.to_dict())
    r = 2 * grid[-1]
    expected = (np.interp(r, [0., .5, 1.], [1., -1., -2.], right=0.)
                if method == 'linear' else np.select([r < .5, r < 1., r == 1.], [1., -1., -2.]))
    np.testing.assert_allclose(psi[0], 4*expected, atol=1e-14)
    np.testing.assert_allclose(rho.sum(axis=0), (4*expected)**2, atol=1e-13)
    assert psi[0, 10, 6, 6].real == pytest.approx(-8.)


@pytest.mark.parametrize('name', ['soliton', 'ell_boson', 'proca'])
@pytest.mark.parametrize('method', ['linear', 'left'])
def test_short_table_fails_before_grid_or_output(name, method, tmp_path, monkeypatch):
    good = contribution(name, np.ones(9))
    bad = contribution(name, np.ones(9))
    bad['profiles'][-1] = [1., .75, .5]
    idx = len(bad['profiles'])-1
    model = {name: [good, bad]}
    cfg = eu.EvolutionConfig(resol=8, Plim=4., radial_interpolation=method)
    path = tmp_path/'unused'
    monkeypatch.setattr('euskara.core.grids.RealGrid', lambda **kw: pytest.fail('allocated grid'))
    msg = rf'{name}\[1\]\.profiles\[{idx}\].*r=1 .*Plim=4'
    with pytest.raises(ValueError, match=msg):
        eu.evolve(model, field_components=idx+1, evolution_config=cfg, output_config={'address': str(path)})
    with pytest.raises(ValueError, match=msg):
        Models(**model).call_model(idx+1, cfg.to_dict())
    assert not path.exists()


@pytest.mark.parametrize('name', ['soliton', 'ell_boson', 'proca'])
@pytest.mark.parametrize('method', ['linear', 'left'])
def test_zero_ends_at_last_sample_for_each_component(name, method):
    a = contribution(name, [1., .5, .25])
    cfg = eu.EvolutionConfig(gridlength=3.5, resol=7, Plim=1.5,
                             radial_interpolation=method, radial_extrapolation='zero')
    grid, (psi, _) = Models(**{name:[a]}).call_model(len(a['profiles']), cfg.to_dict())
    np.testing.assert_allclose(psi[0][grid[-1] == 1.], .25)
    assert np.count_nonzero(psi[0][grid[-1] > 1.]) == 0


def test_direct_kernel_guard_and_roundoff():
    x = np.array([0., .15, .3, .31])
    grid = (x[:,None,None], np.zeros((1,1,1)), np.zeros((1,1,1)))
    out = np.zeros((4,1,1), dtype=complex)
    args = (out, *grid, np.zeros(3), np.array([0., 1., 2., 3.]))
    initsoliton_kernel(*args, Plim=.1+.2, delta_x=.1)
    np.testing.assert_allclose(out[:,0,0], [0., 1.5, 3., 0.])
    with pytest.raises(ValueError, match='Plim'):
        initsoliton_kernel(*args, Plim=.30001, delta_x=.1)


@pytest.mark.parametrize('key,bad', [('radial_interpolation','nearest'), ('radial_extrapolation','hold')])
def test_config_rejects_unknown_policies(key, bad):
    with pytest.raises(ValueError, match=key):
        eu.EvolutionConfig(**{key: bad})


def test_uniform_resampling_brackets_cutoff_without_extrapolation():
    p = RadialProfile([0., .1, .3], [[0., -.2, -.6]], [-1.])
    for end in [.25, .3, .1+.2]:
        np.testing.assert_allclose(p.sample(.1, end)[0], [0., -.2, -.4, -.6])
    with pytest.raises(ValueError, match='support'):
        p.sample(.2, .3)
    # The production spacing previously lost a full bin to floating point floor.
    p = RadialProfile([0., .5, 1.], [[1., .5, 0.]], [-1.])
    assert p.sample(1e-5, 1.).shape == (1, 100001)
    validate_model_evolution({'soliton': [contribution('soliton', [1., .6, .3, .1], .1)]},
                             eu.EvolutionConfig(Plim=np.nextafter(.1+.2, np.inf)).to_dict())


@pytest.mark.parametrize('legacy', [False, True])
def test_evolution_saves_sampling_policy_and_actual_initial_field(tmp_path, legacy):
    options = dict(resol=8, gridlength=4., Plim=1.75, tmax=.02)
    if legacy:
        options.update(radial_interpolation='left', radial_extrapolation='zero')
    table = [1., .75, .5] if legacy else [1., .75, .5, .25, 0.]
    arg = 'simulation_parameters_update' if legacy else 'evolution_config'
    eu.evolve({'soliton':[contribution('soliton', table)]}, **{arg: options},
              output_config=dict(address=str(tmp_path), save_number=1,
                                 rules=[eu.SaveRule('volume', ['psi'])]))
    meta = eu.read_run_parameters(tmp_path)
    assert meta['radial_interpolation'] == ('left' if legacy else 'linear')
    assert meta['radial_extrapolation'] == ('zero' if legacy else 'error')
    psi = eu.read_output(tmp_path, 'volume_psi')['data'][0, 0]
    _, r = eu.RealGrid(4., 8)
    expected = (np.select([r < .5, r < 1., r == 1.], [1., .75, .5])
                if legacy else np.where(r <= 1.75, 1.-.5*r, 0.))
    np.testing.assert_allclose(psi, expected, atol=1e-14)


def test_gaussian_quadrature_improves_on_the_same_cartesian_grid():
    r = np.linspace(0., 4., 41)
    model = Models(soliton=[contribution('soliton', np.exp(-r*r/2), .1)])
    errors = {}
    for mode in ('linear', 'left'):
        cfg = eu.EvolutionConfig(gridlength=12., resol=32, Plim=4., radial_interpolation=mode)
        grid, (_, rho) = model.call_model(1, cfg.to_dict())
        ref = np.where(grid[-1] <= 4., np.exp(-grid[-1]**2), 0.)
        errors[mode] = abs(rho.sum()/ref.sum()-1.)
    assert errors['linear'] < .001 < .08 < errors['left']

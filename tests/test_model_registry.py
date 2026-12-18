"""Model contracts, composition and extension through one definition."""

from copy import deepcopy
import json
import numpy as np
import pytest

import euskara as eu
from euskara.core import RealGrid
from euskara.models import Models, ModelDefinition, MODEL_DEFINITIONS, dict_type
from euskara.models.models import MODEL_REGISTRY
from euskara.models.validation import validate_models, validate_model_evolution


def _built_in_configuration(name):
    profile = np.exp(-np.linspace(0, 8, 81)**2)
    base = dict(positions=[0., 0., 0.], velocities=[0., 0., 0.], phases=[0.],
                alphas=[1.], dr=[.1])
    if name == 'gaussian_function':
        return 1, dict(positions_gaussiana=[0., 0., 0.], sigma=[1., 1., 1.], amplitude=1.)
    if name == 'soliton':
        return 1, dict(base, profiles=[profile], betas=[1.])
    if name == 'ell_boson':
        return 3, dict(base, profiles=[profile]*3, betas=[1.]*3, ell=[1])
    return 3, dict(base, profiles=[profile]*3, betas=[1.]*3, polarization=['radial'])


@pytest.mark.parametrize('name', ['soliton', 'gaussian_function', 'ell_boson', 'proca'])
def test_existing_model_configuration_and_constructor_contract(name):
    components, config = _built_in_configuration(name)
    original = deepcopy(config)
    validate_models({name: [config]}, components)
    handler = Models(**{name: [config]})
    assert isinstance(handler.model[name], MODEL_REGISTRY[name])
    schema = dict_type(name)
    assert isinstance(schema, dict)
    assert set(schema) == set(config)
    schema.clear()  # The legacy return must not mutate the shared schema.
    assert dict_type(name)
    for key in original:
        np.testing.assert_array_equal(config[key], original[key])


@pytest.mark.parametrize('name,key,value,match', [
    ('gaussian_function', 'sigma', [1., 0., 1.], 'sigma'),
    ('gaussian_function', 'amplitude', float('nan'), 'amplitude'),
    ('soliton', 'profiles', [[1., float('nan')]], 'profiles'),
    ('soliton', 'betas', [1., 2.], 'betas'),
    ('soliton', 'dr', [-.1], 'dr'),
    ('ell_boson', 'ell', [1.5], 'ell'),
    ('ell_boson', 'ell', [2], 'ell'),
    ('proca', 'polarization', ['unknown'], 'polarization'),
])
def test_model_specific_rejections_before_output(tmp_path, name, key, value, match):
    components, config = _built_in_configuration(name)
    config[key] = value
    address = tmp_path / 'absent'
    with pytest.raises(ValueError, match=match):
        eu.evolve({name: [config]}, field_components=components,
                  output_config=eu.OutputConfig(address=str(address)))
    assert not address.exists()


@pytest.mark.parametrize('name', ['soliton', 'ell_boson', 'proca'])
def test_radial_run_restriction_survives_registry_change(name):
    with pytest.raises(ValueError, match='Plim must be less than rmax'):
        validate_model_evolution({name: []}, dict(Boverlap=True, Plim=2., rmax=1.))


class _UniformModel:
    """Test-only analytic contribution with a schema unlike radial profiles."""

    def __init__(self, parameters):
        self.levels = parameters['level']

    def apply(self, field_components, parameters_simulation, grid_data=None, psi=None):
        if psi is None:
            coords, radius = RealGrid(parameters_simulation['gridlength'],
                                      parameters_simulation['resol'])
            grid_data = [*coords, radius]
            psi = np.zeros((field_components,) + radius.shape, dtype=complex)
        psi += 1j * sum(self.levels)
        return grid_data, psi, np.abs(psi)**2


@pytest.fixture
def uniform_definition(monkeypatch):
    calls = []

    def validate(config, components, prefix):
        calls.append(('configuration', components))
        if components != 1 or not np.isfinite(config['level']) or config['level'] <= 0:
            raise ValueError(f'{prefix}.level requires one component and a positive level')

    def validate_evolution(settings):
        calls.append(('evolution', settings['resol']))
        if settings['cmass']:
            raise ValueError('uniform test model requires cmass=0')

    monkeypatch.setitem(MODEL_DEFINITIONS, 'uniform_test', ModelDefinition(
        _UniformModel, {'level': (int, float)}, validate,
        required_parameters=('level',), validate_evolution=validate_evolution,
    ))
    return calls


@pytest.mark.parametrize('uniform_first', [False, True])
def test_new_definition_composes_without_consumer_name_lists(uniform_definition, uniform_first):
    _, gaussian = _built_in_configuration('gaussian_function')
    uniform = ('uniform_test', [{'level': 1.}, {'level': 2.}])
    gaussian = ('gaussian_function', [gaussian])
    models = dict([uniform, gaussian] if uniform_first else [gaussian, uniform])
    settings = eu.EvolutionConfig(resol=4, gridlength=4., tmax=.01).to_dict()
    validate_models(models, 1)
    handler = Models(**models)
    grid, (psi, density) = handler.call_model(1, settings)
    expected = np.exp(-sum(coord**2 for coord in grid[:3])/2) + 3j
    np.testing.assert_allclose(psi[0], expected)
    np.testing.assert_allclose(density[0], abs(expected)**2)
    assert handler.name == list(models)


def test_new_definition_runs_and_preserves_uniform_field(tmp_path, uniform_definition):
    # Plim >= rmax must not accidentally impose radial constraints on this
    # analytic model merely because its name differs from gaussian_function.
    eu.evolve({'uniform_test': [{'level': 2.}]},
              evolution_config=eu.EvolutionConfig(resol=4, gridlength=4., tmax=.01,
                                                   Plim=2., rmax=1.),
              output_config=eu.OutputConfig(address=str(tmp_path), save_number=1,
                  rules=[eu.SaveRule('volume', ['psi', 'rho'], selection=eu.Final())]),
              diagnostics_config=eu.DiagnosticsConfig(Numb_Part=False, Energ=False))
    wave = eu.read_output(str(tmp_path), 'volume_psi')
    density = eu.read_output(str(tmp_path), 'volume_rho')
    # Uniform periodic density has zero-mode potential fixed to zero, so this
    # mode has no kinetic/potential phase with lambda_value=cmass=0.
    np.testing.assert_allclose(wave['data'], 2j, atol=1e-12)
    np.testing.assert_allclose(density['data'], 4., atol=1e-12)
    assert ('configuration', 1) in uniform_definition
    assert ('evolution', 4) in uniform_definition
    metadata = json.loads((tmp_path/'run_metadata.json').read_text())
    assert metadata['models']['uniform_test'] == [{'level': 2.}]


@pytest.mark.parametrize('level,components,cmass', [(-1., 1, 0.), (1., 2, 0.), (1., 1, 1.)])
def test_new_definition_checks_fail_before_writers(tmp_path, uniform_definition, level, components, cmass):
    address = tmp_path/'absent'
    with pytest.raises(ValueError, match='level|cmass'):
        eu.evolve({'uniform_test': [{'level': level}]}, field_components=components,
                  evolution_config={'cmass': cmass},
                  output_config=eu.OutputConfig(address=str(address)))
    assert not address.exists()


def test_definition_required_keys_and_parameter_types(uniform_definition):
    with pytest.raises(ValueError, match='missing'):
        Models(uniform_test=[{}])
    with pytest.raises(TypeError, match='level'):
        Models(uniform_test=[{'level': 'wrong type'}])


def test_unknown_model_is_rejected_explicitly(tmp_path):
    with pytest.raises(ValueError, match='Unknown model'):
        eu.evolve({'unknown': [{}]}, output_config=eu.OutputConfig(address=str(tmp_path/'absent')))
    assert not (tmp_path/'absent').exists()


def test_legacy_constructor_override_for_known_model(monkeypatch):
    from euskara.models.gaussiana_model import Gaussiana_Model

    class CustomGaussian(Gaussiana_Model):
        pass

    monkeypatch.setitem(MODEL_REGISTRY, 'gaussian_function', CustomGaussian)
    _, config = _built_in_configuration('gaussian_function')
    model = Models(gaussian_function=[config])
    assert isinstance(model.model['gaussian_function'], CustomGaussian)
    grid, (psi, _) = model.call_model(1, {'resol': 4, 'gridlength': 4., 'num_threads': 1})
    expected = np.exp(-sum(coord**2 for coord in grid[:3])/2)
    np.testing.assert_allclose(psi[0], expected)

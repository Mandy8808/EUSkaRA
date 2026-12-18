"""Fail before output, and persist trustworthy run coordinates and inputs."""
import json
import h5py
import numpy as np
import pytest
import euskara
from euskara.io import OutputConfig
from euskara.io.provenance import write_run_metadata

MODEL={'gaussian_function':[{'positions_gaussiana':[0.,0.,0.],'sigma':[1.,1.,1.],'amplitude':1.}]}

@pytest.mark.parametrize('typed',[False,True])
@pytest.mark.parametrize('values',[{'gridlength':float('nan')},{'t0':1.},{'methodEnerg':3},{'resol':0},{'cmass':float('inf')}])
def test_invalid_numerics_do_not_create_output(tmp_path,typed,values):
    target=tmp_path/'absent'
    kwargs={'evolution_config' if typed else 'simulation_parameters_update':values}
    with pytest.raises((ValueError,TypeError)):
        euskara.evolve(MODEL,salva_data_update={'address':str(target)},**kwargs)
    assert not target.exists()

@pytest.mark.parametrize('output',[{'format':'csv'},{'data_save':{'save_typo':True}},
    {'cleanup_policy':'invalid'}, {'consolidation_batch_size':0}])
def test_invalid_output_has_no_files(tmp_path,output):
    target=tmp_path/'absent'
    with pytest.raises(ValueError):
        euskara.evolve(MODEL,salva_data_update={'address':str(target),**output})
    assert not target.exists()

@pytest.mark.parametrize('sigma',[[1.,0.,1.],[1.,-1.,1.],[1.,float('nan'),1.]])
def test_invalid_model_before_output(tmp_path,sigma):
    target=tmp_path/'absent';model={'gaussian_function':[{**MODEL['gaussian_function'][0],'sigma':sigma}]}
    with pytest.raises(ValueError,match='sigma'):
        euskara.evolve(model,salva_data_update={'address':str(target)})
    assert not target.exists()

@pytest.mark.parametrize('fmt',['npz','hdf5'])
@pytest.mark.parametrize('policy',['after_success','incremental'])
@pytest.mark.parametrize('typed',[True,False])
def test_saved_physical_times_and_metadata(tmp_path,fmt,policy,typed, expect_cleanup_warnings):
    output = OutputConfig(address=str(tmp_path), format=fmt, save_number=2,
                          cleanup_policy=policy, consolidation_batch_size=1)
    kwargs = {'output_config': output} if typed else {'salva_data_update': output.to_dict()}
    # Grid, three line streams and diagnostics each consolidate once.
    with expect_cleanup_warnings(policy, count=5):
        euskara.evolve(MODEL,evolution_config={'resol':4,'gridlength':4.,'tmax':.2}, **kwargs)
    path=tmp_path/f'end_save_line_rho.{fmt}'
    archive=np.load(path) if fmt=='npz' else h5py.File(path)
    with archive as data:
        np.testing.assert_allclose(data['time'][()], [0.,.1,.2])
        np.testing.assert_array_equal(data['snapshot_index'][()], [0,1,2])
        np.testing.assert_array_equal(data['t'][()], [0,1,2])
    metadata=json.loads((tmp_path/'run_metadata.json').read_text())
    assert metadata['run_id'] and metadata['python']
    assert metadata['fft_backend'] in ('numpy','pyfftw')
    assert metadata['steps']*metadata['timestep']==pytest.approx(.2)
    assert metadata['evolution']['resol']==4


def test_profile_hashes_and_optional_copies(tmp_path):
    model={'soliton':[{'profiles':[np.array([1.,.5,0.])],'alphas':[2.]}]}
    for copy in [False,True]:
        write_run_metadata(str(tmp_path),model,{'lambda_value':1.},
                           {'copy_profiles':copy},{},1,'numpy',.1,2)
        metadata=json.loads((tmp_path/'run_metadata.json').read_text())
        profile=metadata['models']['soliton'][0]['profiles'][0]
        assert len(profile['sha256'])==64
        assert metadata['models']['soliton'][0]['alphas']==[1.]
        if copy:
            with np.load(tmp_path/'input_profiles.npz') as saved:
                np.testing.assert_array_equal(saved[profile['copy_key']],model['soliton'][0]['profiles'][0])
        else:
            assert not (tmp_path/'input_profiles.npz').exists()


@pytest.mark.parametrize('new_config,expected_lambda', [
    ({}, .3),
    ({'step_factor': .5}, .3),
    ({'lambda_value': .7}, .7),
    (euskara.EvolutionConfig(resol=4, gridlength=4., tmax=.02), 0.),
])
def test_evolution_config_merge_is_saved(tmp_path, new_config, expected_lambda):
    legacy = {'resol': 4, 'gridlength': 4., 'tmax': .02, 'lambda_value': .3}
    original = dict(new_config) if isinstance(new_config, dict) else new_config.to_dict()
    euskara.evolve(
        MODEL, simulation_parameters_update=legacy, evolution_config=new_config,
        output_config=OutputConfig(address=str(tmp_path), save_number=1),
        diagnostics_config={'Numb_Part': False, 'Energ': False},
    )
    settings = json.loads((tmp_path/'run_metadata.json').read_text())['evolution']
    assert settings['resol'] == 4
    assert settings['gridlength'] == 4.
    assert settings['tmax'] == .02
    assert settings['lambda_value'] == expected_lambda
    assert settings['step_factor'] == original.get('step_factor', 1.)
    assert settings['num_threads'] == 1
    assert legacy == {'resol': 4, 'gridlength': 4., 'tmax': .02, 'lambda_value': .3}
    assert (new_config if isinstance(new_config, dict) else new_config.to_dict()) == original


@pytest.mark.parametrize('new_config,error', [
    ({'unknown_option': 1}, ValueError),
    ({'resol': 0}, ValueError),
    ('invalid', TypeError),
])
def test_invalid_merged_evolution_config_has_no_output(tmp_path, new_config, error):
    target = tmp_path/'absent'
    with pytest.raises(error):
        euskara.evolve(
            MODEL, simulation_parameters_update={'resol': 4},
            evolution_config=new_config, salva_data_update={'address': str(target)},
        )
    assert not target.exists()


@pytest.mark.parametrize('new_values', [
    {}, {'save_number': 2}, {'format': 'hdf5'},
    {'data_save': {'save_phi': True}},
    {'rules': [euskara.SaveRule('volume', ['rho'])]},
])
def test_partial_output_config_preserves_legacy_options(tmp_path, new_values):
    from copy import deepcopy
    legacy = {'address': str(tmp_path), 'save_number': 1,
              'data_save': {'save_rho': True}}
    before = deepcopy(new_values)
    euskara.evolve(
        MODEL, evolution_config={'resol': 4, 'gridlength': 4., 'tmax': .02},
        salva_data_update=legacy, output_config=new_values,
        diagnostics_config={'Numb_Part': False, 'Energ': False},
    )
    output = json.loads((tmp_path/'run_metadata.json').read_text())['output']
    assert output['address'] == str(tmp_path)
    assert output['save_number'] == new_values.get('save_number', 1)
    assert output['format'] == new_values.get('format', 'npz')
    assert output['data_save'] == new_values.get('data_save', {'save_rho': True})
    if 'rules' in new_values:
        assert len(euskara.read_output(tmp_path, 'volume_rho')['time']) == 2
    else:
        variable = 'phi' if 'data_save' in new_values else 'rho'
        assert (tmp_path/f'end_save_{variable}.{output["format"]}').exists()
        assert not list(tmp_path.glob('end_save_line_*'))
    assert new_values == before
    assert legacy['data_save'] == {'save_rho': True}


def test_output_config_instance_overrides_legacy_settings(tmp_path):
    target = tmp_path/'new'
    config = OutputConfig(address=str(target), save_number=1)
    euskara.evolve(
        MODEL, evolution_config={'resol': 4, 'gridlength': 4., 'tmax': .02},
        salva_data_update={'address': str(tmp_path/'old'), 'save_number': 2,
                          'format': 'hdf5', 'data_save': {'save_rho': True}},
        output_config=config,
    )
    output = json.loads((target/'run_metadata.json').read_text())['output']
    assert output == config.to_dict()
    assert not (tmp_path/'old').exists()


@pytest.mark.parametrize('values,error', [
    ({'unknown_option': True}, ValueError),
    ({'data_save': {'save_typo': True}}, ValueError),
    ({'save_number': 0}, ValueError),
    ('invalid', TypeError),
])
def test_invalid_merged_output_has_no_files(tmp_path, values, error):
    target = tmp_path/'absent'
    with pytest.raises(error):
        euskara.evolve(MODEL, salva_data_update={'address': str(target)},
                       output_config=values)
    assert not target.exists()


@pytest.mark.parametrize('new_config,expected', [
    ({}, {'Numb_Part': False, 'Energ': False, 'Pi': False}),
    ({'Pi': True}, {'Numb_Part': False, 'Energ': False, 'Pi': True}),
    ({'Energ': True}, {'Numb_Part': False, 'Energ': True, 'Pi': False}),
    (euskara.DiagnosticsConfig(), {'Numb_Part': True, 'Energ': True, 'Pi': False}),
])
def test_diagnostics_merge_is_saved(tmp_path, new_config, expected):
    legacy = {'Numb_Part': False, 'Energ': False}
    original = dict(new_config) if isinstance(new_config, dict) else new_config.to_dict()
    euskara.evolve(
        MODEL, evolution_config={'resol': 4, 'gridlength': 4., 'tmax': .02},
        output_config=OutputConfig(address=str(tmp_path), save_number=1),
        comp_conserv_update=legacy, diagnostics_config=new_config,
    )
    diagnostics = json.loads((tmp_path/'run_metadata.json').read_text())['diagnostics']
    assert diagnostics == {**expected, 'Ji': False, 'Frequency': False}
    assert legacy == {'Numb_Part': False, 'Energ': False}
    assert (new_config if isinstance(new_config, dict) else new_config.to_dict()) == original


@pytest.mark.parametrize('values,error', [
    ({'unknown_option': True}, ValueError),
    ({'Energ': 1}, TypeError),
    ({'Ji': True}, ValueError),
    ('invalid', TypeError),
])
def test_invalid_merged_diagnostics_has_no_files(tmp_path, values, error):
    target = tmp_path/'absent'
    with pytest.raises(error):
        euskara.evolve(MODEL, output_config={'address': str(target)},
                       comp_conserv_update={'Energ': False}, diagnostics_config=values)
    assert not target.exists()


@pytest.mark.parametrize('duration,save_number,steps,every', [
    (3., 5, 10, 2),  # Already divisible by the requested save count.
    (2., 5, 10, 2),  # Round up to the next save interval.
    (.01, 5, 5, 1),  # More requested samples than the minimum step count.
])
def test_time_plan_reaches_duration_on_save_boundary(duration, save_number, steps, every):
    from euskara.evolution.preparation import prepare_time_plan
    plan = prepare_time_plan(
        {'tmax': duration, 'gridlength': 1., 'resol': 1, 'step_factor': 1.},
        {'save_number': save_number},
    )
    assert plan.num_steps == steps
    assert plan.save_every == every
    assert plan.dt * plan.num_steps == pytest.approx(duration)
    assert plan.num_steps == plan.save_every * save_number


@pytest.mark.parametrize('enabled', [False, True])
def test_absorption_preparation_does_not_open_history(tmp_path, enabled):
    from euskara.models.models import Models
    from euskara.evolution.preparation import (
        prepare_initial_conditions, prepare_absorption, TimePlan,
    )
    settings = euskara.EvolutionConfig(
        resol=4, gridlength=4., absorber_enabled=enabled,
        absorber_width=1., absorber_strength=.5, absorber_min_width_cells=None,
    ).to_dict()
    initial = prepare_initial_conditions(Models(**MODEL), 1, settings)
    target = tmp_path/'absent'
    prepared = prepare_absorption(initial, settings, {'address': str(target)},
                                  TimePlan(dt=.01, num_steps=2, save_every=1))
    assert not target.exists()
    if enabled:
        np.testing.assert_allclose(prepared.initial_masses,
                                   np.sum(abs(initial.psi)**2, axis=(1, 2, 3)))
        assert prepared.absorber.dt == .01
        assert prepared.history_context.file is None
        target.mkdir()
        with prepared.history_context as history:
            assert history.file is not None and not history.file.closed
        assert history.file.closed
        assert (target/'absorption_history.csv').exists()
    else:
        assert prepared.absorber is None
        assert prepared.initial_masses is None
        with prepared.history_context as history:
            assert history is None
        assert not target.exists()


@pytest.mark.parametrize('rules', [None, [euskara.SaveRule('volume', ['rho'])]])
def test_output_preparation_does_not_create_files(tmp_path, rules):
    from euskara.evolution.preparation import resolve_configuration, prepare_output
    target = tmp_path/'absent'
    config = resolve_configuration(output_config={'address': str(target), 'rules': rules})
    prepared = prepare_output(config)
    assert (prepared.schedule is None) == (rules is None)
    assert not target.exists()


def test_output_preparation_rejects_disabled_diagnostic_before_files(tmp_path):
    from euskara.evolution.preparation import resolve_configuration, prepare_output
    target = tmp_path/'absent'
    config = resolve_configuration(
        output_config={'address': str(target),
                       'rules': [euskara.SaveRule('diagnostics', ['Energ'])]},
        diagnostics_config={'Energ': False},
    )
    with pytest.raises(ValueError, match='must also be enabled'):
        prepare_output(config)
    assert not target.exists()


@pytest.mark.parametrize('absorbing', [False, True])
def test_evolution_reports_completed_steps_without_verbose_info(tmp_path, capsys, absorbing):
    euskara.evolve(
        MODEL,
        evolution_config={'resol': 4, 'gridlength': 4., 'tmax': .02,
                          'absorber_enabled': absorbing, 'absorber_width': 1.,
                          'absorber_strength': .2, 'absorber_min_width_cells': None},
        output_config={'address': str(tmp_path), 'save_number': 2,
                       'data_save': {'save_rho': True}},
        diagnostics_config={'Numb_Part': False, 'Energ': False}, info=False,
    )
    lines = [line for line in capsys.readouterr().out.splitlines()
             if line.startswith('Progress:')]
    assert len(lines) == 2
    assert lines[0].endswith('50%')
    assert lines[1].endswith('100%')

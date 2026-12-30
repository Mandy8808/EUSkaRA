"""Production-only momentum workflows and independent convergence controls."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'notebooks/momentum_study'
spec=importlib.util.spec_from_file_location('momentum_study_test',FOLDER/'_momentum.py')
study=importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_existing_pi_analytic_validation():
    result=study.validate_diagnostic()
    assert len(result)==3
    assert result.error.max()<2e-7


def test_spatial_refinement_preserves_actual_production_timestep(tmp_path):
    plans=[]
    for n in [32,48,64,96]:
        evo,output,diag,plan=study.configurations(dict(study.DEFAULTS,resolution=n),tmp_path/str(n))
        assert evo.potential_boundary=='periodic'
        assert not evo.absorber_enabled
        assert diag['Pi']
        assert output.format=='hdf5'
        plans.append(plan)
    assert len({p.dt for p in plans})==1
    assert len({p.num_steps for p in plans})==1
    assert plans[0].dt==study.DEFAULTS['dt']


def test_temporal_refinement_fixes_mesh_and_changes_actual_dt(tmp_path):
    for dt in [.125,.0625,.03125]:
        evo,_,_,plan=study.configurations(dict(study.DEFAULTS,resolution=96,dt=dt),tmp_path/str(dt))
        assert evo.resol==96
        assert evo.gridlength==study.DEFAULTS['length']
        assert plan.dt==dt
    _,_,_,plan=study.configurations(dict(study.DEFAULTS,dt=.07),tmp_path/'rounded')
    assert plan.dt<=.07


@pytest.mark.parametrize('scenario',['single','collision','boosted_collision'])
@pytest.mark.usefixtures("ground_profile")
def test_run_calls_euskara_and_reads_standard_pi(tmp_path,monkeypatch,scenario):
    calls=[]
    actual=study.eu.evolve
    def spy(*args,**kwargs):
        calls.append(kwargs)
        return actual(*args,**kwargs)
    monkeypatch.setattr(study.eu,'evolve',spy)
    s=dict(study.DEFAULTS,resolution=16,duration=.04,dt=.01,samples=4,relative_phase=.7)
    result=study.run(ROOT,tmp_path,scenario,scenario=scenario,settings=s)
    assert len(calls)==1
    assert calls[0]['diagnostics_config']['Pi']
    assert calls[0]['evolution_config'].potential_boundary=='periodic'
    assert not calls[0]['evolution_config'].absorber_enabled
    assert result['manifest']['engine']=='euskara.evolve'
    saved=study.read_output(result['path'],'save_energies_Pi')
    np.testing.assert_allclose(study.vector(result['history'],'P'),saved['data']['momentum'],rtol=0,atol=0)
    np.testing.assert_allclose(result['history'].time,np.linspace(0,.04,5),atol=1e-14)
    assert abs(result['history'].mass_balance).max()<1e-12
    final=study.read_output(result['path'],'volume_psi',last=1)
    _,k,_,dv=study.grids(s)
    np.testing.assert_allclose(study.momentum(final['data'][0],k,dv),saved['data']['momentum'][-1],atol=1e-12)
    assert (result['path']/'run_metadata.json').exists()
    again=study.run(ROOT,tmp_path,scenario,scenario=scenario,settings=s)
    assert again['manifest']==result['manifest']
    assert len(calls)==1  # reuse does not evolve again
    with pytest.raises(FileExistsError):
        study.run(ROOT,tmp_path,scenario,scenario=scenario,settings=dict(s,relative_phase=.8))


@pytest.mark.usefixtures("ground_profile")
def test_time_sweep_has_identical_initial_fields(tmp_path):
    results=[study.run(ROOT,tmp_path,f'dt{dt}',scenario='boosted_collision',
        settings=dict(study.DEFAULTS,resolution=16,duration=.04,samples=4,dt=dt)) for dt in [.01,.005]]
    assert study.initial_digest(results[0])==study.initial_digest(results[1])
    np.testing.assert_allclose(results[0]['history'].time,results[1]['history'].time)


@pytest.mark.usefixtures("ground_profile")
def test_old_or_partial_runs_cannot_be_reused(tmp_path):
    path=tmp_path/'old';path.mkdir()
    (path/'complete.json').write_text('{}')
    s=dict(study.DEFAULTS,resolution=16,duration=.04,dt=.01,samples=4)
    with pytest.raises(FileExistsError,match='old-engine'):
        study.run(ROOT,tmp_path,'old',settings=s)


def test_notebooks_compile_without_saved_errors_or_old_integrator(read_notebook):
    paths=sorted(FOLDER.glob('*.ipynb'))
    assert [p.name for p in paths]==[
        '01_diagnostic_validation.ipynb','02_single_moving_soliton.ipynb',
        '03_collision_no_absorber.ipynb','04_spatial_convergence.ipynb',
        '05_temporal_convergence.ipynb','06_compare.ipynb']
    for path in paths:
        for cell in read_notebook(path)['cells']:
            if cell['cell_type']=='code':
                # Execution counts and successful outputs preserve research provenance.
                assert all(output.get('output_type') != 'error'
                           for output in cell['outputs']), str(path)
                source=''.join(cell['source'])
                compile(source,str(path),'exec')
                assert 'plot_attribution' not in source
    source=(FOLDER/'_momentum.py').read_text()
    assert 'def step(' not in source
    assert 'apply_absorber' not in source
    assert 'build_potential_solver' not in source

"""Output selection must not change damping or suppress its mass ledger."""
import csv
import importlib
import json
import numpy as np
import pytest
import euskera
from euskera.io.absorption import AbsorptionHistory


def run(path, *, enabled=True, strength=.7, scheme='symmetric', fmt='npz', rules=None):
    model={'gaussian_function':[{'positions_gaussiana':[.2,0,0],
        'amplitude':1.,'sigma':[.7,.9,1.1]}]}
    cfg=euskera.EvolutionConfig(gridlength=4,resol=4,tmax=.08,lambda_value=.2,
        absorber_enabled=enabled,absorber_width=1.5 if enabled else None,
        absorber_strength=strength,absorber_scheme=scheme)
    euskera.evolve(model,evolution_config=cfg,
        output_config=euskera.OutputConfig(address=str(path),format=fmt,save_number=4,
            rules=rules if rules is not None else [euskera.SaveRule('volume',['psi','rho','phi'])]),
        diagnostics_config=euskera.DiagnosticsConfig(Numb_Part=True,Energ=True,Pi=True,Frequency=True))


@pytest.fixture(params=['numpy','pyfftw'])
def backend(request,monkeypatch):
    if request.param=='numpy':
        for name in ['evolve','potential','integrators.pkp']:
            mod=importlib.import_module('euskera.evolution.'+name)
            monkeypatch.setattr(mod,'pyfftwOpt',False)
        mod=importlib.import_module('euskera.evolution.integrators.absorbing')
        monkeypatch.setattr(mod,'pyfftw',None)
    else:
        pytest.importorskip('pyfftw')


@pytest.mark.filterwarnings('ignore:Absorbing transition')
@pytest.mark.parametrize('scheme',['symmetric','post_step'])
def test_zero_absorption_matches_legacy(tmp_path,backend,scheme):
    run(tmp_path/'old',enabled=False)
    run(tmp_path/'new',strength=0,scheme=scheme)
    for var in ['psi','rho','phi']:
        np.testing.assert_allclose(euskera.read_output(tmp_path/'old','volume_'+var)['data'],
            euskera.read_output(tmp_path/'new','volume_'+var)['data'],rtol=1e-12,atol=1e-12)
    assert not (tmp_path/'old'/'absorption_history.csv').exists()
    assert 'absorption' not in json.loads((tmp_path/'old'/'run_metadata.json').read_text())


@pytest.mark.filterwarnings('ignore:Absorbing transition')
@pytest.mark.parametrize('fmt',['npz','hdf5'])
def test_sparse_fields_and_diagnostics_match_full(tmp_path,fmt):
    diagnostic=euskera.SaveRule('diagnostics',['Numb_Part','Energ','Pi','Frequency'])
    run(tmp_path/'all',fmt=fmt,rules=[euskera.SaveRule('volume',['psi','rho','phi']),diagnostic])
    run(tmp_path/'sparse',fmt=fmt,rules=[euskera.SaveRule('volume',['psi','rho','phi'],selection=euskera.Final()),diagnostic])
    for var in ['psi','rho','phi']:
        np.testing.assert_allclose(euskera.read_output(tmp_path/'all','volume_'+var)['data'][-1:],
            euskera.read_output(tmp_path/'sparse','volume_'+var)['data'],atol=1e-13)
    for name in ['Numb_Part','Energ','Pi','Frequency']:
        full=euskera.read_output(tmp_path/'all','save_energies_'+name)['data']
        sparse=euskera.read_output(tmp_path/'sparse','save_energies_'+name)['data']
        for key in full: np.testing.assert_allclose(full[key],sparse[key],atol=1e-13)
    assert (tmp_path/'all'/'absorption_history.csv').read_text()==(tmp_path/'sparse'/'absorption_history.csv').read_text()


@pytest.mark.filterwarnings('ignore:Absorbing transition')
def test_history_exists_without_final_field_snapshot(tmp_path):
    run(tmp_path,rules=[euskera.SaveRule('volume',['psi'],selection=euskera.TimeRange(0,.03))])
    assert euskera.read_output(tmp_path,'volume_psi')['time'][-1] < .08
    with (tmp_path/'absorption_history.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==5 and float(rows[-1]['time'])==pytest.approx(.08)
    assert abs(float(rows[-1]['mass_balance_error']))<1e-12


def test_history_accumulation_components_and_exception(tmp_path):
    with pytest.raises(RuntimeError):
        with AbsorptionHistory(tmp_path,[2.,0.,3.]) as history:
            history.add(np.array([.1,0,.2]))
            history.add(np.array([.2,0,.1]))
            history.write(2,.1,[1.7,0,2.7])
            history.write(2,.1,[1.7,0,2.7])
            raise RuntimeError('interrupted')
    assert history.file.closed
    with (tmp_path/'absorption_history.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==2 and rows[-1]['step']=='2'
    assert float(rows[-1]['mass_absorbed_total'])==pytest.approx(.6)
    assert float(rows[-1]['mass_balance_error_abs_1'])==0


def test_enabled_resources_include_history_and_mask():
    from euskera.io.planning import estimate_resources
    off=estimate_resources({'resol':8})
    on=estimate_resources({'resol':8,'absorber_enabled':True,'absorber_width':2})
    assert on.working_memory_bytes>off.working_memory_bytes
    assert on.output_bytes>off.output_bytes
    assert on.streams['absorption_history']['samples']==11


@pytest.mark.filterwarnings('ignore:Absorbing transition')
@pytest.mark.parametrize('scheme',['symmetric','post_step'])
def test_diagnostics_do_not_mutate_evolved_field(tmp_path, backend, scheme):
    fields=euskera.SaveRule('volume',['psi','rho','phi'])
    diagnostics=euskera.SaveRule('diagnostics',['Numb_Part','Energ','Pi','Frequency'])
    run(tmp_path/'fields',scheme=scheme,rules=[fields])
    run(tmp_path/'diagnostics',scheme=scheme,rules=[fields,diagnostics])
    for name in ['psi','rho','phi']:
        np.testing.assert_allclose(
            euskera.read_output(tmp_path/'fields','volume_'+name)['data'],
            euskera.read_output(tmp_path/'diagnostics','volume_'+name)['data'],rtol=1e-12,atol=1e-13)
    psi=euskera.read_output(tmp_path/'diagnostics','volume_psi')['data']
    rho=euskera.read_output(tmp_path/'diagnostics','volume_rho')['data']
    np.testing.assert_allclose(np.sum(abs(psi)**2,axis=1),rho,rtol=1e-12,atol=1e-13)
    with (tmp_path/'diagnostics'/'absorption_history.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    assert max(abs(float(row['mass_balance_error'])) for row in rows)<1e-12
    np.testing.assert_allclose(np.sum(abs(psi)**2,axis=(1,2,3,4)),
                               [float(row['mass_remaining_total']) for row in rows],rtol=1e-12)

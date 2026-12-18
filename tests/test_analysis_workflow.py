"""Analytical and stored-stream checks for generic analysis (no evolution)."""
import json
import numpy as np
import pytest
from euskara.io.analysis import discover_runs, mass_history, iter_output
from euskara.observables.analysis import signal_spectrum, radial_history
from euskara.io import OutputConfig, SaveRule
from euskara.io.selected_output import OutputSchedule


def make_run(path, fmt='hdf5', absorption=False):
    path.mkdir(parents=True)
    config=OutputConfig(address=str(path),format=fmt,save_number=15,
        rules=[SaveRule('volume',['psi']),SaveRule('line',['psi'],['x']),
               SaveRule('plane',['rho','psi'],['xy']),SaveRule('diagnostics',['Numb_Part','Energ','Pi'])])
    axis=-8+(np.arange(16)+.5)
    schedule=OutputSchedule(config,15.,dict(Numb_Part=True,Energ=True,Pi=True))
    schedule.prepare([axis]*3)
    for i in range(16):
        psi=np.ones((1,16,16,16),complex)*np.exp(-1j*.4*i)
        schedule.save(schedule.outputs_at(i,float(i)),i,float(i),abs(psi[0])**2,psi,psi[0].real*0,
                      dict(Numb_Part=[4096.,[4096.]],Energ=-1.,Pi=[0.,0.,0.]))
    schedule.close()
    (path/'run_metadata.json').write_text(json.dumps(dict(evolution=dict(gridlength=16.,resol=16,tmax=15.,absorber_enabled=absorption))))


def test_frequency_sign_and_sampling():
    t=np.arange(128)*.1;omega=2*np.pi*8/(128*.1)
    result=signal_spectrum(t,np.exp(-1j*omega*t),complex_phase=True)
    assert result['phase_omega']==pytest.approx(omega)
    assert result['peak_omega']==pytest.approx(omega)
    density=signal_spectrum(t,2+np.cos(omega*t))
    assert density['peak_omega']==pytest.approx(omega)
    assert signal_spectrum(t,np.ones_like(t))['peak_omega'] is None
    with pytest.raises(ValueError,match='uniform'):
        signal_spectrum(t+np.linspace(0,1,len(t))**2,np.ones_like(t))
    y=np.exp(-1j*omega*t);y[12]=0
    assert signal_spectrum(t,y,complex_phase=True)['phase_omega'] is None


@pytest.mark.parametrize('fmt',['npz','hdf5'])
def test_saved_stream_analysis(tmp_path,fmt):
    path=tmp_path/'run';make_run(path,fmt)
    assert len(discover_runs(tmp_path))==1
    assert len(list(iter_output(path,'volume_psi',start=1,stop=8,stride=3)))==3
    radial=radial_history(path,np.arange(0,7,1),stride=3)
    np.testing.assert_allclose(radial['profiles'],1.)
    np.testing.assert_allclose(radial['time'],[0,3,6,9,12,15])
    np.testing.assert_allclose(mass_history(path)['balance'],0)


def test_missing_ledger_is_not_zero_loss(tmp_path):
    path=tmp_path/'run';make_run(path,absorption=True)
    assert mass_history(path)['absorbed'] is None
    assert mass_history(path)['balance'] is None


def test_late_history_uses_first_saved_total(tmp_path,monkeypatch):
    from euskara.io import analysis
    path=tmp_path/'run';make_run(path,absorption=True)
    (path/'absorption_history.csv').write_text('time,mass_absorbed_total\n0,0\n2,10\n3,20\n')
    monkeypatch.setattr(analysis,'read_output',lambda *args,**kwargs:dict(
        time=np.array([2.,3.]),data=dict(mass_total=np.array([90.,80.]))))
    result=mass_history(path)
    np.testing.assert_allclose(result['balance'],0)
    assert result['reference_time']==2.

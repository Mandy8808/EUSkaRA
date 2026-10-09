"""Temporal convergence and end-to-end synchronized absorbing outputs."""
import csv
import json
import numpy as np
import pytest
import euskera
from euskera.evolution.absorber import Absorber, component_masses
from euskera.evolution.integrators.absorbing import absorbing_step


def integrate(dt, scheme, duration=.4):
    # Nonuniform damping does not commute with the kinetic operator.
    n=32;x=np.arange(n)*2*np.pi/n
    psi=(1+.2*np.cos(x)+.1j*np.sin(2*x))[None,:,None,None]
    rate=(.3+.2*np.cos(x))[:,None,None]
    tau=dt/2 if scheme=='symmetric' else dt
    a=Absorber(rate,np.exp(-rate*tau),-np.expm1(-2*rate*tau),scheme,dt)
    k=np.fft.fftfreq(n,1/n)[:,None,None]
    update=lambda p: (np.sum(abs(p)**2,axis=0),np.zeros((n,1,1)))
    rho,phi=update(psi)
    for _ in range(round(duration/dt)):
        psi,rho,phi,_=absorbing_step(psi,rho,phi,dt=dt,absorber=a,
            fft=lambda p: np.fft.fftn(p,axes=(1,2,3)),
            ifft=lambda p: np.fft.ifftn(p,axes=(1,2,3)),exp_k=np.exp(-.5j*dt*k*k),
            update_potential=update,lambda_value=0,cell_volume=2*np.pi/n)
    return psi


@pytest.mark.parametrize('scheme,ratio', [('symmetric',4),('post_step',2)])
def test_temporal_order_with_noncommuting_absorption(scheme,ratio):
    p=[integrate(dt,scheme) for dt in [.04,.02,.01]]
    measured=np.linalg.norm(p[0]-p[1])/np.linalg.norm(p[1]-p[2])
    assert measured == pytest.approx(ratio,rel=.08)


@pytest.mark.parametrize('scheme', ['symmetric','post_step'])
@pytest.mark.parametrize('profile', ['wavedm_tanh','polynomial'])
def test_run_saves_consistent_fields_and_balance(tmp_path, scheme, profile):
    path=tmp_path/'run'
    cfg=euskera.EvolutionConfig(gridlength=8,resol=8,tmax=.2,
        absorber_enabled=True,absorber_width=2,absorber_strength=.8,
        absorber_scheme=scheme,absorber_profile=profile)
    with pytest.warns(UserWarning,match='fewer than 8'):
        euskera.evolve({'gaussian_function':[{'positions_gaussiana':[0,0,0],
            'amplitude':1,'sigma':[2,2,2]}]},evolution_config=cfg,
            output_config=euskera.OutputConfig(address=str(path),save_number=2,
                data_save={'save_psi':True,'save_rho':True,'save_phi':True}),
            diagnostics_config={'Numb_Part':False,'Energ':False})
    with (path/'absorption_history.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==3
    assert float(rows[-1]['time'])==pytest.approx(.2)
    assert float(rows[-1]['mass_absorbed_total'])>0
    assert max(abs(float(r['mass_balance_error'])) for r in rows)<1e-12
    metadata=json.loads((path/'run_metadata.json').read_text())
    assert metadata['absorption']['gravity_boundary']=='periodic'
    assert metadata['evolution']['absorber_profile']==profile
    # Use the standard consolidated NPZ keys, verifying all saved states.
    archives=[np.load(next(path.glob('end_save_'+v+'*.npz'))) for v in ['psi','rho','phi']]
    from euskera.core.grids import RealGrid,KGrid
    from euskera.evolution.potential import Upotential
    _,dist=RealGrid(8,8);_,rk=KGrid(8,8,realspace=True)
    for i in range(3):
        psi=archives[0][f'save_psi{i}'];rho=archives[1][f'save_rho{i}'];phi=archives[2][f'save_phi{i}']
        np.testing.assert_allclose(np.sum(abs(psi)**2,axis=0),rho,atol=1e-14)
        expected=Upotential(1,abs(psi)**2,dist,rk,1,resol=8)[0]
        np.testing.assert_allclose(phi,expected,atol=1e-13)
    for archive in archives: archive.close()

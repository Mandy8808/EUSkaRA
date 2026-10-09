"""Analytical checks for manual halo-study analysis; no evolution is run."""
import importlib.util
import json
import warnings
from pathlib import Path
import numpy as np
import pytest

spec = importlib.util.spec_from_file_location('halo_study', Path(__file__).parents[1]/'notebooks/absorbing_boundary_study/_study.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_shared_centres_and_infall():
    p, v, ph = study.initial_conditions(study.DEFAULTS)
    p2, v2, ph2 = study.initial_conditions(study.DEFAULTS)
    np.testing.assert_array_equal(p, p2)
    np.testing.assert_array_equal(v, v2)
    np.testing.assert_array_equal(ph, ph2)
    np.testing.assert_allclose(p.mean(axis=0), 0, atol=1e-14)
    np.testing.assert_allclose(p+v*study.DEFAULTS['infall_time'], 0, atol=1e-14)
    d=np.linalg.norm(p[:,None]-p[None,:],axis=-1)
    assert d[np.triu_indices(6,1)].min() >= study.DEFAULTS['min_separation']


def test_plane_wave_flux_and_local_sink():
    n=16; axis=-8+(np.arange(n)+.5); k=2*np.pi/16
    psi=np.broadcast_to(np.exp(1j*k*axis[:,None,None]),(n,n,n))[None].copy()
    result=study.currents_and_mass(psi,[axis]*3,4,np.full((n,n,n),.2))
    np.testing.assert_allclose(result['x_plus_out'],64*k,rtol=1e-12)
    np.testing.assert_allclose(result['x_minus_in'],64*k,rtol=1e-12)
    np.testing.assert_allclose(result['flux_in'],result['flux_out'],rtol=1e-12)
    np.testing.assert_allclose(result['interior_sink'],.4*512,rtol=1e-12)
    np.testing.assert_allclose(result['y_plus_out'],0,atol=1e-12)


@pytest.mark.parametrize('peak_outside', [True, False], ids=['flat-field', 'centered-peak'])
def test_analysis_from_real_saved_streams(tmp_path, peak_outside):
    from euskera.io.selected_output import OutputSchedule
    # Real stationary fields have zero current; a flat field has no unique peak.
    # Its argmax selects a corner outside the core, deliberately triggering the notice.
    s=dict(study.DEFAULTS,resolution=16,length=16.,duration=1.,samples=4,
           volume_every=2,observation_half_width=4.,core_radius=4.,radial_max=6.,
           polynomial_width=2.,tanh_width=1.)
    manifest=dict(settings=s,experiment_id='synthetic-test')
    (tmp_path/'study.json').write_text(json.dumps(manifest))
    axis=-8+(np.arange(16)+.5)
    psi=np.ones((1,16,16,16),dtype=complex)
    if not peak_outside:
        coordinates = np.meshgrid(axis, axis, axis, indexing='ij', sparse=True)
        psi[0] = np.exp(-sum(coordinate**2 for coordinate in coordinates) / 8)
    rho=abs(psi[0])**2
    mass=float(rho.sum())
    for case in study.CASES:
        evo,output,diag=study.configurations(case,tmp_path,s)
        schedule=OutputSchedule(output,1.,diag);schedule.prepare([axis]*3)
        for i,t in enumerate(np.linspace(0,1,5)):
            schedule.save(schedule.outputs_at(i,t),i,t,rho,psi,rho*0,
                          dict(Numb_Part=[mass,[mass]],Energ=0.,Pi=[0.,0.,0.]))
        schedule.close()
        run=tmp_path/case
        (run/'study_case.json').write_text(json.dumps(dict(experiment_id='synthetic-test',case=case)))
        if case!='periodic':
            (run/'absorption_history.csv').write_text('time,mass_absorbed_total\n0,0\n1,0\n')
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            result=study.analyse_case(tmp_path,case)
        message = (f'{case}: density peak leaves the fixed core aperture; '
                   'inspect peak_offset before interpreting core mass')
        assert [(item.category, str(item.message)) for item in caught] == (
            [(UserWarning, message)] if peak_outside else [])
        assert bool(result['history'].peak_offset.max() > s['core_radius']) == peak_outside
        np.testing.assert_allclose(result['volume_times'],[0,.5,1])
        if peak_outside:
            np.testing.assert_allclose(result['profiles'][np.isfinite(result['profiles'])],1.)
        np.testing.assert_allclose(result['history'].flux_in,0,atol=1e-12)
        np.testing.assert_allclose(result['balance'],0)
        if case=='periodic':
            np.testing.assert_allclose(result['history'].continuity_residual,0,atol=1e-12)
        else:
            # Synthetic field is deliberately NOT evolved: expose, rather than hide, its missing sink loss.
            assert result['history'].interior_sink.iloc[0] >= 0

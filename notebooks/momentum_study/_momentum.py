"""Configuration and analysis for momentum studies using eu.evolve exclusively.

No custom evolution loop, absorber instrumentation or solver implementation.
"""
from pathlib import Path
import hashlib
import json
import math

import numpy as np
import pandas as pd
import euskara as eu
from euskara.backgrounds import RadialProfile
from euskara import EvolutionConfig
from euskara.io import OutputConfig, SaveRule, Final, read_output, estimate_resources
from euskara.evolution.preparation.time_plan import prepare_time_plan
from euskara.core.grids import RealGrid, KGrid
from euskara.models.models import Models
from euskara.models.validation import validate_models
from euskara.observables.simulation_conserv_quant import Pi

DEFAULTS = dict(length=64., resolution=64, duration=40., dt=.0625, samples=80,
                cutoff=8., profile_dr=.005, separation=20., speed=.4,
                radial_interpolation="linear", radial_extrapolation="error",
                relative_phase=0., bulk_velocity=[.15, 0., 0.],
                max_memory_gib=8., max_output_gib=2.)


def grids(settings):
    xyz, _ = RealGrid(settings['length'], settings['resolution'])
    k, k2 = KGrid(settings['length'], settings['resolution'])
    return xyz, k, k2, (settings['length']/settings['resolution'])**3


def momentum(psi, k, dv):
    """Independent Parseval expression used only to validate production Pi."""
    power = np.sum(abs(np.fft.fftn(psi, axes=(-3,-2,-1)))**2, axis=0)
    return np.array([dv*np.sum(ki*power)/np.prod(psi.shape[-3:]) for ki in k])


def production_momentum(psi, k, dv):
    fft = lambda p: np.fft.fftn(p, axes=(-3,-2,-1))
    ifft = lambda p: np.fft.ifftn(p, axes=(-3,-2,-1))
    return np.asarray(Pi(psi, k, dv, [fft, ifft]))


def validate_diagnostic():
    s = dict(DEFAULTS, length=16., resolution=32)
    xyz, k, k2, dv = grids(s)
    rows = []
    wavevector = 2*np.pi/16*np.array([2, -1, 1])
    wave = np.exp(1j*sum(v*x for v,x in zip(wavevector,xyz)))
    for name, field in [('plane wave', wave[None]), ('two components', np.stack([wave, .5*wave.conj()]))]:
        expected = wavevector*16**3*(1 if len(field)==1 else .75)
        measured = production_momentum(field,k,dv)
        np.testing.assert_allclose(measured,expected,atol=2e-10,rtol=2e-13)
        np.testing.assert_allclose(momentum(field,k,dv),measured,atol=2e-10)
        rows.append(dict(test=name,error=float(np.linalg.norm(measured-expected))))
    envelope = np.exp(-sum(x*x for x in xyz)/(2*1.5**2))
    field = (envelope*wave)[None]
    expected = np.sum(abs(field)**2)*dv*wavevector
    measured = production_momentum(field,k,dv)
    np.testing.assert_allclose(measured,expected,atol=2e-7,rtol=2e-7)
    rows.append(dict(test='localized boost P=Mv',error=float(np.linalg.norm(measured-expected))))
    return pd.DataFrame(rows)


def configurations(settings, address):
    """Select step_factor through the existing EUSkaRA time planner.

    The public API accepts step_factor, not dt. Target an integer number of
    steps per save interval, then verify the actual production TimePlan.
    The same requested dt and sampling calendar produce the same effective dt
    across spatial refinements, despite the resolution-dependent default step.
    """
    s = settings
    for key in ('length','duration','dt','speed','cutoff','profile_dr','max_memory_gib','max_output_gib'):
        if isinstance(s[key],bool) or not np.isfinite(s[key]) or s[key]<=0:
            raise ValueError(f'{key} must be positive and finite')
    if isinstance(s['resolution'],bool) or not isinstance(s['resolution'],int) or s['resolution']<8 or s['resolution']%2:
        raise ValueError('Use an even integer resolution >=8')
    if isinstance(s['samples'],bool) or not isinstance(s['samples'],int) or s['samples']<2:
        raise ValueError('samples must be an integer >=2')
    if np.ndim(s['relative_phase'])!=0 or not np.isreal(s['relative_phase']) or not np.isfinite(s['relative_phase']):
        raise ValueError('relative_phase must be finite and real')
    if np.asarray(s['bulk_velocity']).shape!=(3,) or not np.isfinite(s['bulk_velocity']).all():
        raise ValueError('bulk_velocity requires three finite components')
    intervals=max(1,math.ceil(s['duration']/(s['dt']*s['samples'])))
    steps=intervals*s['samples']
    dx=s['length']/s['resolution']
    default_steps=int(s['duration']/(dx*dx/np.pi))+1
    factor=default_steps/(steps+.5)
    evo=EvolutionConfig(gridlength=s['length'],resol=s['resolution'],tmax=s['duration'],
        step_factor=factor,Plim=s['cutoff'],rmax=s['cutoff']+1,Boverlap=False,
        potential_boundary='periodic',potential_backend='numpy',absorber_enabled=False,
        radial_interpolation=s['radial_interpolation'], radial_extrapolation=s['radial_extrapolation'],
        num_threads=1)
    saving=OutputConfig(address=str(address),format='hdf5',save_number=s['samples'],
        max_output_bytes=int(s['max_output_gib']*1024**3),
        max_memory_bytes=int(s['max_memory_gib']*1024**3),
        rules=[SaveRule('diagnostics',['Numb_Part','Energ','Pi'],save_initial=True),
               SaveRule('plane',['rho'],['xy','xz','yz'],save_initial=True),
               SaveRule('volume',['psi'],selection=Final(),save_initial=True)])
    diagnostics=dict(Numb_Part=True,Energ=True,Pi=True,Ji=False,Frequency=False)
    plan=prepare_time_plan(evo.to_dict(),saving.to_dict())
    if plan.num_steps!=steps or plan.save_every!=intervals:
        raise ValueError('Production time planner did not reproduce the requested common calendar')
    return evo,saving,diagnostics,plan


def initial_model(root, settings, scenario):
    """Use the repository ground-state boson profile and production model builder."""
    s=settings
    path=Path(root)/'profiles/profiles_const_lam_0_n_0_1.npz'
    raw=path.read_bytes()
    if raw.startswith(b'version https://git-lfs'):
        raise FileNotFoundError('Fetch the trusted radial profile using Git LFS first')
    # Historical object archive: only load the trusted repository profile.
    with np.load(path,allow_pickle=True) as archive:
        energy,_,radius,field,*_,coupling=archive['arr_0'][0]
    if not np.isclose(coupling,0):
        raise ValueError('Expected lambda=0 ground state')
    radius=np.asarray(radius)/np.sqrt(2);field=np.asarray(field)/np.sqrt(2*np.pi)
    if s['cutoff']>radius[-1]:
        raise ValueError('cutoff exceeds available radial profile')
    radial = RadialProfile(radius, [field], [float(energy)])
    profile = radial.sample(s['profile_dr'], s['cutoff'])[0]
    if scenario=='single':
        positions=[[0.,0.,0.]];velocities=[[s['speed'],0.,0.]];phases=[0.]
    elif scenario in ('collision','boosted_collision'):
        if s['separation']<=2*s['cutoff']:
            raise ValueError('Initial soliton supports must be separated')
        positions=[[-s['separation']/2,0.,0.],[s['separation']/2,0.,0.]]
        velocities=np.array([[s['speed'],0.,0.],[-s['speed'],0.,0.]])
        if scenario=='boosted_collision':
            velocities+=np.asarray(s['bulk_velocity'])
        velocities=velocities.tolist();phases=[0.,s['relative_phase']]
    else:
        raise ValueError(f'Unknown scenario: {scenario}')
    if max(abs(np.asarray(positions)).ravel())+s['cutoff']>=s['length']/2:
        raise ValueError('Initial support reaches the boundary')
    model={'soliton':[dict(profiles=[profile],dr=[s['profile_dr']],positions=p,velocities=v,
                           phases=[float(ph)],alphas=[1.],betas=[float(energy)])
                      for p,v,ph in zip(positions,velocities,phases)]}
    validate_models(model,1)
    return model,hashlib.sha256(raw).hexdigest()


def initial_field(root, settings, scenario):
    model, digest = initial_model(root, settings, scenario)
    evo, _, _, _ = configurations(settings, Path('.'))
    _, (psi, _) = Models(**model).call_model(1, evo.to_dict())
    return psi, digest


def run(root, output, name, *, scenario='single', settings=None, reuse=True):
    """All evolution is delegated to eu.evolve; never overwrite partial/different runs."""
    s=dict(DEFAULTS if settings is None else settings)
    target=Path(output)/name
    evo,saving,diagnostics,plan=configurations(s,target)
    model,profile_hash=initial_model(root,s,scenario)
    manifest=dict(schema=2,engine='euskara.evolve',scenario=scenario,
        settings=s,evolution=evo.to_dict(),dt=plan.dt,steps=plan.num_steps,
        save_every=plan.save_every,profile_sha256=profile_hash)
    # Ji is disabled here. Preserve existing Pi-only manifests across the
    # introduction of the optional angular-momentum representation setting.
    manifest['evolution'].pop('field_representation', None)
    if target.exists() and any(target.iterdir()):
        if reuse and (target/'momentum_complete.json').exists() and json.loads((target/'momentum_manifest.json').read_text())==manifest:
            return load(target)
        raise FileExistsError(f'{target}: partial, old-engine or different data; select a new output directory')
    target.mkdir(parents=True,exist_ok=True)
    print(f'{name}: eu.evolve, periodic/no wall, N={s["resolution"]}, dt={plan.dt:g}, steps={plan.num_steps}',flush=True)
    print(estimate_resources(evo,saving,diagnostics,field_components=1),flush=True)
    eu.evolve(model,field_components=1,evolution_config=evo,output_config=saving,
              diagnostics_config=diagnostics)
    (target/'momentum_manifest.json').write_text(json.dumps(manifest,indent=2))
    # Validate output before declaring success. Incomplete results keep no marker.
    result=load(target,require_complete=False)
    (target/'momentum_complete.json').write_text(json.dumps(dict(final_time=s['duration'],samples=len(result['history']))))
    return result


def load(path, require_complete=True):
    path=Path(path)
    if require_complete and not (path/'momentum_complete.json').exists():
        raise FileNotFoundError(f'Incomplete production run: {path}')
    manifest=json.loads((path/'momentum_manifest.json').read_text())
    if manifest.get('engine')!='euskara.evolve' or manifest.get('schema')!=2:
        raise ValueError('Expected production EUSkaRA data, not the old instrumented loop')
    actual=json.loads((path/'run_metadata.json').read_text())['evolution']
    for key,value in manifest['evolution'].items():
        if key=='potential_solver':
            if actual[key]!='periodic':raise ValueError('Unexpected effective Poisson solver')
        elif actual[key]!=value:
            raise ValueError(f'Effective evolution differs: {key}')
    mass=read_output(path,'save_energies_Numb_Part')
    energy=read_output(path,'save_energies_Energ')
    momentum_saved=read_output(path,'save_energies_Pi')
    t=np.asarray(mass['time']);m=np.asarray(mass['data']['mass_total'])
    for saved in (energy,momentum_saved):
        np.testing.assert_allclose(saved['time'],t,rtol=0,atol=1e-10)
    expected=np.linspace(0,manifest['settings']['duration'],manifest['settings']['samples']+1)
    np.testing.assert_allclose(t,expected,rtol=0,atol=1e-10)
    p=np.asarray(momentum_saved['data']['momentum'])
    e=np.asarray(energy['data']['energy'])
    if p.shape!=(len(t),3) or m[0]<=0 or not all(np.isfinite(a).all() for a in (t,m,p,e)):
        raise ValueError('Invalid production diagnostics')
    delta=p-p[0]
    h=pd.DataFrame(dict(time=t,mass=m,energy=e,
        mass_balance=(m-m[0])/m[0],energy_change=e-e[0],
        drift_over_M0=np.linalg.norm(delta,axis=1)/m[0],
        **{f'P_{a}':p[:,j] for j,a in enumerate('xyz')},
        **{f'delta_{a}':delta[:,j] for j,a in enumerate('xyz')}))
    h.to_csv(path/'momentum_analysis.csv',index=False)
    return dict(path=path,manifest=manifest,history=h)


def vector(history,name):
    return history[[f'{name}_{a}' for a in 'xyz']].to_numpy()


def initial_digest(result):
    saved=read_output(result['path'],'volume_psi',samples=slice(0,1))
    if len(saved['time'])!=1 or not np.isclose(saved['time'][0],0):
        raise ValueError('Initial field is missing')
    return hashlib.sha256(np.ascontiguousarray(saved['data'][0]).tobytes()).hexdigest()


def summary(results):
    return pd.DataFrame([dict(run=name,resolution=r['manifest']['settings']['resolution'],
        dx=r['manifest']['settings']['length']/r['manifest']['settings']['resolution'],
        requested_dt=r['manifest']['settings']['dt'],effective_dt=r['manifest']['dt'],
        step_factor=r['manifest']['evolution']['step_factor'],
        initial_momentum_norm=float(np.linalg.norm(vector(r['history'],'P')[0])),
        max_drift_over_M0=r['history'].drift_over_M0.max(),
        final_drift_over_M0=r['history'].drift_over_M0.iloc[-1],
        max_mass_balance=abs(r['history'].mass_balance).max(),
        max_energy_change=abs(r['history'].energy_change).max()) for name,r in results.items()])


def plot_runs(results,destination,title='Momento lineal: EUSkaRA'):
    import matplotlib.pyplot as plt
    from IPython.display import display
    out=Path(destination);out.mkdir(parents=True,exist_ok=True)
    fig,axes=plt.subplots(2,3,figsize=(15,8))
    for label,r in results.items():
        h=r['history'];m0=h.mass.iloc[0]
        for ax,j in zip(axes[0],'xyz'):
            ax.plot(h.time,h[f'delta_{j}']/m0,label=label);ax.set_ylabel(f'ΔP{j}/M₀')
        axes[1,0].plot(h.time,h.drift_over_M0,label=label)
        axes[1,1].plot(h.time,h.mass_balance,label=label)
        axes[1,2].plot(h.time,h.energy_change,label=label)
    for ax,ylabel in zip(axes[1],['|ΔP|/M₀ (velocidad)','(M − M₀)/M₀','E − E₀']):ax.set_ylabel(ylabel)
    for ax in axes.flat:
        ax.set_xlabel('Tiempo');ax.legend(fontsize=7);ax.grid(alpha=.2)
    fig.suptitle(title);fig.tight_layout();fig.savefig(out/'momentum.png',dpi=150);display(fig);plt.close(fig)
    table=summary(results);table.to_csv(out/'summary.csv',index=False)
    return table


def video(results,destination,orientation='xy',stride=2,export_mp4=False):
    """Read standard EUSkaRA plane outputs; use common times and color scale."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    from matplotlib.animation import FuncAnimation,writers
    from IPython.display import display,HTML
    out=Path(destination);out.mkdir(parents=True,exist_ok=True)
    planes={name:read_output(r['path'],f'plane_{orientation}_rho',samples=slice(None,None,stride)) for name,r in results.items()}
    times=next(iter(planes.values()))['time']
    for saved in planes.values():np.testing.assert_allclose(saved['time'],times,rtol=0,atol=1e-10)
    maximum=max(float(saved['data'].max()) for saved in planes.values())
    norm=LogNorm(vmin=max(maximum*1e-8,np.finfo(float).tiny),vmax=maximum)
    fig,axes=plt.subplots(1,len(results),figsize=(5*len(results),4),squeeze=False,layout='constrained')
    images=[]
    for ax,(name,saved) in zip(axes[0],planes.items()):
        a,b=[saved['coordinates'][j] for j in orientation]
        dx=a[1]-a[0];dy=b[1]-b[0]
        images.append(ax.imshow(np.maximum(saved['data'][0].T,norm.vmin),origin='lower',norm=norm,cmap='magma',
            extent=[a[0]-dx/2,a[-1]+dx/2,b[0]-dy/2,b[-1]+dy/2]))
        ax.set(title=name,xlabel=orientation[0],ylabel=orientation[1])
    fig.colorbar(images[0],ax=list(axes[0]),label='Densidad');title=fig.suptitle('')
    def update(i):
        for image,saved in zip(images,planes.values()):image.set_data(np.maximum(saved['data'][i].T,norm.vmin))
        title.set_text(f'{orientation}: t={times[i]:.3f}')
        return images+[title]
    animation=FuncAnimation(fig,update,frames=len(times),interval=80)
    with plt.rc_context({'animation.embed_limit':100}):html=animation.to_jshtml()
    (out/f'comparison_{orientation}.html').write_text(html);display(HTML(html))
    if export_mp4:
        if writers.is_available('ffmpeg'):animation.save(out/f'comparison_{orientation}.mp4',writer='ffmpeg',fps=12)
        else:print('ffmpeg no disponible; se conserva el vídeo HTML')
    plt.close(fig)


def existing_gravity(root):
    """Read saved production diagnostics, never rerun the six-soliton experiment."""
    from euskara.io import read_output
    base=Path(root)/'runs/gravity_boundary_study/six_solitons_v1'
    results={}
    for case in ('periodic','isolated','periodic_absorbing','isolated_absorbing'):
        path=base/case
        if not (path/'study_case.json').exists():continue
        saved=read_output(path,'save_energies_Pi');mass=read_output(path,'save_energies_Numb_Part')
        np.testing.assert_allclose(saved['time'],mass['time'],rtol=0,atol=1e-10)
        p=np.asarray(saved['data']['momentum']);m=np.asarray(mass['data']['mass_total'])
        results[case]=pd.DataFrame(dict(time=saved['time'],mass=m,
            **{f'delta_{a}':p[:,j]-p[0,j] for j,a in enumerate('xyz')},
            drift_over_M0=np.linalg.norm(p-p[0],axis=1)/m[0]))
    return results

"""Shared setup and snapshot analysis for two-star frontal collisions.

No simulation runs on import. Production evolution is delegated to EUSkaRA.
"""
from pathlib import Path
import hashlib
import json
import warnings
import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid

CASES = ('periodic', 'isolated', 'periodic_absorbing', 'isolated_absorbing')
CASE_OPTIONS = {
    'periodic': ('periodic', False),
    'isolated': ('isolated', False),
    'periodic_absorbing': ('periodic', True),
    'isolated_absorbing': ('isolated', True),
}

# Exploratory defaults; convergence must be checked before physical interpretation.
DEFAULTS = dict(radial_interpolation='linear', radial_extrapolation='error',
                length=80., resolution=160, duration=500.,
                samples=400, volume_every=4, step_factor=0.5, threads=7,
                solitons=2, separation=31., speed=0.3, relative_phase=0., star_type='boson', polarization='linear_x',
                cutoff=15., profile_dr=0.005,
                observation_half_width=22., core_radius=4., radial_max=20.,
                wall_width=8., strength=1., potential_backend="auto",
                max_output_gib=12., max_memory_gib=16.)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def initial_conditions(settings):
    """Two equal stars at ± d/2 with opposite velocities along x."""
    phase = settings['relative_phase']
    if isinstance(phase, (bool, str)) or np.ndim(phase) != 0 or not np.isreal(phase) or not np.isfinite(phase):
        raise ValueError('relative_phase must be a finite real angle in radians')

    d, v = settings['separation'], settings['speed']
    if not np.isfinite([d, v]).all() or d <= 2*settings['cutoff'] or v <= 0:
        print(f"Invalid separation or speed: d={d}, v={v}, cutoff={settings['cutoff']}")
        raise ValueError('Use separated supports and positive inward speed')

    return np.array([[-d/2, 0, 0], [d/2, 0, 0]]), np.array([[v, 0, 0], [-v, 0, 0]]), np.array([0., phase])


def prepare(root, output, settings=None):
    """Freeze one shared setup; reject accidental mixing of different experiments."""
    from euskara.backgrounds import RadialProfile
    from euskara.models.validation import validate_models

    settings = dict(DEFAULTS if settings is None else settings)
    settings.setdefault('radial_interpolation', 'linear')
    settings.setdefault('radial_extrapolation', 'error')
    if settings['solitons'] != 2:
        raise ValueError('This comparison is defined for exactly two n=0 solitons')

    root, output = Path(root), Path(output)
    path = root/'profiles/profiles_const_lam_0_n_0_1.npz'
    raw = path.read_bytes()
    if raw.startswith(b'version https://git-lfs'):
        raise FileNotFoundError('Fetch the trusted n=0 radial profile with Git LFS first')

    # Only this trusted repository archive requires pickle for its object layout.
    with np.load(path, allow_pickle=True) as archive:
        energy, _, radius, field, *_, coupling = archive['arr_0'][0]
    if not np.isclose(coupling, 0):
        raise ValueError('Expected the non-self-interacting ground-state profile')

    radius, field = np.asarray(radius)/np.sqrt(2), np.asarray(field)/np.sqrt(2*np.pi)
    if radius[-1] < settings['cutoff']:
        raise ValueError('Requested cutoff exceeds the supplied radial profile')
    significant = field[np.abs(field) > np.max(np.abs(field))*1e-7]
    if np.any(significant > 0) and np.any(significant < 0):
        raise ValueError('Selected profile has a radial node; expected n=0')

    radial = RadialProfile(radius, [field], [float(energy)])
    profile = radial.sample(settings['profile_dr'], settings['cutoff'])[0]
    p, v, phase = initial_conditions(settings)
    if np.max(abs(p))+settings['cutoff'] >= settings['length']/2-settings['wall_width']:
        raise ValueError('Initial support is too close to the boundary; enlarge the box (tanh also has interior tails)')

    model = {'soliton': [dict(profiles=[profile], dr=[settings['profile_dr']],
                              positions=x.tolist(), velocities=u.tolist(), phases=[float(ph)],
                              alphas=[1.], betas=[float(energy)]) for x, u, ph in zip(p, v, phase)]}

    polarization = settings['polarization']
    if settings['star_type'] in ('proca', 'mixed') and polarization not in (
            'linear_x', 'linear_y', 'linear_z', 'circular'):
        raise ValueError('This n=0 profile supports constant linear/circular polarization; radial requires a different background')

    if settings['star_type'] == 'proca':
        model = {'proca': [dict(c, profiles=[profile]*3, betas=[float(energy)]*3,
                               polarization=[polarization]) for c in model['soliton']]}
    elif settings['star_type'] == 'mixed':
        # Independent scalar and vector sectors share gravity, not amplitudes.
        # Constant vector polarization can be embedded in generic components.
        left, right = model['soliton']
        zero = np.zeros_like(profile)
        entries = [dict(left, profiles=[profile, zero, zero, zero], betas=[float(energy)]*4)]
        weights = {'linear_x': [1,0,0], 'linear_y': [0,1,0],
                   'linear_z': [0,0,1], 'circular': [1/np.sqrt(2),1j/np.sqrt(2),0]}[polarization]
        for j, weight in enumerate(weights):
            if weight == 0:
                continue
            profiles = [zero]*4
            profiles[j+1] = abs(weight)*profile
            entries.append(dict(right, profiles=profiles, betas=[float(energy)]*4,
                                phases=[float(phase[1]+np.angle(weight))]))
        model = {'soliton': entries}
    elif settings['star_type'] != 'boson':
        raise ValueError("star_type must be 'boson', 'proca' or 'mixed'")

    validate_models(model, components(settings))
    manifest = dict(study_kind='frontal_collisions_2x2_v1', cases={k: list(v) for k, v in CASE_OPTIONS.items()}, settings=settings, positions=p.tolist(), velocities=v.tolist(),
                    phases=phase.tolist(), profile_sha256=hashlib.sha256(raw).hexdigest(),
                    profile_index=0, radial_nodes=0)
    manifest['experiment_id'] = fingerprint(manifest)

    output.mkdir(parents=True, exist_ok=True)
    shared = output/'study.json'
    if shared.exists():
        if json.loads(shared.read_text()) != manifest:
            raise ValueError('Existing study has different initial conditions/settings. Use a new STUDY_DIR for all four runs.')
    else:
        with shared.open('x') as f:
            json.dump(manifest, f, indent=2)
    return model, manifest


def configurations(case, output, settings):
    from euskara import EvolutionConfig
    from euskara.io import OutputConfig, SaveRule
    if case not in CASES:
        raise ValueError(case)
    s = settings
    boundary, absorbing = CASE_OPTIONS[case]

    evolution = EvolutionConfig(gridlength=s['length'], resol=s['resolution'],
        tmax=s['duration'], step_factor=s['step_factor'], num_threads=s['threads'],
        Plim=s['cutoff'], rmax=s['cutoff']+1, Boverlap=False,
        radial_interpolation=s.get('radial_interpolation', 'linear'),
        radial_extrapolation=s.get('radial_extrapolation', 'error'),
        potential_boundary=boundary, potential_solver='auto',
        potential_backend=s['potential_backend'],
        absorber_enabled=absorbing, absorber_scheme='symmetric',
        absorber_profile='wavedm_tanh', absorber_width=s['wall_width'],
        absorber_strength=s['strength'] if absorbing else 0.)

    diagnostics = dict(Numb_Part=True, Energ=True, Pi=True, Ji=False, Frequency=False)

    saving = OutputConfig(address=str(Path(output)/case), format='hdf5',
        save_number=s['samples'], max_output_bytes=int(s['max_output_gib']*1024**3),
        max_memory_bytes=int(s['max_memory_gib']*1024**3),
        rules=[SaveRule('diagnostics', ['Numb_Part', 'Energ', 'Pi'], save_initial=True),
               SaveRule('plane', ['rho'], ['xy', 'xz', 'yz'], save_initial=True),
               # Full complex fields are essential for currents. Derive density from them.
               SaveRule('volume', ['psi'], every=s['volume_every'], save_initial=True)])

    return evolution, saving, diagnostics


def execute(case, root, output, model, manifest):
    """Called only by the explicit simulation cell; never overwrite existing data."""
    import euskara as eu
    from contextlib import redirect_stdout
    import sys
    output = Path(output)

    evo, saving, diag = configurations(case, output, manifest['settings'])
    if (output/case).exists() and any((output/case).iterdir()):
        raise FileExistsError(f'{output/case} already has data; use the comparison notebook or a new study directory')

    # Preserve live progress in the notebook as well as a persistent text log.
    class Tee:
        def __init__(self, *streams):
            self.streams = streams
        def write(self, text):
            for stream in self.streams:
                stream.write(text)
            return len(text)
        def flush(self):
            for stream in self.streams:
                stream.flush()
    with (output/f'{case}.log').open('w') as log, redirect_stdout(Tee(sys.stdout, log)):
        eu.evolve(model, field_components=components(manifest['settings']), evolution_config=evo,
                  output_config=saving, diagnostics_config=diag)

    # Completion markers are written only after successful production evolution.
    (output/case/'study_case.json').write_text(json.dumps(dict(
        experiment_id=manifest['experiment_id'], case=case,
        evolution=evo.to_dict()), indent=2))
    print(f'Completed {case}: {output/case}')


def rate_for(case, axes, settings):
    from euskara.evolution.absorber import wavedm_tanh_rate
    if not CASE_OPTIONS[case][1]:
        return np.zeros(tuple(len(a) for a in axes))
    return wavedm_tanh_rate(*np.meshgrid(*axes, indexing='ij', sparse=True),
                           settings['length'], settings['wall_width'], settings['strength'])


def currents_and_mass(psi, axes, half_width, rate):
    """Spectral current, interpolated to six faces of a cell-aligned interior cube.

    Fluxes are positive inward/outward separately. Local sink = integral 2*Gamma*rho.
    The resulting continuity residual is a sampled quadrature check, not the exact ledger.
    """
    if psi.ndim == 3:
        psi = psi[None]
    n = psi.shape[1:]

    dx = np.array([a[1]-a[0] for a in axes])
    if not np.allclose(dx, dx[0]):
        raise ValueError('This study expects an isotropic Cartesian grid')

    inside = [np.flatnonzero(abs(a) < half_width) for a in axes]
    if any(len(ids)<2 or ids[0]==0 or ids[-1]==len(a)-1 for ids,a in zip(inside,axes)):
        raise ValueError('Observation cube requires neighbouring cells outside every face')

    sl = tuple(slice(ids[0], ids[-1]+1) for ids in inside)
    rho = np.sum(abs(psi)**2, axis=0)
    result = dict(interior_mass=float(rho[sl].sum()*dx.prod()),
                  interior_sink=float((2*rate[sl]*rho[sl]).sum()*dx.prod()))

    spectrum = np.fft.fftn(psi, axes=(1,2,3))
    for axis, name in enumerate('xyz'):
        shape = [1,1,1,1]; shape[axis+1] = n[axis]
        k = (2*np.pi*np.fft.fftfreq(n[axis], dx[axis])).reshape(shape)
        derivative = np.fft.ifftn(1j*k*spectrum, axes=(1,2,3))
        current = np.sum(np.imag(np.conj(psi)*derivative), axis=0)
        for sign, suffix, idx in [(-1,'minus',inside[axis][0]), (1,'plus',inside[axis][-1])]:
            a=list(sl); b=list(sl); a[axis]=idx; b[axis]=idx+sign
            normal=sign*0.5*(current[tuple(a)]+current[tuple(b)])
            result[f'{name}_{suffix}_out']=float(np.maximum(normal,0).sum()*dx[0]**2)
            result[f'{name}_{suffix}_in']=float(np.maximum(-normal,0).sum()*dx[0]**2)

    result['flux_in']=sum(v for k,v in result.items() if k.endswith('_in'))
    result['flux_out']=sum(v for k,v in result.items() if k.endswith('_out'))
    result['surface_half_width']=float(axes[0][inside[0][-1]]+dx[0]/2)
    return result


def analyse_case(study, case):
    """Read one volume at a time; preserve physical times and fixed analysis centre."""
    from euskara.io import read_output
    from euskara.observables import angular_average

    study=Path(study); run=study/case
    manifest=json.loads((study/'study.json').read_text()); s=manifest['settings']
    completion=json.loads((run/'study_case.json').read_text())

    if completion['experiment_id'] != manifest['experiment_id'] or completion['case'] != case:
        raise ValueError('Mismatched study identity')
    expected, _, _ = configurations(case, study, s)

    if completion['evolution'] != expected.to_dict():
        raise ValueError('Case configuration differs from the frozen study')

    actual = json.loads((run/'run_metadata.json').read_text())['evolution']
    for key in ['potential_boundary', 'absorber_enabled', 'absorber_profile',
                'absorber_width', 'absorber_strength', 'absorber_scheme']:
        if actual[key] != expected.to_dict()[key]:
            raise ValueError(f'Unexpected effective case configuration: {key}')

    mass=read_output(run,'save_energies_Numb_Part')
    energy=read_output(run,'save_energies_Energ')
    momentum=read_output(run,'save_energies_Pi')

    # Strict calendars prevent comparing unrelated physical times.
    for saved in [energy,momentum]:
        np.testing.assert_allclose(saved['time'],mass['time'],rtol=0,atol=1e-10)

    times=np.asarray(mass['time']); m=np.asarray(mass['data']['mass_total'])
    if not np.isclose(times[-1],s['duration']):
        raise ValueError('Run does not reach the requested duration')

    ledger=run/'absorption_history.csv'
    lost=np.zeros_like(m)
    if CASE_OPTIONS[case][1]:
        ledger=pd.read_csv(ledger)
        if ledger.time.iloc[0]>times[0] or ledger.time.iloc[-1]<times[-1]-1e-9:
            raise ValueError('Incomplete absorption ledger')
        lost=np.interp(times,ledger.time,ledger.mass_absorbed_total)
    records=[]; profiles=[]; volume_times=[]; initial_digest=None
    # The configured schedule is deterministic; every selected snapshot is read singly.
    count=sum(i%s['volume_every']==0 or i==s['samples'] for i in range(s['samples']+1))
    for i in range(count):
        saved=read_output(run,'volume_psi',samples=slice(i,i+1))
        if len(saved['time'])!=1:
            raise ValueError(f'Missing volume {i} in {case}')
        psi=saved['data'][0]
        if psi.shape != (components(s),s['resolution'],s['resolution'],s['resolution']) or not np.isfinite(psi).all():
            raise ValueError('Unexpected complex field shape or nonfinite data')
        if i==0:
            initial_digest=hashlib.sha256(np.ascontiguousarray(psi).tobytes()).hexdigest()
            axes=[saved['coordinates'][a] for a in 'xyz']
            rate=rate_for(case,axes,s)
            dx=axes[0][1]-axes[0][0]
            edges=np.linspace(0,s['radial_max'],int(s['radial_max']/dx)+1)
            coords=np.meshgrid(*axes,indexing='ij',sparse=True)
            core_mask=sum(c*c for c in coords)<s['core_radius']**2
        rho=np.sum(abs(psi)**2,axis=0)
        r,profile,counts=angular_average(rho,axes,edges,center=(0,0,0))
        record=currents_and_mass(psi,axes,s['observation_half_width'],rate)
        peak=np.unravel_index(np.argmax(rho),rho.shape)
        record.update(time=float(saved['time'][0]),core_mass=float(rho[core_mask].sum()*dx**3),
                      peak_density=float(rho.max()),peak_offset=float(np.linalg.norm([axes[j][peak[j]] for j in range(3)])))
        records.append(record); profiles.append(profile); volume_times.append(record['time'])
    history=pd.DataFrame(records)
    for q in ['flux_in','flux_out','interior_sink']:
        history['integrated_'+q]=cumulative_trapezoid(history[q],history.time,initial=0)
    history['continuity_residual']=(history.interior_mass-history.interior_mass.iloc[0]
        -history.integrated_flux_in+history.integrated_flux_out+history.integrated_interior_sink)/m[0]
    if history.loc[history.time >= 0.6*s['duration'], 'peak_offset'].max()>s['core_radius']:
        warnings.warn(f'{case}: density peak leaves the fixed core aperture; inspect peak_offset before interpreting core mass')
    result=dict(case=case,time=times,mass=m,absorbed=lost,balance=(m+lost-m[0])/m[0],
                energy=np.asarray(energy['data']['energy']),momentum=np.asarray(momentum['data']['momentum']),
                history=history,r=r,profiles=np.asarray(profiles),counts=counts,
                volume_times=np.asarray(volume_times),initial_digest=initial_digest)
    target=study/'comparison';target.mkdir(exist_ok=True)
    history.to_csv(target/f'{case}_flux_core.csv',index=False)
    np.savez_compressed(target/f'{case}_radial_profiles.npz',r=r,counts=counts,
                        profiles=result['profiles'],time=result['volume_times'],center=np.zeros(3))
    return result


def components(settings):
    return {'boson': 1, 'proca': 3, 'mixed': 4}[settings['star_type']]

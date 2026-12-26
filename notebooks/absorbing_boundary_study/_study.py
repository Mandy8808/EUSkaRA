"""Shared setup and snapshot analysis for the manual six-soliton comparison.

No simulation runs on import. Production evolution is delegated to EUSkaRA.
"""
from pathlib import Path
import hashlib
import json
import warnings
import numpy as np
import pandas as pd
from scipy.integrate import cumulative_trapezoid

CASES = ('periodic', 'tanh', 'polynomial')

# Exploratory defaults, not a converged production or halo-formation guarantee.
DEFAULTS = dict(radial_interpolation='linear', radial_extrapolation='error',
                seed=20261003, length=80., resolution=160, duration=100.,
                samples=400, volume_every=4, step_factor=0.5, threads=1,
                solitons=6, position_radius=14., min_separation=10.,
                infall_time=40., phase_seed=173, cutoff=10., profile_dr=0.005,
                observation_half_width=22., core_radius=4., radial_max=20.,
                polynomial_width=8., tanh_width=5., strength=1.,
                max_output_gib=12.)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def initial_conditions(settings):
    """
    Generate separated soliton positions, inward velocities, and random phases.
    
    Soliton centres are sampled within a spherical shell, shifted to give zero
    nominal centre of mass for equal masses, and rejected if their pairwise
    separation is below ``min_separation`` or if any centre lies outside
    ``position_radius``.
    
    Velocities are set to ``v_i = -p_i / infall_time``, so that ballistic
    trajectories would reach the origin simultaneously at ``infall_time``.
    Random phases are sampled uniformly from [0, 2*pi).

    Returns
    -------
    p : ndarray
        Soliton positions of shape (solitons, 3).
    v : ndarray
        Inward velocities of shape (solitons, 3).
    phases : ndarray
        Random phases of shape (solitons,).
    """
    rng = np.random.default_rng(settings['seed'])
    for _ in range(20000):
        p = rng.normal(size=(settings['solitons'], 3))

        # mathematical operation to place solitons within a spherical shell
        # p_i -> R u_i p_i/|p_i|
        p *= rng.uniform(0.7, 1., size=(len(p), 1)) * settings['position_radius']/np.linalg.norm(p, axis=1)[:, None]
        
        # Shift solitons to have zero nominal centre of mass:
        # p_i -> p_i - <p>    ->  \sum_i p_i = 0.
        p -= p.mean(axis=0)  
        # Note that for equal isolated masses we have a zero nominal centre of mass.
        # R_{CM} = \frac{\sum_i M p_i}{\sum_i M} = \frac{1}{N}\sum_i p_i = 0.
        
        distances = np.linalg.norm(p[:, None] - p[None, :], axis=-1)
        np.fill_diagonal(distances, np.inf)
        if distances.min() >= settings['min_separation'] and np.linalg.norm(p, axis=1).max() <= settings['position_radius']:
            break
    else:
        raise ValueError('Cannot place separated solitons; enlarge position_radius or reduce min_separation')
    
    # Ballistic trajectories would meet at infall_time; gravity changes this time.
    # v_i = -\frac{p_i}{t_{infall}}
    v = -p/settings['infall_time']

    # Random phases are sampled uniformly from [0, 2*pi).
    phases = np.random.default_rng(settings['phase_seed']).uniform(0, 2*np.pi, len(p))
    return p, v, phases


def prepare(root, output, settings=None):
    """Freeze one shared setup; reject accidental mixing of different experiments."""
    from euskara.backgrounds import RadialProfile
    from euskara.models.validation import validate_models

    settings = dict(DEFAULTS if settings is None else settings)
    settings.setdefault('radial_interpolation', 'linear')
    settings.setdefault('radial_extrapolation', 'error')
    if settings['solitons'] != 6:
        raise ValueError('This comparison is defined for exactly six scalar n=0 solitons')

    # Load the trusted n=0 radial profile for the solitons.
    root, output = Path(root), Path(output)
    path = root / 'profiles/profiles_const_lam_0_n_0_1.npz'
    raw = path.read_bytes()
    if raw.startswith(b'version https://git-lfs'):
        raise FileNotFoundError('Fetch the trusted n=0 radial profile with Git LFS first')   
    with np.load(path, allow_pickle=True) as archive:
        energy, _, radius, field, *_, coupling = archive['arr_0'][0]
    if not np.isclose(coupling, 0):
        raise ValueError('Expected the non-self-interacting ground-state profile')

    # Rescale the radius and field for the simulation.
    radius, field = np.asarray(radius)/np.sqrt(2), np.asarray(field)/np.sqrt(2*np.pi)
    if radius[-1] < settings['cutoff']:
        raise ValueError('Requested cutoff exceeds the supplied radial profile')

    # check the radial nodes of the profile
    significant = field[np.abs(field) > np.max(np.abs(field)) * 1e-7]  # Consider only the significant part of the field
    if np.any(significant > 0) and np.any(significant < 0):
        raise ValueError('Selected profile has a radial node; expected n=0')

    # Interpolate the profile onto the simulation grid.
    radial = RadialProfile(radius, [field], [float(energy)])
    profile = radial.sample(settings['profile_dr'], settings['cutoff'])[0]

    # Set up the initial conditions for the simulation.
    p, v, phase = initial_conditions(settings)
    if np.max(abs(p)) + settings['cutoff'] >= settings['length']/2 - settings['polynomial_width']:
        raise ValueError('Initial profile support reaches the polynomial layer; enlarge the box')
    
    # Construct the model dictionary for the simulation.
    model = {'soliton': [dict(profiles=[profile],
                              dr=[settings['profile_dr']],
                              positions=x.tolist(),
                              velocities=u.tolist(),
                              phases=[float(ph)],
                              alphas=[1.],
                              betas=[float(energy)]) for x, u, ph in zip(p, v, phase)]}
    
    validate_models(model, 1)
    manifest = dict(settings=settings,
                    positions=p.tolist(),
                    velocities=v.tolist(),
                    phases=phase.tolist(),
                    profile_sha256=hashlib.sha256(raw).hexdigest(),
                    profile_index=0,
                    radial_nodes=0)
    manifest['experiment_id'] = fingerprint(manifest)
    
    # Ensure the output directory exists before writing the study manifest.
    output.mkdir(parents=True, exist_ok=True)
    shared = output/'study.json'
    if shared.exists():
        if json.loads(shared.read_text()) != manifest:
            raise ValueError('Existing study has different initial conditions/settings. Use a new STUDY_DIR for all three runs.')
    else:
        with shared.open('x') as f:
            json.dump(manifest, f, indent=2)
    return model, manifest


def configurations(case, output, settings):
    """Generate the evolution, output, and diagnostics configurations for a given case.

    Parameters
    ----------
    case : str
        The simulation case identifier (e.g., 'periodic', 'tanh', 'polynomial').
    output : str or Path
        The root output directory for the simulation results.
    settings : dict
        Dictionary containing simulation settings such as grid length, resolution, duration, etc.

    Returns
    -------
    evolution : EvolutionConfig
        The evolution configuration object for the simulation.
    saving : OutputConfig
        The output configuration object specifying how and where to save simulation data.
    diagnostics : dict
        Dictionary specifying which diagnostics to compute and save during the simulation.
    """
    from euskara import EvolutionConfig
    from euskara.io import OutputConfig, SaveRule

    if case not in CASES:
        raise ValueError(case)
    s = settings

    evolution = EvolutionConfig(gridlength=s['length'], resol=s['resolution'],
                                tmax=s['duration'], step_factor=s['step_factor'], num_threads=s['threads'],
                                Plim=s['cutoff'], rmax=s['cutoff']+1, Boverlap=False,
                                radial_interpolation=s.get('radial_interpolation', 'linear'),
                                radial_extrapolation=s.get('radial_extrapolation', 'error'),
                                absorber_enabled=case != 'periodic', absorber_scheme='symmetric',
                                absorber_profile='wavedm_tanh' if case == 'tanh' else 'polynomial',
                                absorber_width=s['tanh_width'] if case == 'tanh' else s['polynomial_width'],
                                absorber_strength=0. if case == 'periodic' else s['strength'])
    
    diagnostics = dict(Numb_Part=True, Energ=True, Pi=True, Ji=False, Frequency=False)
    
    saving = OutputConfig(address=str(Path(output)/case), format='hdf5',
                          save_number=s['samples'], max_output_bytes=int(s['max_output_gib']*1024**3),
                          rules=[SaveRule('diagnostics', ['Numb_Part', 'Energ', 'Pi'], save_initial=True),
                                 SaveRule('plane', ['rho'], ['xy', 'xz', 'yz'], save_initial=True),
                                 # Full complex fields are essential for currents. Derive density from them.
                                 SaveRule('volume', ['psi'], every=s['volume_every'], save_initial=True)
                                 ]
                        )
    return evolution, saving, diagnostics


def execute(case, root, output, model, manifest):
    """Called only by the explicit simulation cell; never overwrite existing data."""
    import euskara as eu
    from contextlib import redirect_stdout

    output = Path(output)
    evo, saving, diag = configurations(case, output, manifest['settings'])

    # Check if the output directory for this case already exists and contains data.
    if (output/case).exists() and any((output/case).iterdir()):
        raise FileExistsError(f'{output/case} already has data; use the comparison notebook or a new study directory')
    
    with (output/f'{case}.log').open('w') as log, redirect_stdout(log):
        eu.evolve(model, field_components=1, evolution_config=evo,
                  output_config=saving, diagnostics_config=diag)
    
    # Completion markers are written only after successful production evolution.
    (output/case/'study_case.json').write_text(json.dumps(dict(
        experiment_id=manifest['experiment_id'], case=case,
        evolution=evo.to_dict()), indent=2))
    print(f'Completed {case}: {output/case}')


def rate_for(case, axes, settings):
    from euskara.evolution.absorber import polynomial_rate, wavedm_tanh_rate
    if case == 'periodic':
        return np.zeros(tuple(len(a) for a in axes))
    fn = wavedm_tanh_rate if case == 'tanh' else polynomial_rate
    width = settings['tanh_width'] if case == 'tanh' else settings['polynomial_width']
    return fn(*np.meshgrid(*axes, indexing='ij', sparse=True), settings['length'], width, settings['strength'])


def currents_and_mass(psi, axes, half_width, rate):
    """Spectral current, interpolated to six faces of a cell-aligned interior cube.

    Fluxes are positive inward/outward separately. Local sink = integral 2*Gamma*rho.
    The resulting continuity residual is a sampled quadrature check, not the exact ledger.
    """
    if psi.ndim == 3:
        psi = psi[None]
    n = psi.shape[1:]
    dx = np.array([a[1] - a[0] for a in axes])
    if not np.allclose(dx, dx[0]):
        raise ValueError('This study expects an isotropic Cartesian grid')
    
    inside = [np.flatnonzero(abs(a) < half_width) for a in axes]
    if any(len(ids)<2 or ids[0]==0 or ids[-1]==len(a)-1 for ids,a in zip(inside,axes)):
        raise ValueError('Observation cube requires neighbouring cells outside every face')
    
    sl = tuple(slice(ids[0], ids[-1] + 1) for ids in inside)
    rho = np.sum(abs(psi)**2, axis=0)
    result = dict(interior_mass=float(rho[sl].sum()*dx.prod()),
                  interior_sink=float((2*rate[sl]*rho[sl]).sum()*dx.prod()))
    spectrum = np.fft.fftn(psi, axes=(1,2,3))
    
    for axis, name in enumerate('xyz'):
        shape = [1, 1, 1, 1]
        shape[axis+1] = n[axis]
        k = (2*np.pi*np.fft.fftfreq(n[axis], dx[axis])).reshape(shape)
        derivative = np.fft.ifftn(1j*k*spectrum, axes=(1,2,3))
        current = np.sum(np.imag(np.conj(psi) * derivative), axis=0)
        for sign, suffix, idx in [(-1, 'minus', inside[axis][0]), (1, 'plus', inside[axis][-1])]:
            a = list(sl)
            b = list(sl)
            a[axis] = idx
            b[axis] = idx + sign
            normal = sign * 0.5*(current[tuple(a)] + current[tuple(b)])
            result[f'{name}_{suffix}_out']=float(np.maximum(normal, 0).sum() * dx[0]**2)
            result[f'{name}_{suffix}_in']=float(np.maximum(-normal, 0).sum() * dx[0]**2)
    
    result['flux_in'] = sum(v for k,v in result.items() if k.endswith('_in'))
    result['flux_out'] = sum(v for k,v in result.items() if k.endswith('_out'))
    result['surface_half_width'] = float(axes[0][inside[0][-1]] + dx[0]/2)
    return result


def analyse_case(study, case):
    """Read one volume at a time; preserve physical times and fixed analysis centre."""
    from euskara.io import read_output
    from euskara.observables import angular_average
    
    study = Path(study)
    run = study/case

    manifest = json.loads((study/'study.json').read_text())
    s = manifest['settings']

    completion = json.loads((run/'study_case.json').read_text())
    if completion['experiment_id'] != manifest['experiment_id'] or completion['case'] != case:
        raise ValueError('Mismatched study identity')
    
    mass = read_output(run,'save_energies_Numb_Part')
    energy = read_output(run,'save_energies_Energ')
    momentum = read_output(run,'save_energies_Pi')

    # Strict calendars prevent comparing unrelated physical times.
    for saved in [energy,momentum]:
        np.testing.assert_allclose(saved['time'],mass['time'],rtol=0,atol=1e-10)
    
    times = np.asarray(mass['time'])
    m = np.asarray(mass['data']['mass_total'])
    if not np.isclose(times[-1],s['duration']):
        raise ValueError('Run does not reach the requested duration')
    
    ledger = run / 'absorption_history.csv'
    lost = np.zeros_like(m)
    if case!='periodic':
        ledger = pd.read_csv(ledger)
        if ledger.time.iloc[0] > times[0] or ledger.time.iloc[-1] < times[-1] - 1e-9:
            raise ValueError('Incomplete absorption ledger')
        
        lost = np.interp(times,ledger.time,ledger.mass_absorbed_total)
    records = []
    profiles = []
    volume_times = []
    initial_digest = None

    # The configured schedule is deterministic; every selected snapshot is read singly.
    count = sum(i%s['volume_every']==0 or i==s['samples'] for i in range(s['samples']+1))
    for i in range(count):
        saved = read_output(run,'volume_psi',samples=slice(i,i+1))
        if len(saved['time'])!=1:
            raise ValueError(f'Missing volume {i} in {case}')
        psi = saved['data'][0]
        if psi.shape != (1,s['resolution'],s['resolution'],s['resolution']) or not np.isfinite(psi).all():
            raise ValueError('Unexpected complex field shape or nonfinite data')
        
        if i==0:
            initial_digest = hashlib.sha256(np.ascontiguousarray(psi).tobytes()).hexdigest()
            axes = [saved['coordinates'][a] for a in 'xyz']
            rate = rate_for(case, axes, s)
            dx = axes[0][1] - axes[0][0]
            edges = np.linspace(0, s['radial_max'], int(s['radial_max']/dx) + 1)
            coords = np.meshgrid(*axes, indexing='ij', sparse=True)
            core_mask = sum(c*c for c in coords) < s['core_radius']**2
        
        rho = np.sum(abs(psi)**2, axis=0)
        r, profile, counts = angular_average(rho, axes, edges, center=(0, 0, 0))
        
        record = currents_and_mass(psi, axes, s['observation_half_width'], rate)
        peak = np.unravel_index(np.argmax(rho), rho.shape)
        record.update(time=float(saved['time'][0]), core_mass=float(rho[core_mask].sum()*dx**3),
                      peak_density=float(rho.max()), peak_offset=float(np.linalg.norm([axes[j][peak[j]] for j in range(3)])))
        records.append(record)
        profiles.append(profile)
        volume_times.append(record['time'])

    history = pd.DataFrame(records)
    for q in ['flux_in', 'flux_out', 'interior_sink']:
        history['integrated_'+q] = cumulative_trapezoid(history[q], history.time, initial=0)

    # Compute the continuity residual for the core mass balance
    history['continuity_residual'] = (history.interior_mass - history.interior_mass.iloc[0]
                                      - history.integrated_flux_in + history.integrated_flux_out
                                      + history.integrated_interior_sink)/m[0]
    if history.loc[history.time >= 0.6*s['duration'], 'peak_offset'].max()>s['core_radius']:
        warnings.warn(f'{case}: density peak leaves the fixed core aperture; inspect peak_offset before interpreting core mass')
    
    result = dict(case=case, time=times, mass=m, absorbed=lost, balance=(m + lost-m[0])/m[0],
                  energy=np.asarray(energy['data']['energy']),
                  momentum=np.asarray(momentum['data']['momentum']),
                  history=history, r=r, profiles=np.asarray(profiles), counts=counts,
                  volume_times=np.asarray(volume_times), initial_digest=initial_digest)
    
    target = study/'comparison'
    target.mkdir(exist_ok=True)
    history.to_csv(target/f'{case}_flux_core.csv', index=False)
    np.savez_compressed(target/f'{case}_radial_profiles.npz', r=r, counts=counts,
                        profiles=result['profiles'],
                        time=result['volume_times'],
                        center=np.zeros(3))
    return result

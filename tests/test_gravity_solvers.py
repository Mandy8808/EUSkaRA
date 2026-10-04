"""Physical normalization, VGF quadrature and evolution integration."""
import json
import numpy as np
import pytest
from scipy.special import erf
import euskera
from euskera.evolution.gravity import GravityGrid, build_potential_solver
from euskera.evolution.potential import Upotential
from euskera.io import estimate_resources


def gaussian_case(n, length=12.):
    grid = GravityGrid(n, length)
    x = (np.arange(n)-n//2)*grid.spacing
    r = np.sqrt(x[:, None, None]**2+x[None, :, None]**2+x[None, None, :]**2)
    rho = np.exp(-r*r/2)/(2*np.pi)**1.5
    phi = -np.divide(erf(r/np.sqrt(2)), r,
                     out=np.full_like(r, np.sqrt(2/np.pi)), where=r != 0)
    return grid, rho, phi


def test_vgf_gaussian_normalization_and_convergence():
    errors = []
    for n in (12, 20):
        grid, rho, exact = gaussian_case(n)
        phi = build_potential_solver(grid, boundary='isolated', method='vgf').solve(rho)
        errors.append(np.max(abs(phi-exact)))
        # Check the entire cube, not only its central region.
        assert np.all(phi < 0)
    assert errors[1] < 1e-7
    assert errors[1] < errors[0]/1000


def test_vgf_matches_full_4n_operator_and_owns_output():
    # Independent direct evaluation of the original 4N Fourier quadrature.
    grid = GravityGrid(5, 3.)
    n, m = grid.resolution, 4*grid.resolution
    solver = build_potential_solver(grid, boundary='isolated')
    rho = np.random.default_rng(4).random(grid.shape)
    padded = np.zeros((m,)*3)
    padded[:n, :n, :n] = rho
    k = 2*np.pi*np.fft.fftfreq(m, d=grid.spacing)
    kr = 2*np.pi*np.fft.rfftfreq(m, d=grid.spacing)
    q = np.sqrt(k[:, None, None]**2+k[None, :, None]**2+kr[None, None, :]**2)
    R = 1.8*grid.length
    multiplier = -2*np.pi*R**2*np.sinc(R*q/(2*np.pi))**2
    expected = np.fft.irfftn(multiplier*np.fft.rfftn(padded), s=(m,)*3,
                            axes=(0, 1, 2))[:n, :n, :n]
    first = solver.solve(rho)
    np.testing.assert_allclose(first, expected, atol=2e-14, rtol=2e-14)
    saved = first.copy()
    np.testing.assert_allclose(solver.solve(np.zeros_like(rho)), 0, atol=1e-15)
    np.testing.assert_array_equal(first, saved)


def test_vgf_translation_and_length_scaling():
    grid = GravityGrid(8, 4.)
    solver = build_potential_solver(grid, boundary='isolated')
    rho = np.zeros(grid.shape)
    rho[2, 3, 3] = 1
    a = solver.solve(rho)
    shifted = np.zeros_like(rho)
    shifted[3, 3, 3] = 1
    b = solver.solve(shifted)
    np.testing.assert_allclose(b[1:], a[:-1], atol=1e-14)
    larger = build_potential_solver(GravityGrid(8, 8.), boundary='isolated').solve(rho)
    np.testing.assert_allclose(larger, 4*a, atol=1e-14)


def test_periodic_plane_wave_and_uniform_density():
    grid = GravityGrid(9, 5.)
    x = np.arange(9)*grid.spacing
    rho = np.broadcast_to(2+np.cos(2*np.pi*x[:, None, None]/5), grid.shape).copy()
    solver = build_potential_solver(grid)
    exact = -4*np.pi/(2*np.pi/5)**2*(rho-2)
    np.testing.assert_allclose(solver.solve(rho), exact, atol=2e-14)
    np.testing.assert_allclose(solver.solve(np.ones(grid.shape)), 0, atol=1e-14)


def test_adapter_component_density_and_external_potential():
    grid = GravityGrid(6, 3.)
    rho_i = np.random.default_rng(3).random((2,)+grid.shape)
    solver = build_potential_solver(grid, boundary='isolated')
    distance = np.ones(grid.shape)*2
    distance[0, 0, 0] = 0
    phi, rho = Upotential(2, rho_i, distance, np.zeros((6, 6, 4)), 1,
                         cmass=3, resol=6, obj=solver)
    external = np.full(grid.shape, -1.5)
    external[0, 0, 0] = 0
    np.testing.assert_array_equal(rho, rho_i.sum(axis=0))
    np.testing.assert_allclose(phi, solver.solve(rho)+external)


@pytest.mark.parametrize('backend', ['numpy', 'pyfftw'])
@pytest.mark.parametrize('n', [5, 12])
def test_vgf_backends(backend, n):
    if backend == 'pyfftw':
        pytest.importorskip('pyfftw')
    grid, rho, _ = gaussian_case(n)
    expected = build_potential_solver(grid, boundary='isolated', backend='numpy').solve(rho)
    solver = build_potential_solver(grid, boundary='isolated', backend=backend)
    saved_kernel = solver.kernel_fft.copy()
    np.testing.assert_allclose(solver.solve(rho), expected, atol=2e-14)
    # Later transforms may reuse FFTW outputs but not the returned potential.
    first = solver.solve(rho)
    solver.solve(2*rho)
    np.testing.assert_allclose(first, expected, atol=2e-14)
    np.testing.assert_array_equal(solver.kernel_fft, saved_kernel)


def test_vgf_auto_fallback_and_explicit_missing_fftw(monkeypatch):
    import sys
    grid, rho, _ = gaussian_case(5)
    expected = build_potential_solver(grid, boundary='isolated', backend='numpy').solve(rho)
    monkeypatch.setitem(sys.modules, 'pyfftw', None)
    solver = build_potential_solver(grid, boundary='isolated', backend='auto')
    assert solver.backend == 'numpy'
    np.testing.assert_array_equal(solver.solve(rho), expected)
    with pytest.raises(ImportError, match='optional pyfftw'):
        build_potential_solver(grid, boundary='isolated', backend='pyfftw')


@pytest.mark.parametrize('backend', ['auto', 'pyfftw'])
def test_vgf_fftw_preparation_and_plan_lifetime(monkeypatch, backend):
    """All transforms use FFTW, release 4N storage and reuse the 2N plans."""
    import weakref
    fftw = pytest.importorskip('pyfftw')
    grid, rho, _ = gaussian_case(5)
    expected = build_potential_solver(grid, boundary='isolated', backend='numpy').solve(rho)
    original_forward = fftw.builders.rfftn
    original_inverse = fftw.builders.irfftn
    calls = []
    temporary_arrays = []

    def record_forward(*args, **kwargs):
        plan = original_forward(*args, **kwargs)
        calls.append(('forward', plan.input_array.shape, kwargs.get('planner_effort')))
        return plan

    def record_inverse(*args, **kwargs):
        plan = original_inverse(*args, **kwargs)
        shape = plan.output_array.shape
        calls.append(('inverse', shape, kwargs.get('planner_effort')))
        if shape == (20,)*3:
            temporary_arrays.extend([weakref.ref(plan.input_array), weakref.ref(plan.output_array)])
        return plan

    def unexpected_numpy_fft(*args, **kwargs):
        pytest.fail('NumPy FFT used with a selected FFTW backend')

    monkeypatch.setattr(fftw.builders, 'rfftn', record_forward)
    monkeypatch.setattr(fftw.builders, 'irfftn', record_inverse)
    monkeypatch.setattr(np.fft, 'rfftn', unexpected_numpy_fft)
    monkeypatch.setattr(np.fft, 'irfftn', unexpected_numpy_fft)
    solver = build_potential_solver(grid, boundary='isolated', backend=backend)
    assert solver.backend == 'pyfftw'
    assert calls == [('inverse', (20,)*3, 'FFTW_ESTIMATE'),
                     ('forward', (10,)*3, None), ('inverse', (10,)*3, None)]
    assert temporary_arrays and all(ref() is None for ref in temporary_arrays)
    for scale in (1., 2., .5):
        np.testing.assert_allclose(solver.solve(scale*rho), scale*expected, atol=2e-14)
    assert len(calls) == 3  # No new plans during updates.


@pytest.mark.parametrize('scheme', [None, 'symmetric', 'post_step'])
@pytest.mark.filterwarnings('ignore:Absorbing transition')
def test_saved_vgf_potential_matches_evolved_density(tmp_path, scheme):
    cfg = euskera.EvolutionConfig(resol=6, gridlength=4, tmax=.04,
        potential_boundary='isolated', potential_solver='vgf', cmass=.1,
        absorber_enabled=scheme is not None, absorber_width=1.5 if scheme else None,
        absorber_strength=.4, absorber_scheme=scheme or 'symmetric')
    euskera.evolve({'gaussian_function': [{'positions_gaussiana': [0., 0., 0.],
        'sigma': [.5, .5, .5], 'amplitude': 1.}]}, evolution_config=cfg,
        output_config=euskera.OutputConfig(address=str(tmp_path), save_number=2,
            rules=[euskera.SaveRule('volume', ['rho', 'phi', 'psi'])]),
        diagnostics_config=euskera.DiagnosticsConfig(Numb_Part=True, Energ=True))
    density = euskera.read_output(tmp_path, 'volume_rho')['data']
    potential = euskera.read_output(tmp_path, 'volume_phi')['data']
    fields = euskera.read_output(tmp_path, 'volume_psi')['data']
    solver = build_potential_solver(GravityGrid(6, 4.), boundary='isolated')
    x = (np.arange(6)-3+.5)*4/6
    r = np.sqrt(x[:, None, None]**2+x[None, :, None]**2+x[None, None, :]**2)
    ext = np.divide(-.1, r, out=np.zeros_like(r), where=r != 0)
    for rho, phi, psi in zip(density, potential, fields):
        np.testing.assert_allclose(rho, np.sum(abs(psi)**2, axis=0), atol=1e-12)
        np.testing.assert_allclose(phi, solver.solve(rho)+ext, atol=1e-12)
    meta = json.loads((tmp_path/'run_metadata.json').read_text())
    assert meta['evolution']['potential_solver'] == 'vgf'
    if scheme is not None:
        assert meta['absorption']['gravity_boundary'] == meta['evolution']['potential_boundary'] == 'isolated'


def test_isolated_memory_budget_includes_preparation():
    periodic = estimate_resources({'resol': 32})
    isolated = estimate_resources({'resol': 32, 'potential_boundary': 'isolated'})
    assert isolated.working_memory_bytes > periodic.working_memory_bytes + 16*(128**3)


def test_vgf_memory_budget_rejects_before_model_allocation(tmp_path, monkeypatch):
    periodic = estimate_resources({'resol': 16})
    monkeypatch.setattr(euskera.Models, 'call_model',
                        lambda *a, **k: pytest.fail('model allocated before memory check'))
    with pytest.raises(ValueError, match='max_memory_bytes'):
        euskera.evolve({'gaussian_function': [{'positions_gaussiana': [0., 0., 0.],
            'sigma': [1., 1., 1.], 'amplitude': 1.}]},
            simulation_parameters_update={'resol': 16, 'potential_boundary': 'isolated',
                                          'potential_solver': 'vgf'},
            output_config=euskera.OutputConfig(address=str(tmp_path/'run'),
                max_memory_bytes=periodic.working_memory_bytes+1))
    assert not (tmp_path/'run').exists()


@pytest.mark.parametrize('kwargs', [dict(potential_boundary='invalid'),
    dict(potential_boundary='isolated', potential_solver='periodic'),
    dict(potential_solver='james'), dict(potential_backend='invalid')])
def test_invalid_solver_selection(kwargs):
    with pytest.raises(ValueError):
        euskera.EvolutionConfig(**kwargs)


@pytest.mark.parametrize('backend', ['numpy', 'pyfftw'])
@pytest.mark.parametrize('n', [5, 6])
def test_periodic_legacy_plans_and_prepared_solver_compatibility(monkeypatch, backend, n):
    """Both entry points retain supplied k², plan reuse and return contracts."""
    from euskera.evolution import potential
    from euskera.core.grids import KGrid, RealGrid
    if backend == 'pyfftw':
        fftw = pytest.importorskip('pyfftw')
    monkeypatch.setattr(potential, 'pyfftwOpt', backend == 'pyfftw')
    grid = GravityGrid(n, 4.)
    _, k2 = KGrid(gridlength=grid.length, resol=n, realspace=True)
    _, distance = RealGrid(gridlength=grid.length, resol=n)
    rho_i = np.random.default_rng(7).random((2,)+grid.shape)
    saved_density = rho_i.copy()
    phi, rho, plans = Upotential(2, rho_i, distance, k2, 1, resol=n)
    phi = phi.copy()  # Legacy FFTW outputs may alias their plans.
    solver = build_potential_solver(grid, backend=backend)
    prepared = solver.solve(rho)
    np.testing.assert_array_equal(prepared, phi)
    initial_plans = solver.plans

    # Both paths are prepared: a subsequent update must not build new plans.
    if backend == 'pyfftw':
        def unexpected_plan(*args, **kwargs):
            pytest.fail('cached FFTW plan was rebuilt')
        monkeypatch.setattr(fftw.builders, 'rfftn', unexpected_plan)
        monkeypatch.setattr(fftw.builders, 'irfftn', unexpected_plan)
    else:
        assert plans == (None, None)

    result = Upotential(2, rho_i, distance, 2*k2, 1, resol=n, obj=plans, cmass=.3)
    assert len(result) == 2
    external = np.divide(-.3, distance, out=np.zeros_like(distance), where=distance != 0)
    np.testing.assert_allclose(result[0], .5*phi+external, atol=1e-14)
    np.testing.assert_array_equal(result[1], rho)
    np.testing.assert_array_equal(rho_i, saved_density)
    np.testing.assert_allclose(solver.solve(2*rho), 2*phi, atol=1e-14)
    assert all(a is b for a, b in zip(initial_plans, solver.plans))
    np.testing.assert_array_equal(prepared, phi)  # Owned result survives reuse.

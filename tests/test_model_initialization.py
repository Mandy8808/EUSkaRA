"""Allocation ownership, backend choice and direct radial-model shape contracts."""

import importlib

import numpy as np
import pytest

from euskara.models import Soli_Model, ell_Model, proca_Model, Gaussiana_Model


@pytest.mark.parametrize('model_class', [Soli_Model, ell_Model, proca_Model, Gaussiana_Model])
@pytest.mark.parametrize('backend', ['numpy', 'pyfftw'])
def test_model_allocation_owns_zero_buffers_and_preserves_backend(monkeypatch, model_class, backend):
    module = importlib.import_module(model_class.__module__)
    model = model_class({})
    model.pyfftwOpt = backend == 'pyfftw'
    if model.pyfftwOpt:
        fftw = pytest.importorskip('pyfftw')
    else:
        # NumPy fallback must not even request the optional FFTW allocator.
        class UnavailableFFTW:
            @property
            def zeros_aligned(self):
                raise AssertionError('NumPy allocation requested pyFFTW')
        monkeypatch.setattr(module, 'pyfftw', UnavailableFFTW(), raising=False)

    for components, shape in [(None, (4, 4, 4)), (3, (3, 4, 4, 4))]:
        first = model.initialize_wavefunction(4, components)
        assert first.shape == shape
        assert first.dtype == np.complex128
        np.testing.assert_array_equal(first, np.zeros(shape))
        if model.pyfftwOpt:
            assert fftw.is_byte_aligned(first)
        first[...] = 2 + 3j
        second = model.initialize_wavefunction(4, components)
        assert not np.shares_memory(first, second)
        np.testing.assert_array_equal(second, np.zeros(shape))


@pytest.mark.parametrize('model_class', [Soli_Model, ell_Model, proca_Model])
@pytest.mark.parametrize('name,value,expected', [
    ('positions', [[0., 0.]], 3),
    ('betas', [[1.]], 2),
])
def test_direct_radial_shape_checks_preserve_partial_inputs_and_errors(model_class, name, value, expected):
    # These direct methods check shapes only; complete validation lives in the registry.
    model = model_class({})
    model.validate_parameters(2)
    model.parameters_mod[name] = value
    message = f"Parameter '{name}' must have {expected} elements, but got {len(value[0])}."
    with pytest.raises(ValueError) as error:
        model.validate_parameters(2)
    assert str(error.value) == message


@pytest.fixture(params=['soliton', 'ell_boson', 'proca', 'gaussian_function'])
def model_input_case(request):
    from euskara.models import Models
    from euskara.evolution import EvolutionConfig

    name = request.param
    components = 3 if name in ('ell_boson', 'proca') else 1
    if name == 'gaussian_function':
        config = dict(positions_gaussiana=[.2, -.1, .3], sigma=[.8, 1., 1.2], amplitude=.7)
    else:
        profile = np.exp(-np.linspace(0, 8, 81)**2)
        config = dict(positions=[.2, -.1, .3], velocities=[.1, .2, -.1], phases=[.4],
                      alphas=[1.3], dr=[.1], profiles=[profile]*components, betas=[1.]*components)
        if name == 'ell_boson':
            config['ell'] = [1]
        elif name == 'proca':
            config['polarization'] = ['radial']
    model = Models(**{name: [config]}).model[name]
    model.pyfftwOpt = False
    settings = EvolutionConfig(resol=4, gridlength=4., num_threads=1,
                               Boverlap=False, Plim=2., rmax=3.).to_dict()
    return model, components, settings


def test_models_create_cell_centered_grid_and_reuse_wave_without_rebuilding(model_input_case, monkeypatch):
    from euskara.core import grids

    model, components, settings = model_input_case
    grid, contribution, _ = model.apply(components, settings)
    axis = np.array([-1.5, -.5, .5, 1.5])
    for coordinate, shape in zip(grid[:3], [(4, 1, 1), (1, 4, 1), (1, 1, 4)]):
        assert coordinate.shape == shape
        np.testing.assert_array_equal(coordinate.ravel(), axis)
    np.testing.assert_allclose(grid[3], np.sqrt(sum(coordinate**2 for coordinate in grid[:3])))
    assert contribution.shape == (components, 4, 4, 4)
    assert contribution.dtype == np.complex128
    grid_before = [coordinate.copy() for coordinate in grid]
    initial = np.full_like(contribution, .2 - .3j)
    expected = contribution + initial
    allocate = model.initialize_wavefunction

    def scratch_only(resol, field_components=None):
        assert field_components is None, 'composition must reuse the component wave'
        return allocate(resol)

    def no_grid(**kwargs):
        raise AssertionError('composition must reuse the supplied grid')

    monkeypatch.setattr(model, 'initialize_wavefunction', scratch_only)
    monkeypatch.setattr(grids, 'RealGrid', no_grid)
    reused_grid, combined, density = model.apply(components, settings, grid_data=grid, psi=initial)
    assert reused_grid is grid
    assert combined is initial
    np.testing.assert_allclose(combined, expected, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(density, abs(expected)**2, rtol=1e-12, atol=1e-12)
    for actual, before in zip(grid, grid_before):
        np.testing.assert_array_equal(actual, before)


@pytest.mark.parametrize('missing', ['grid', 'wave'])
def test_models_reject_incomplete_reuse_before_grid_allocation_or_thread_changes(model_input_case, monkeypatch, missing):
    import numexpr
    from numba import get_num_threads
    from euskara.core import grids

    model, components, settings = model_input_case
    threads_before = (numexpr.get_num_threads(), get_num_threads())

    def no_allocation(*args, **kwargs):
        raise AssertionError('incomplete reuse must be rejected before allocation')

    monkeypatch.setattr(model, 'initialize_wavefunction', no_allocation)
    monkeypatch.setattr(grids, 'RealGrid', no_allocation)
    kwargs = {'psi': np.zeros((components, 4, 4, 4), dtype=complex)} if missing == 'grid' else {'grid_data': []}
    with pytest.raises(ValueError, match='psi and grid arrays must be both provided or both None'):
        model.apply(components, settings, **kwargs)
    assert (numexpr.get_num_threads(), get_num_threads()) == threads_before

"""FFT normalization, component independence and reuse across backends."""
import numpy as np
import pytest
from euskara.evolution.fft_backend import ComplexFFT, RealFFT


@pytest.mark.parametrize('backend', ['numpy', 'pyfftw'])
def test_complex_fft_roundtrip_and_reuse(backend):
    if backend == 'pyfftw':
        pytest.importorskip('pyfftw')
    rng = np.random.default_rng(7)
    wave = rng.normal(size=(2, 5, 5, 5)) + 1j*rng.normal(size=(2, 5, 5, 5))
    fft = ComplexFFT(wave, backend=backend)
    forward, inverse = fft.forward, fft.inverse
    for scale in [1., .3]:
        expected = wave*scale
        spectrum = forward(expected)
        np.testing.assert_allclose(spectrum, np.fft.fftn(expected, axes=(1, 2, 3)), atol=1e-12)
        np.testing.assert_allclose(inverse(spectrum), expected, atol=1e-12)
        assert fft.forward is forward and fft.inverse is inverse


@pytest.mark.parametrize('backend', ['numpy', 'pyfftw'])
def test_real_fft_odd_grid_roundtrip(backend):
    if backend == 'pyfftw':
        pytest.importorskip('pyfftw')
    density = np.random.default_rng(9).random((5, 5, 5))
    fft = RealFFT(density.shape, backend=backend)
    for scale in [1., 2.]:
        np.testing.assert_allclose(fft.inverse(fft.forward(density*scale)), density*scale, atol=1e-12)


@pytest.mark.parametrize('boundary', ['periodic', 'isolated'])
@pytest.mark.parametrize('scheme', [None, 'symmetric', 'post_step'])
def test_evolution_backends_agree(tmp_path, monkeypatch, boundary, scheme):
    fftw = pytest.importorskip('pyfftw')
    import importlib
    import euskara
    from euskara.evolution.integrators import pkp, absorbing
    coordinator = importlib.import_module('euskara.evolution.evolve')
    results = []
    for backend in ['numpy', 'pyfftw']:
        monkeypatch.setattr(pkp, 'pyfftwOpt', backend == 'pyfftw')
        monkeypatch.setattr(absorbing, 'pyfftw', fftw if backend == 'pyfftw' else None)
        monkeypatch.setattr(coordinator, 'pyfftwOpt', backend == 'pyfftw')
        path = tmp_path/backend
        config = euskara.EvolutionConfig(
            resol=6, gridlength=6., tmax=.08, potential_boundary=boundary,
            potential_backend=backend, lambda_value=.2,
            absorber_enabled=scheme is not None, absorber_scheme=scheme or 'symmetric',
            absorber_width=1.5, absorber_strength=.4, absorber_min_width_cells=None,
        )
        euskara.evolve(
            {'gaussian_function': [{'positions_gaussiana': [.2, 0., 0.],
                                   'sigma': [.8, .9, 1.], 'amplitude': 1.}]},
            evolution_config=config,
            output_config=euskara.OutputConfig(address=str(path), save_number=2,
                rules=[euskara.SaveRule('volume', ['psi', 'rho', 'phi']),
                       euskara.SaveRule('diagnostics', ['Numb_Part', 'Energ', 'Pi'])]),
            diagnostics_config={'Pi': True},
        )
        outputs = [euskara.read_output(path, name) for name in
                   ['volume_psi', 'volume_rho', 'volume_phi', 'save_energies_Energ',
                    'save_energies_Numb_Part', 'save_energies_Pi']]
        results.append(outputs)
    for left, right in zip(*results):
        np.testing.assert_allclose(left['time'], right['time'], atol=1e-14)
        if isinstance(left['data'], dict):
            for key in left['data']:
                np.testing.assert_allclose(left['data'][key], right['data'][key], atol=1e-11, rtol=1e-11)
        else:
            np.testing.assert_allclose(left['data'], right['data'], atol=1e-11, rtol=1e-11)

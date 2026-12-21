"""Classic and selective formats share coordinates, times and diagnostic values."""
import json
from pathlib import Path

import h5py
import numpy as np
import pytest
import euskara
from euskara.observables.analysis import signal_spectrum
from euskara.io import (read_output, available_outputs, read_run_parameters, read_grid,
                       align_outputs, OutputConfig, SaveRule)

MODEL = {'gaussian_function': [{'positions_gaussiana': [0., 0., 0.],
                                'sigma': [1., 1., 1.], 'amplitude': 1.}]}


@pytest.mark.parametrize("fmt", ["npz", "hdf5"])
def test_frequency_diagnostic_records_complex_probe_for_analysis(tmp_path, fmt):
    path = tmp_path / "probe"
    output = OutputConfig(address=str(path), format=fmt, save_number=12, rules=[
        SaveRule("line", ["psi"], ["x"]),
        SaveRule("diagnostics", ["Frequency"]),
    ])
    euskara.evolve(MODEL, evolution_config={"resol": 5, "gridlength": 4., "tmax": .12},
                   output_config=output, diagnostics_config=euskara.DiagnosticsConfig(Frequency=True))
    probe = read_output(path, "save_energies_Frequency")
    line = read_output(path, "line_x_psi")
    samples = probe["data"]["frequency_samples"]
    assert samples.shape == (13, 1) and np.iscomplexobj(samples)
    np.testing.assert_allclose(probe["time"], line["time"])
    # A centred Gaussian on an odd grid peaks at the central cell.
    np.testing.assert_allclose(samples[:, 0], line["data"][:, 0, 2])
    spectrum = signal_spectrum(probe["time"], samples[:, 0], complex_phase=True)
    assert np.isfinite(spectrum["phase_omega"])
    assert np.isfinite(spectrum["peak_omega"])


def test_run_parameters_preserve_text_literals_and_prefer_json(tmp_path):
    assert read_run_parameters(tmp_path) == {}
    (tmp_path / 'parameters.txt').write_text(
        'lambda_value >>> 0.5\nresol >>> 8\ncustom >>> [1, 2]\n')
    parameters = read_run_parameters(tmp_path)
    assert parameters == {'lambda_value': .5, 'resol': 8, 'custom': [1, 2]}
    assert parameters.get('unknown') is None
    (tmp_path / 'run_metadata.json').write_text(json.dumps({
        'evolution': {'lambda_value': .25, 'resol': 16},
        'output': {'data_save': {'save_rho': True}},
        'diagnostics': {'Pi': False}}))
    assert read_run_parameters(tmp_path) == {
        'lambda_value': .25, 'resol': 16, 'save_rho': True, 'Pi': False}


@pytest.mark.parametrize('fmt', ['npz', 'hdf5'])
def test_classic_matches_selective_including_diagnostics_and_aliases(tmp_path, fmt):
    for mode in ['classic', 'selective']:
        config = OutputConfig(address=str(tmp_path / mode), format=fmt, save_number=2,
            data_save={'save_plane_rho': True, 'save_rho': True},
            rules=None if mode == 'classic' else [SaveRule('volume', ['rho']),
                SaveRule('plane', ['rho'], ['xy']), SaveRule('line', ['rho', 'psi', 'phi'], ['x']),
                SaveRule('diagnostics', ['Numb_Part', 'Energ', 'Pi', 'Frequency'])])
        euskara.evolve(MODEL, evolution_config={'resol': 5, 'gridlength': 4., 'tmax': .02},
                       output_config=config, diagnostics_config={'Pi': True, 'Frequency': True})
    names = ['volume_rho', 'plane_xy_rho', 'line_x_rho', 'line_x_psi',
             'save_energies_Numb_Part', 'save_energies_Energ', 'save_energies_Pi', 'save_energies_Frequency']
    for name in names:
        classic = read_output(tmp_path/'classic', name, last=2)
        selected = read_output(tmp_path/'selective', name, last=2)
        np.testing.assert_allclose(classic['time'], [.01, .02])
        np.testing.assert_array_equal(classic['snapshot_index'], [1, 2])
        assert classic['axes'] == selected['axes']
        if isinstance(classic['data'], dict):
            for k in classic['data']:
                np.testing.assert_allclose(classic['data'][k], selected['data'][k])
        else:
            np.testing.assert_allclose(classic['data'], selected['data'])
        for axis in classic['coordinates']:
            np.testing.assert_allclose(classic['coordinates'][axis], selected['coordinates'][axis])
    alias = read_output(tmp_path/'selective', 'save_line_psi')
    np.testing.assert_allclose(alias['data'], read_output(tmp_path/'classic', 'line_x_psi')['data'])


@pytest.mark.parametrize('fmt', ['npz', 'hdf5'])
def test_legacy_reader_only_touches_requested_samples_and_reconstructs_times(tmp_path, fmt):
    (tmp_path/'parameters.txt').write_text('tmax >>> 2.0\nsave_number >>> 10\nformat >>> '+fmt+'\n')
    # Unselected indices deliberately have no payload.
    if fmt == 'npz':
        np.savez(tmp_path/'end_save_line_rho.npz', snapshot_index=[0, 5, 10],
                 save_line_rho10=np.arange(3))
        np.savez(tmp_path/'end_grid.npz', **{a: np.arange(3) for a in 'xyz'})
    else:
        with h5py.File(tmp_path/'end_save_line_rho.hdf5', 'w') as f:
            f['snapshot_index'] = [0, 5, 10]
            f['save_line_rho_10'] = np.arange(3)
        with h5py.File(tmp_path/'end_grid.hdf5', 'w') as f:
            for a in 'xyz': f[a] = np.arange(3)
    result = read_output(tmp_path, 'line_x_rho', last=1)
    np.testing.assert_array_equal(result['time'], [2.])
    assert result['time_source'] == 'reconstructed_legacy'
    np.testing.assert_array_equal(result['data'], [np.arange(3)])
    assert read_output(tmp_path, 'line_x_rho', samples=slice(0, 0))['data'].size == 0
    with pytest.raises(ValueError): read_output(tmp_path, 'line_x_rho', last=0)


def test_selective_manifest_does_not_fall_back_to_stale_classic_output(tmp_path):
    (tmp_path/'output_manifest.json').write_text(json.dumps({'streams': {}}))
    np.savez(tmp_path/'end_save_line_rho.npz', save_line_rho0=np.ones(2))
    assert available_outputs(tmp_path) == {}
    with pytest.raises(KeyError): read_output(tmp_path, 'line_x_rho')


def test_alignment_uses_ids_and_checks_times():
    def stream(ids, times):
        return {'snapshot_index': np.array(ids), 'time': np.array(times), 'data': np.array(ids)*10}
    a, b = align_outputs(stream([0, 2, 4], [0., .2, .4]), stream([3, 4], [.3, .4]))
    np.testing.assert_array_equal(a['data'], b['data'])
    np.testing.assert_array_equal(a['snapshot_index'], [4])
    with pytest.raises(ValueError, match='inconsistent'):
        align_outputs(stream([4], [.4]), stream([4], [.5]))
    with pytest.raises(ValueError, match='no common'):
        align_outputs(stream([0], [0.]), stream([4], [.4]))


@pytest.mark.parametrize('fmt', ['npz', 'hdf5'])
@pytest.mark.parametrize('selective', [False, True])
def test_video_loader_uses_common_reader_without_ffmpeg(tmp_path, fmt, selective):
    import matplotlib.pyplot as plt
    from euskara.visualization.video_make import Visualization
    output = OutputConfig(address=str(tmp_path), format=fmt, save_number=2,
                          data_save={'save_plane_rho': True},
                          rules=[SaveRule('line', ['rho'], ['x']), SaveRule('plane', ['rho'], ['xy'])]
                          if selective else None)
    euskara.evolve(MODEL, evolution_config={'resol': 4, 'gridlength': 4., 'tmax': .02}, output_config=output)
    fig = plt.subplots()
    try:
        grid, line, plane = Visualization(tmp_path, fig).extDataSave('save_line_rho', 'save_plane_rho')
        np.testing.assert_allclose(line['time'], [0., .01, .02])
        np.testing.assert_allclose(plane['time'], line['time'])
        assert line['save_line_rho2'].shape == (4,)
        assert plane['save_plane_rho2'].shape == (4, 4)
        if fmt == 'hdf5':
            _, explicit_line, _ = Visualization(tmp_path, fig).extDataSave(
                'save_line_rho', namegrid='end_grid.hdf5', format='.hdf5')
            np.testing.assert_allclose(explicit_line['time'], line['time'])
    finally:
        plt.close(fig[0])


@pytest.mark.parametrize('fmt', ['npz', 'hdf5'])
@pytest.mark.parametrize('selective', [False, True])
def test_simulation_analysis_helper_reads_classic_and_selective_outputs(tmp_path, fmt, selective):
    """Exercise shared analysis without executing a research notebook."""
    import importlib.util
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "simulation_notebook_common", root / "notebooks/simulations/_common.py")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    address = tmp_path / ("experiment_selective" if selective else "experiment")
    output = OutputConfig(
        address=str(address), format=fmt, save_number=2,
        data_save={"save_plane_rho": True},
        rules=[SaveRule("plane", ["rho"], ["xy"]),
               SaveRule("volume", ["rho"]),
               SaveRule("diagnostics", ["Numb_Part", "Energ"])] if selective else None)
    euskara.evolve(MODEL, evolution_config={"resol": 5, "gridlength": 4., "tmax": .02},
                   output_config=output)
    analysis = helper.load_diagnostics(address)
    assert analysis["address"] == address
    np.testing.assert_allclose(analysis["Numb_Part"]["time"], [0., .01, .02])
    assert analysis["Numb_Part"]["data"]["mass_components"].shape == (3, 1)
    assert ("volume_rho" in analysis["available"]) == selective
    plane = read_output(address, "plane_xy_rho", last=1)
    assert plane["data"].shape == (1, 5, 5)


def test_ambiguous_classic_formats_are_rejected(tmp_path):
    np.savez(tmp_path/'end_save_line_rho.npz', save_line_rho0=np.ones(2))
    with h5py.File(tmp_path/'end_save_line_rho.hdf5', 'w') as f:
        f['save_line_rho_0'] = np.ones(2)
    with pytest.raises(ValueError, match='Ambiguous'):
        available_outputs(tmp_path)

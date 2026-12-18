"""Read selections must not touch unselected volume payloads."""
import json
import h5py
import numpy as np
import pytest
from euskara.io import read_output


def make_archive(path, fmt, *, diagnostics=False, times=True):
    name = 'save_energies_Energ' if diagnostics else 'volume_rho'
    metadata = dict(geometry='diagnostics' if diagnostics else 'volume',
                    variable='Energ' if diagnostics else 'rho',
                    axes=[] if diagnostics else list('xyz'), format=fmt)
    (path/'output_manifest.json').write_text(json.dumps({'streams': {name: metadata}}))
    # Unselected payloads 0, 3, 9 are deliberately absent: accessing them fails.
    meta = {'snapshot_index': np.array([0, 3, 9, 12, 15])}
    if times: meta['time'] = np.array([0., .1, .4, .8, 1.])
    if fmt == 'npz':
        payload = {}
        for i in [12, 15]:
            if diagnostics:
                value = np.empty(1, dtype=object)
                value[0] = float(i)
            else:
                value = np.full((2, 2, 2), i)
            payload[f'{name}{i}'] = value
        np.savez(path/f'end_{name}.npz', **meta, **payload)
        np.savez(path/'end_grid.npz', **{a: np.arange(2) for a in 'xyz'})
    else:
        with h5py.File(path/f'end_{name}.hdf5', 'w') as f:
            for k, v in meta.items(): f[k] = v
            for i in [12, 15]:
                if diagnostics:
                    f.create_group(f'{name}_{i}')['energy'] = float(i)
                else: f[f'{name}_{i}'] = np.full((2, 2, 2), i)
        with h5py.File(path/'end_grid.hdf5', 'w') as f:
            for a in 'xyz': f[a] = np.arange(2)
    return name


@pytest.mark.parametrize('fmt', ['npz', 'hdf5'])
@pytest.mark.parametrize('diagnostics', [False, True])
def test_last_and_slice_read_only_selected_payloads(tmp_path, fmt, diagnostics):
    name = make_archive(tmp_path, fmt, diagnostics=diagnostics)
    result = read_output(tmp_path, name, last=2)
    np.testing.assert_array_equal(result['snapshot_index'], [12, 15])
    np.testing.assert_allclose(result['time'], [.8, 1])
    values = result['data']['energy'] if diagnostics else result['data'][:, 0, 0, 0]
    np.testing.assert_array_equal(values, [12, 15])
    result = read_output(tmp_path, name, samples=slice(3, 5, 2))
    np.testing.assert_array_equal(result['snapshot_index'], [12])
    empty = read_output(tmp_path, name, samples=slice(0, 0))
    assert len(empty['snapshot_index']) == len(empty['time']) == 0
    assert empty['data'] == {} if diagnostics else empty['data'].size == 0


@pytest.mark.parametrize('fmt', ['npz', 'hdf5'])
def test_missing_times_and_oversized_last(tmp_path, fmt):
    name = make_archive(tmp_path, fmt, times=False)
    assert read_output(tmp_path, name, last=1)['time'].size == 0
    # A complete stream with only two samples should return both for last=100.
    if fmt == 'npz':
        np.savez(tmp_path/f'end_{name}.npz', snapshot_index=[12, 15],
                 volume_rho12=np.ones((2,2,2)), volume_rho15=np.ones((2,2,2)))
    else:
        with h5py.File(tmp_path/f'end_{name}.hdf5', 'a') as f:
            del f['snapshot_index']
            f['snapshot_index'] = [12, 15]
    assert read_output(tmp_path, name, last=100)['data'].shape == (2,2,2,2)


@pytest.mark.parametrize('kwargs', [dict(last=0), dict(last=-1), dict(last=True),
    dict(last=1.5), dict(last=1, samples=slice(None)), dict(samples=[0,1]),
    dict(samples=slice(None,None,-1)), dict(samples=slice(None,None,0)),
    dict(samples=slice(.5,2))])
def test_invalid_selection(tmp_path, kwargs):
    name = make_archive(tmp_path, 'npz')
    with pytest.raises(ValueError): read_output(tmp_path, name, **kwargs)

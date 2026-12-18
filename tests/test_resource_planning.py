"""Resource checks must prevent allocation/writes and preserve previous runs."""
from types import SimpleNamespace

import pytest

import euskara
from euskara.io import OutputConfig, SaveRule, Last, Final, TimeRange, estimate_resources
from euskara.io.planning import reserve_output
from euskara.io import planning

MODEL = {'gaussian_function': [{'positions_gaussiana': [0., 0., 0.],
                                'sigma': [1., 1., 1.], 'amplitude': 1.}]}


def test_estimate_counts_union_components_and_sparse_windows_without_allocating():
    config = OutputConfig(save_number=10, rules=[
        SaveRule('volume', ['psi'], selection=Last(2)),
        SaveRule('volume', ['psi'], selection=Final()),
        SaveRule('plane', ['rho'], ['yz'], every=3),
        SaveRule('line', ['phi'], ['x'], selection=TimeRange(2, 3)),
    ])
    result = estimate_resources({'resol': 20, 'tmax': 1.}, config, field_components=3)
    assert result.streams['volume_psi']['samples'] == 2
    assert result.streams['volume_psi']['payload_bytes'] == 2 * 20**3 * 3 * 16
    assert result.streams['plane_yz_rho']['samples'] == 5  # 0,3,6,9,10
    assert result.streams['plane_yz_rho']['payload_bytes'] == 5 * 20**2 * 8
    assert result.streams['line_x_phi']['samples'] == 0
    assert result.peak_disk_bytes > 2 * result.output_bytes
    assert result.working_memory_bytes > 20**3 * (3*16+16)


@pytest.mark.parametrize('option', ['max_output_bytes', 'max_memory_bytes'])
@pytest.mark.parametrize('value', [0, -1, True, 2.5])
def test_invalid_budgets(option, value):
    with pytest.raises(ValueError, match=option):
        OutputConfig(**{option: value})


@pytest.mark.parametrize('typed', [True, False])
@pytest.mark.parametrize('option', ['max_output_bytes', 'max_memory_bytes'])
def test_budget_fails_before_model_allocation(tmp_path, monkeypatch, typed, option):
    monkeypatch.setattr(euskara.Models, 'call_model', lambda *a, **k: pytest.fail('allocated a model'))
    destination = tmp_path / 'new'
    config = OutputConfig(address=str(destination), **{option: 1})
    options = {'output_config': config} if typed else {'salva_data_update': config.to_dict()}
    with pytest.raises(ValueError, match=option):
        euskara.evolve(MODEL, evolution_config={'resol': 4}, **options)
    assert not destination.exists()


def test_no_space_fails_before_allocation(tmp_path, monkeypatch):
    monkeypatch.setattr(planning.shutil, 'disk_usage', lambda p: SimpleNamespace(free=1))
    monkeypatch.setattr(euskara.Models, 'call_model', lambda *a, **k: pytest.fail('allocated a model'))
    destination = tmp_path / 'new'
    with pytest.raises(OSError, match='Insufficient free disk'):
        euskara.evolve(MODEL, evolution_config={'resol': 4},
                       output_config=OutputConfig(address=str(destination)))
    assert not destination.exists()


def test_existing_run_is_unchanged_even_with_unlimited_budget(tmp_path, monkeypatch):
    original = tmp_path / 'parameters.txt'
    original.write_bytes(b'precious run')
    monkeypatch.setattr(euskara.Models, 'call_model', lambda *a, **k: pytest.fail('allocated a model'))
    with pytest.raises(FileExistsError, match='not empty'):
        euskara.evolve(MODEL, output_config=OutputConfig(address=str(tmp_path), max_output_bytes=None))
    assert original.read_bytes() == b'precious run'
    assert list(tmp_path.iterdir()) == [original]


def test_reservation_blocks_competing_run_and_preserves_failed_outputs(tmp_path):
    destination = tmp_path / 'run'
    with pytest.raises(RuntimeError, match='simulation failed'):
        with reserve_output(destination):
            with pytest.raises(FileExistsError):
                with reserve_output(destination):
                    pytest.fail('second writer was admitted')
            (destination / 'partial.npz').write_bytes(b'data')
            raise RuntimeError('simulation failed')
    assert (destination / 'partial.npz').read_bytes() == b'data'
    assert not (destination / '.euskara-running').exists()
    with pytest.raises(FileExistsError):
        with reserve_output(destination):
            pytest.fail('partial results were overwritten')


def test_resource_estimate_tracks_actual_uncompressed_fields(tmp_path):
    config = OutputConfig(address=str(tmp_path), save_number=2, rules=[
        SaveRule('volume', ['psi'], selection=Last(2)),
        SaveRule('line', ['rho'], ['x']),
    ])
    estimate = estimate_resources({'resol': 4, 'tmax': .02}, config)
    euskara.evolve(MODEL, evolution_config={'resol': 4, 'gridlength': 4., 'tmax': .02}, output_config=config)
    for name, row in estimate.streams.items():
        result = euskara.read_output(tmp_path, name)
        assert len(result['data']) == row['samples']
        assert result['data'].nbytes == row['payload_bytes']
    assert not (tmp_path / '.euskara-running').exists()
    with pytest.raises(FileExistsError):
        euskara.evolve(MODEL, evolution_config={'resol': 4}, output_config=config)

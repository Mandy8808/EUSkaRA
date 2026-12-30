"""Physical setup and factorial isolation for the frontal collision notebooks."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'notebooks/frontal_collisions'
spec = importlib.util.spec_from_file_location('frontal_test', FOLDER / '_collision.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


@pytest.mark.parametrize('phase', [0., np.pi/2, np.pi, 3*np.pi/2, .7, -.3, 8*np.pi])
def test_head_on_phase(phase):
    p, v, phases = study.initial_conditions(dict(study.DEFAULTS, relative_phase=phase))
    np.testing.assert_array_equal(p.sum(axis=0), 0)
    np.testing.assert_array_equal(v.sum(axis=0), 0)
    assert np.all(np.sum(p*v, axis=1) < 0)
    np.testing.assert_allclose(phases, [0, phase])
    for invalid in [np.nan, np.inf, True, '0.7', [0.7], 1j]:
        with pytest.raises(ValueError, match='relative_phase'):
            study.initial_conditions(dict(study.DEFAULTS, relative_phase=invalid))


def test_tanh_factorial(tmp_path):
    reference = None
    for case, (boundary, enabled) in study.CASE_OPTIONS.items():
        evo, output, diagnostics = study.configurations(case, tmp_path, study.DEFAULTS)
        assert evo.potential_boundary == boundary
        assert evo.absorber_enabled == enabled
        assert evo.absorber_profile == 'wavedm_tanh'
        assert output.address == str(tmp_path/case)
        values = evo.to_dict()
        for key in ['potential_boundary', 'absorber_enabled', 'absorber_strength']:
            values.pop(key)
        if reference is None:
            reference = values
        assert values == reference
    axes = [np.linspace(-40, 39, 20)]*3
    assert not study.rate_for('periodic', axes, study.DEFAULTS).any()
    np.testing.assert_array_equal(study.rate_for('periodic_absorbing', axes, study.DEFAULTS),
                                  study.rate_for('isolated_absorbing', axes, study.DEFAULTS))


@pytest.mark.parametrize('kind, count', [('boson', 1), ('proca', 3), ('mixed', 4)])
@pytest.mark.usefixtures("ground_profile")
def test_models_and_frozen_phase(tmp_path, kind, count):
    settings = dict(study.DEFAULTS, star_type=kind, polarization='circular')
    model, manifest = study.prepare(ROOT, tmp_path, settings)
    assert study.components(settings) == count
    assert manifest['phases'] == [0., 0.]
    assert model
    with pytest.raises(ValueError, match='different initial conditions'):
        study.prepare(ROOT, tmp_path, dict(settings, relative_phase=np.pi))


@pytest.mark.lfs_archive
def test_notebook_code_compiles_without_saved_errors(read_notebook):
    paths = sorted(FOLDER.glob('*.ipynb'))
    assert len(paths) == 5
    for path in paths:
        for cell in read_notebook(path)['cells']:
            if cell['cell_type'] == 'code':
                compile(''.join(cell['source']), str(path), 'exec')
                # Research results may be retained; saved failures must not be.
                assert all(output.get('output_type') != 'error'
                           for output in cell['outputs']), str(path)

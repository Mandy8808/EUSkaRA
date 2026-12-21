"""The notebook experiment varies only gravity and absorber activation."""
import importlib.util
import json
import os
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT/'notebooks/gravity_boundary_study'
spec = importlib.util.spec_from_file_location('gravity_study_test', FOLDER/'_gravity_study.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_factorial_configurations_share_numerics_and_schedules(tmp_path):
    reference = None
    for case, (boundary, enabled) in study.CASE_OPTIONS.items():
        evolution, output, diagnostics = study.configurations(case, tmp_path, study.DEFAULTS)
        assert evolution.potential_boundary == boundary
        assert evolution.absorber_enabled is enabled
        assert evolution.absorber_profile == 'polynomial'
        assert output.address == str(tmp_path/case)
        settings = evolution.to_dict()
        for key in ['potential_boundary', 'absorber_enabled', 'absorber_strength']:
            settings.pop(key)
        output_values = output.to_dict()
        output_values.pop('address')
        current = (settings, output_values, diagnostics)
        if reference is None:
            reference = current
        assert current == reference


def test_rate_follows_absorber_not_gravity():
    axes = [np.linspace(-39., 39., 8)]*3
    for case in ['periodic', 'isolated']:
        assert not study.rate_for(case, axes, study.DEFAULTS).any()
    np.testing.assert_array_equal(
        study.rate_for('periodic_absorbing', axes, study.DEFAULTS),
        study.rate_for('isolated_absorbing', axes, study.DEFAULTS),
    )


def test_manifest_rejects_mixed_settings(tmp_path):
    _, original = study.prepare(ROOT, tmp_path)
    _, same = study.prepare(ROOT, tmp_path)
    assert same == original
    changed = dict(study.DEFAULTS, potential_backend='numpy')
    with pytest.raises(ValueError, match='different initial conditions/settings'):
        study.prepare(ROOT, tmp_path, changed)


def test_study_notebooks_with_distinct_cases():
    notebooks = sorted(FOLDER.glob('*.ipynb'))
    assert [p.name for p in notebooks] == [
        "01_periodic.ipynb", "02_isolated.ipynb", "03_periodic_absorbing.ipynb",
        "04_isolated_absorbing.ipynb", "05_compare.ipynb", "06_numerical_validation.ipynb",
    ]
    for path, case in zip(notebooks[:4], study.CASES):
        content = path.read_text()
        if content.startswith('version https://git-lfs.github.com/spec/v1'):
            if os.environ.get("EUSKARA_REQUIRE_LFS") == "1":
                pytest.fail(f"Missing Git LFS content for {path}")
            pytest.skip('Notebook contents require Git LFS')
        notebook = json.loads(content)
        cells = [c for c in notebook['cells'] if c['cell_type'] == 'code']
        assert any(f'CASE = {case!r}' in ''.join(c['source']) for c in cells)
        # Executed research notebooks are retained; errors are never expected.
        assert all(o.get('output_type') != 'error' for c in cells for o in c['outputs'])

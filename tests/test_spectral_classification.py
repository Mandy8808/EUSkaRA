"""Growth and oscillation are independent for exp(lambda*t) perturbations."""
import ast
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from euskara.spectral import classify_modes, match_eigenvalues


def test_complex_growth_decay_and_small_frequency():
    values = np.array([.05+1j, -.05+1j, 1j, 0, .001j, .01, -.01])
    groups = classify_modes(values, np.zeros(7), 1e-8, .01)
    np.testing.assert_array_equal(groups['growing'], [1,0,0,0,0,1,0])
    np.testing.assert_array_equal(groups['decaying'], [0,1,0,0,0,0,1])
    np.testing.assert_array_equal(groups['oscillatory'], [1,1,1,0,1,0,0])
    np.testing.assert_array_equal(groups['near_zero'], [0,0,0,1,1,0,0])


def test_nonfinite_values_and_residual_boundary_are_unreliable():
    groups = classify_modes([1j, complex(np.nan, 1), complex(1, np.inf), 1j, 1j],
                            [1e-8, 0, 0, np.nan, np.inf], 1e-8, .01)
    assert groups['unreliable'].all()
    assert not any(groups[k].any() for k in groups if k != 'unreliable')


@pytest.mark.parametrize('kwargs', [dict(residual_tol=0), dict(near_zero_threshold=np.nan),
                                   dict(oscillation_tol=-1), dict(oscillation_tol=True)])
def test_invalid_thresholds(kwargs):
    arguments = dict(residual_tol=1e-8, near_zero_threshold=.01)
    arguments.update(kwargs)
    with pytest.raises(ValueError):
        classify_modes([1j], [0], **arguments)


@pytest.mark.parametrize('values,residuals', [([1j], []), ([[1j]], [[0]]), ([1j], [-1])])
def test_invalid_arrays(values, residuals):
    with pytest.raises(ValueError):
        classify_modes(values, residuals, 1e-8, .01)


def test_empty_spectrum_and_oscillation_threshold():
    assert all(mask.shape == (0,) for mask in classify_modes([], [], 1e-8, .01).values())
    groups = classify_modes([.1j, .099j], [0,0], 1e-8, .01, oscillation_tol=.1)
    np.testing.assert_array_equal(groups['oscillatory'], [True, False])


def test_notebook_consumers_keep_growing_oscillations_visible():
    root = Path(__file__).resolve().parents[1]
    for path in (root/'notebooks/spectral').glob('proca*.ipynb'):
        notebook = json.loads(path.read_text())
        sources = [''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code']
        imports = {item.name for source in sources for node in ast.walk(ast.parse(source))
                   if isinstance(node, ast.ImportFrom) and node.module == "euskara.spectral"
                   for item in node.names}
        assert "classify_modes" in imports
        if path.stem == "proca_multifrequency":
            assert "MultifrequencyBackground" in imports
            assert any("background.spectrum(" in s for s in sources)
            assert any("background.occupied" in s for s in sources)
        else:
            assert {"LamJval", "backgroundOper", "ProcaBackground"} <= imports
            assert any("background.spectrum(" in s for s in sources)
            assert any("LamJval(" in s for s in sources)
            assert any("backgroundOper(" in s for s in sources)
        assert not any('def classify_modes' in s for s in sources)
        plotting = next(s for s in sources if 'category_colors =' in s)
        namespace = {'np': np}
        tree = ast.parse(plotting)
        exec(compile(ast.Module(body=[tree.body[0]], type_ignores=[]), str(path), 'exec'), namespace)
        groups = classify_modes([.05+1j], [0], 1e-8, .01)
        plotted = np.zeros(1, dtype=bool)
        selected = []
        for category in namespace['category_colors']:
            mask = groups[category] & ~plotted
            plotted |= mask
            if mask.any(): selected.append(category)
        assert selected == ['growing']
        assert any("compare_mode_reports(" in cell for cell in sources)
        assert any("extract_mode(" in cell for cell in sources)
        assert any("mode_report(" in cell for cell in sources)


@pytest.mark.parametrize("name", ["proca", "proca_radial", "proca_multifrequency"])
def test_notebook_tracks_distinct_candidates_with_their_own_residuals(name):
    root = Path(__file__).resolve().parents[1]
    path = root / "notebooks" / "spectral" / f"{name}.ipynb"
    notebook = json.loads(path.read_text())
    code = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
    assert not any("def match_eigenvalues" in cell for cell in code)

    # Both candidates individually prefer .051. A mode in the wrong
    # sector must never fill a missing match in the second run.
    runs = {
        n: pd.DataFrame({
            "eigenvalue": [np.nan, .051, .07 if n == 40 else np.nan, .055],
            "absolute_residual": [np.inf, 1e-6, 2e-6, 3e-6],
            "scaled_residual": [np.inf, 1e-12, 2e-12, 3e-12],
            "sector": ["polar", "polar", "polar", "toroidal"],
        })
        for n in (40, 50)
    }
    namespace = dict(np=np, match_eigenvalues=match_eigenvalues)
    exec(next(s for s in code if "def track_candidates_across_resolutions" in s), namespace)
    values, residuals = namespace["track_candidates_across_resolutions"](
        [.055, .05], runs, "polar"
    )
    np.testing.assert_array_equal(values, [[.07, np.nan], [.051, .051]])
    np.testing.assert_array_equal(residuals, [[2e-12, np.nan], [1e-12, 1e-12]])

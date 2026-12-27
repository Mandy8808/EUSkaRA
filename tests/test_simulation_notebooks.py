"""Static migration checks: never execute notebook cells or simulations."""
import ast
import hashlib
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "notebooks/simulations"
MANIFEST = json.loads((BASE / "legacy/manifest.json").read_text())


def notebook(path):
    content = path.read_text()
    if content.startswith("version https://git-lfs.github.com/spec/v1"):
        if os.environ.get("EUSKARA_REQUIRE_LFS") == "1":
            pytest.fail(f"Missing Git LFS content for {path}")
        pytest.skip("Notebook content requires Git LFS")
    return json.loads(content)


@pytest.mark.lfs_archive
@pytest.mark.parametrize("relative", sorted(MANIFEST))
def test_archive_matches_recorded_bytes(relative):
    path = BASE / "legacy" / relative
    content = notebook(path)
    data = path.read_bytes()
    assert len(data) == MANIFEST[relative]["bytes"]
    assert hashlib.sha256(data).hexdigest() == MANIFEST[relative]["sha256"]
    if "original" in MANIFEST[relative]:
        assert content["metadata"]["euskara"]["original"] == MANIFEST[relative]["original"]


@pytest.mark.parametrize("relative", sorted(MANIFEST))
def test_modern_templates_are_unexecuted_and_use_named_configurations(relative):
    data = notebook(BASE / relative)
    assert data["metadata"]["euskara"]["execution"] == "manual"
    assert data["metadata"]["euskara"]["status"] == "not_executed"
    calls = []
    for cell in data["cells"]:
        if cell["cell_type"] != "code":
            continue
        assert cell["execution_count"] is None
        assert cell["outputs"] == []
        tree = ast.parse("".join(cell["source"]))
        compile(tree, relative, "exec")  # Compile only; never evaluate.
        calls.extend(node for node in ast.walk(tree) if isinstance(node, ast.Call))
    evolves = [node for node in calls if isinstance(node.func, ast.Attribute)
               and node.func.attr == "evolve"]
    assert len(evolves) == (2 if relative.endswith("soliton_lambda_0.ipynb") else 1)
    for node in evolves:
        names = {kw.arg for kw in node.keywords}
        assert {"evolution_config", "output_config", "diagnostics_config"} <= names
        assert not any(name.endswith("_update") for name in names)
    for config in ("EvolutionConfig", "OutputConfig", "DiagnosticsConfig"):
        assert sum(isinstance(node.func, ast.Name) and node.func.id == config
                   for node in calls) == len(evolves)


@pytest.mark.lfs_archive
@pytest.mark.parametrize("relative", sorted(MANIFEST))
def test_evolution_configuration_expressions_preserve_originals(relative):
    original = notebook(BASE / "legacy" / relative)
    current = notebook(BASE / relative)
    previous = []
    modern = []
    for cell in original["cells"]:
        text = "".join(cell["source"])
        if cell["cell_type"] != "code" or "simulation_parameters =" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name)
                    and t.id == "simulation_parameters" for t in node.targets):
                previous.append({k.value: ast.dump(v) for k, v in zip(node.value.keys, node.value.values)})
    for cell in current["cells"]:
        if cell["cell_type"] != "code":
            continue
        for node in ast.walk(ast.parse("".join(cell["source"]))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "EvolutionConfig":
                modern.append({kw.arg: ast.dump(kw.value) for kw in node.keywords})
    assert len(previous) == len(modern)
    for before, after in zip(previous, modern):
        if relative == "vector/multifrequency.ipynb":
            assert before["field_representation"] == ast.dump(ast.Constant("vector"))
        for key, value in before.items():
            # Gaussian legacy zeros were unused placeholders, rejected by dataclasses.
            if relative == "scalar/gaussian.ipynb" and key in ("Plim", "rmax"):
                assert key not in after
            else:
                assert after[key] == value, (relative, key)


def test_three_frequency_template_uses_supplied_triplet():
    data = notebook(BASE / "vector/multifrequency.ipynb")
    code = "\n".join("".join(c["source"]) for c in data["cells"] if c["cell_type"] == "code")
    reference = "profiles/three_frequencies_012.npz"
    assert reference in code and (ROOT / reference).is_file()
    assert "sigma_0_Mult_19.npy" not in code


@pytest.mark.parametrize("path", [
    ROOT / "notebooks/analysis/legacy/soliton_frequency.ipynb",
    pytest.param(BASE / "legacy/vector/multifrequency.ipynb", marks=pytest.mark.lfs_archive),
])
def test_migrated_probe_notebooks_use_signed_spectra(path):
    cells = notebook(path)["cells"]
    code = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    assert "from euskara.postprocessing import signal_spectrum" in code
    assert "frequency_samples" in code and "complex_phase=True" in code
    for name in ("main_frequency", "frequMet1", "frequMet2", "import euskera", "from euskera"):
        assert name not in code

"""Static migration checks: never execute notebook cells or simulations."""
import ast
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "notebooks/simulations"
MANIFEST = json.loads((BASE / "legacy/manifest.json").read_text())


def notebook(path):
    content = path.read_text()
    if content.startswith("version https://git-lfs.github.com/spec/v1"):
        pytest.skip("Notebook content requires Git LFS")
    return json.loads(content)


@pytest.mark.parametrize("relative", sorted(MANIFEST))
def test_archive_preserves_original_bytes(relative):
    path = BASE / "legacy" / relative
    notebook(path)
    data = path.read_bytes()
    assert len(data) == MANIFEST[relative]["bytes"]
    assert hashlib.sha256(data).hexdigest() == MANIFEST[relative]["sha256"]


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
        for key, value in before.items():
            # Gaussian legacy zeros were unused placeholders, rejected by dataclasses.
            if relative == "scalar/gaussian.ipynb" and key in ("Plim", "rmax"):
                assert key not in after
            else:
                assert after[key] == value, (relative, key)

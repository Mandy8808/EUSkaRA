"""Guard constructor accuracy and call syntax in the static API reference."""
import ast
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def reference(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location("api_reference_generator", ROOT / "scripts/generate_api_reference.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dataclass_constructor_matches_runtime_parameters(reference):
    import importlib
    import inspect
    from dataclasses import MISSING, fields

    _, definitions, _, _, _ = reference.inspect_sources()
    for name in reference.PUBLIC | reference.ADVANCED_REFERENCE.keys():
        path, node = definitions[name]
        if not isinstance(node, ast.ClassDef) or not any(ast.unparse(d).split('(')[0] == 'dataclass' for d in node.decorator_list):
            continue
        module_name, _, class_name = name.rpartition('.')
        cls = getattr(importlib.import_module(module_name), class_name)
        extracted = list(reference.fields(node))
        actual = inspect.signature(cls).parameters
        assert [field[0] for field in extracted] == list(actual)
        runtime_fields = {field.name: field for field in fields(cls)}
        for field_name, annotation, value, factory in extracted:
            runtime = runtime_fields[field_name]
            assert (factory is not None) == (runtime.default_factory is not MISSING)
            assert (value is None and factory is None) == (actual[field_name].default is inspect.Parameter.empty)
    _, all_node = definitions['euskara.io.schedule.All']
    assert reference.signature(all_node) == '()'
    _, last_node = definitions['euskara.io.schedule.Last']
    assert reference.signature(last_node) == '(count: int)'


def test_positional_keyword_only_and_receiver_are_preserved(reference):
    node = ast.parse('def example(self, value: int, /, count=2, *, flag=True, **options) -> str: pass').body[0]
    assert reference.method_signature(node) == '(value: int, /, count=2, *, flag=True, **options) -> str'
    static = ast.parse('@staticmethod\ndef example(self, *, flag=False): pass').body[0]
    assert reference.method_signature(static) == '(self, *, flag=False)'


def test_public_signatures_and_docstrings_exist(reference):
    _, definitions, _, _, _ = reference.inspect_sources()
    assert len(reference.PUBLIC) == 23
    for name in reference.PUBLIC:
        _, node = definitions[name]
        assert ast.get_docstring(node), name
        assert reference.signature(node).startswith('('), name


def test_curated_reference_rejects_missing_documentation(reference):
    import copy

    _, definitions, _, _, _ = reference.inspect_sources()
    reference.validate_reference(definitions)
    name = 'euskara.evolution.gravity.base.GravityGrid'
    path, node = definitions[name]
    missing_doc = copy.deepcopy(node)
    missing_doc.body.pop(0)
    definitions[name] = path, missing_doc
    with pytest.raises(ValueError, match='Missing reference docstring'):
        reference.validate_reference(definitions)
    del definitions[name]
    with pytest.raises(ValueError, match='Unknown reference entry'):
        reference.validate_reference(definitions)


def test_bilingual_curated_pages_connect_to_guides_and_preserve_levels(reference, tmp_path, monkeypatch):
    # Exercise page/navigation generation without requiring Sphinx in runtime CI.
    # The real Napoleon conversion is exercised by the strict website build.
    monkeypatch.setattr(reference, 'docstring', lambda node: ast.get_docstring(node) or '')
    for prefix in ('', 'es/'):
        index = tmp_path / prefix / 'reference-api.md'
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text((ROOT / 'docs' / prefix / 'reference-api.md').read_text())
    reference.generate(ROOT, tmp_path, 'test-revision', 'https://github.com/Mandy8808/EUSkaRA')
    _, _, exports, _, _ = reference.inspect_sources()
    assert len(reference.ADVANCED_REFERENCE) == 41
    assert reference.ADVANCED_REFERENCE["euskara.spectral.proca.ProcaBackground"] == "spectral"
    assert "euskara.spectral.multifrequency.MultifrequencyBackground" in reference.ADVANCED_REFERENCE
    for name in ("ell_boson", "normalize_ell_boson"):
        assert reference.ADVANCED_REFERENCE[f"euskara.backgrounds.solvers.ell_boson.{name}"] == "backgrounds"
    for name in ("Li", "Si", "Ji"):
        assert reference.ADVANCED_REFERENCE[f"euskara.observables.angular_momentum.{name}"] == "angular-momentum"
    for name in ("ell_boson.ell_boson_channels", "ell_boson.ell_boson_spectrum",
                 "ell_boson.EllBosonSpectrum", "analysis.match_eigenvalues", "modes.mode_report",
                 "modes.extract_mode", "modes.compare_mode_reports"):
        assert reference.ADVANCED_REFERENCE[f"euskara.spectral.{name}"] == "spectral"
    for name in ('RadialProfile', 'load_profile'):
        assert f'euskara.backgrounds.initial_data.{name}' in reference.ADVANCED_REFERENCE
    for solver in ('shooting', 'fitting', 'collocation'):
        assert f'euskara.backgrounds.solvers.{solver}.{solver}' in reference.ADVANCED_REFERENCE
    selected = reference.PUBLIC | reference.ADVANCED_REFERENCE.keys()
    for prefix in ('', 'es/'):
        index = (tmp_path / prefix / 'reference-api.md').read_text()
        pages = list((tmp_path / prefix / 'api-reference').glob('*.md'))
        assert len(pages) == len(selected)
        assert '<!-- api-reference:' not in index
        for name in selected:
            page = (tmp_path / prefix / 'api-reference' / (name + '.md')).read_text()
            assert f'api-reference/{name}.html' in index
            assert f'**{reference.classify(name, exports)}**' in page
            assert 'blob/test-revision/euskara/' in page
            if name in reference.ADVANCED_REFERENCE:
                group = reference.ADVANCED_REFERENCE[name]
                guide = reference.REFERENCE_GROUPS[group][2]
                assert f'../{guide}.html' in page
                assert f'#advanced-{group}' in page
        for name, issue in [('euskara.backgrounds.solvers.MultFreq_solveG2', 'R1'),
                            ('euskara.backgrounds.fitting.fitting', 'R2')]:
            page = (tmp_path / prefix / 'api-reference' / (name + '.md')).read_text()
            assert issue in page
            assert 'repository-package-audit-2026-10-10.html' in page
            relative = '../../reports/' if prefix else '../reports/'
            assert relative + 'repository-package-audit-2026-10-10.html' in page
        grid = (tmp_path / prefix / 'api-reference/euskara.evolution.gravity.base.GravityGrid.md').read_text()
        assert '.. py:attribute:: euskara.evolution.gravity.base.GravityGrid.shape\n' in grid
        assert 'GravityGrid.shape()' not in grid

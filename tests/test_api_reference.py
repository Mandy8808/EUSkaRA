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
    for name in reference.PUBLIC:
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
    _, all_node = definitions['euskera.io.schedule.All']
    assert reference.signature(all_node) == '()'
    _, last_node = definitions['euskera.io.schedule.Last']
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

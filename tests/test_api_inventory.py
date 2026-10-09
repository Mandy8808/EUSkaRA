"""Check audit evidence against exports and cross-cell notebook imports."""
import importlib
import inspect
import json

from scripts import audit_api_surface as audit


def test_package_export_lists_are_explicit_unique_and_control_wildcard_imports():
    modules, _, _, _, _ = audit.inspect_sources()
    for name, info in modules.items():
        if info['path'].name != '__init__.py':
            continue
        module = importlib.import_module(name)
        declared = module.__all__
        assert len(declared) == len(set(declared)), name
        assert all(hasattr(module, exported) for exported in declared), name
        namespace = {}
        exec(f'from {name} import *', namespace)
        assert set(namespace) - {'__builtins__'} == set(declared), name


def test_visualization_does_not_reexport_external_plotting_libraries():
    module = importlib.import_module('euskera.visualization')
    for name, obj in vars(module).items():
        if name.startswith('_'):
            continue
        if inspect.ismodule(obj):
            assert obj.__name__.startswith('euskera.'), name
        elif callable(obj):
            assert obj.__module__.startswith('euskera.'), name


def test_inventory_exports_match_actual_package_objects():
    modules, definitions, exports, _, _ = audit.inspect_sources()
    actual = {}
    for name, info in modules.items():
        if info['path'].name != '__init__.py':
            continue
        module = importlib.import_module(name)
        names = getattr(module, '__all__', vars(module))
        for exported in names:
            obj = getattr(module, exported)
            origin = getattr(obj, '__module__', '')
            obj_name = getattr(obj, '__name__', '')
            key = f'{origin}.{obj_name}'
            if callable(obj) and key in definitions:
                actual[f'{name}.{exported}'] = key
    expected = {path: key for key, paths in exports.items() for path in paths}
    assert expected == actual


def test_notebook_imports_carry_across_cells_without_counting_unused_imports(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, 'ROOT', tmp_path)
    package = tmp_path / 'euskera'
    package.mkdir()
    (package / '__init__.py').write_text('from .impl import used, unused\n__all__ = ["used", "unused"]\n')
    (package / 'impl.py').write_text('def used(): pass\ndef unused(): pass\n')
    notebooks = tmp_path / 'notebooks'
    notebooks.mkdir()
    path = notebooks / 'example.ipynb'
    path.write_text(json.dumps({'cells': [
        {'cell_type': 'code', 'source': ['import euskera as eu\n']},
        {'cell_type': 'code', 'source': ['eu.used()\n']},
    ]}))
    modules, definitions, _, _, resolve = audit.inspect_sources()
    refs, skipped = audit.references(modules, definitions, resolve)
    assert skipped == []
    assert refs['euskera.impl.used']['notebooks'] == {'notebooks/example.ipynb cell 1'}
    assert not refs['euskera.impl.unused']['notebooks']


def test_duplicate_definition_uses_last_binding_and_records_both_locations(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, 'ROOT', tmp_path)
    package = tmp_path / 'euskera'
    package.mkdir()
    (package / 'impl.py').write_text('def repeated(): pass\n\ndef repeated(): pass\n')
    _, definitions, _, duplicates, _ = audit.inspect_sources()
    assert definitions['euskera.impl.repeated'][1].lineno == 3
    assert duplicates['euskera.impl.repeated'] == [1, 3]
